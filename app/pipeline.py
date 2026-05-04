import asyncio
import json
from typing import Any, Dict, List, Tuple

from hardware import detect_hardware
from ingestion import load_document
from chunking import smart_chunk
from llm import OllamaClient
from export import export_to_excel
from db import add_history
from utils import now_ts, normalize_fields, map_to_user_columns


async def run_pipeline(path: str, custom_columns: List[str] = None) -> Dict[str, Any]:
    print(f"[DEBUG] run_pipeline called with custom_columns: {custom_columns}")
    hp = detect_hardware()
    rng = hp["chunk_range"]
    batch = rng[1]

    doc = load_document(path)
    elements = doc["elements"]

    t_chars = 2500 if hp["mode"] == "high" else 1600 if hp["mode"] == "medium" else 1000
    chunks = smart_chunk(elements, target_chars=t_chars)

    print(f"[DEBUG] Document chunked into {len(chunks)} chunks (target: {t_chars} chars per chunk)")
    print(f"[DEBUG] Hardware mode: {hp['mode']}, batch size: {batch}, parallel: {hp['parallel']}")

    llm = OllamaClient()

    # --------------------------
    # PREPARE SAMPLE FOR ANALYSIS
    # --------------------------
    sample_texts = []
    for ch in chunks[:batch]:
        if ch["type"] == "text":
            sample_texts.append(ch["content"])
        elif ch["type"] == "table":
            rows = ch["content"]
            if rows:
                preview = "\n".join([", ".join([str(c) for c in row]) for row in rows[:3]])
                sample_texts.append(preview)

    analysis_in = "\n\n".join(sample_texts)[:15000]

    # --------------------------
    # STEP 1: ANALYSIS
    # --------------------------
    analysis = await llm.analysis(analysis_in, custom_columns)
    doc_type = analysis.get("document_type", "generic")

    # --------------------------
    # STEP 2: SCHEMA GENERATION
    # --------------------------
    # Build dynamic schema based on user columns
    schema = await llm.generate_schema(analysis_in, doc_type=doc_type, custom_columns=custom_columns)

    # --------------------------
    # STEP 3: EXTRACTION (PARALLEL)
    # --------------------------
    tasks = []
    semaphore = asyncio.Semaphore(batch if hp["parallel"] else 1)

    async def run_on_chunk(ch):
        async with semaphore:
            if ch["type"] == "text":
                text = ch["content"]
            else:
                # Better table formatting - filter None and empty values
                rows = []
                for row in ch["content"]:
                    # Filter out None and empty values, strip whitespace
                    cleaned = [str(c).strip() for c in row if c is not None and str(c).strip()]
                    if cleaned:  # Only add non-empty rows
                        rows.append(" | ".join(cleaned))
                text = "\n".join(rows)

            # Limit chunk size to avoid exceeding LLM context limit
            chunk_text = text[:12000]
            print(f"[DEBUG] Processing chunk {ch['chunk_id']} ({len(chunk_text)} chars, type: {ch['type']})")

            result = await llm.execute_on_chunk(schema, chunk_text, doc_type)

            return ch["chunk_id"], result

    for ch in chunks:
        tasks.append(asyncio.create_task(run_on_chunk(ch)))

    print(f"[DEBUG] Processing {len(chunks)} chunks in parallel (concurrency: {batch if hp['parallel'] else 1})")
    results = await asyncio.gather(*tasks)
    print(f"[DEBUG] Completed processing all {len(results)} chunks")

    # --------------------------
    # STEP 4: MERGE RESULTS
    # --------------------------
    merged, warnings = reduce_results(schema, results, doc_type)

    print(f"[DEBUG pipeline] Merged data keys: {list(merged.keys())}")

    # --------------------------
    # LAYER 1: NORMALIZATION
    # --------------------------
    # Enforce clean invoice + items structure from LLM output
    from utils import normalize_extraction
    normalized = normalize_extraction(merged)

    # --------------------------
    # LAYER 2: FLATTENING
    # --------------------------
    # Convert normalized structure into rows deterministically
    from utils import flatten_to_rows
    flattened = flatten_to_rows(normalized)

    # --------------------------
    # LAYER 3: COLUMN ORDERING
    # --------------------------
    # Reorder columns to match user specification
    from utils import map_to_user_columns
    final_data = map_to_user_columns(flattened, custom_columns)

    print(f"[DEBUG pipeline] Final data rows: {len(final_data)}")
    if final_data:
        print(f"[DEBUG pipeline] First row keys: {list(final_data[0].keys())}")

    # Compute confidence from merged data
    confidence = compute_confidence(merged)

    # --------------------------
    # EXPORT
    # --------------------------
    excel_path = export_to_excel(final_data, custom_columns)

    # --------------------------
    # SAVE HISTORY
    # --------------------------
    add_history(
        now_ts(),
        doc_type,
        {
            "gpu": hp["gpu"],
            "cpu_cores": hp["cpu_cores"],
            "ram_gb": hp["ram_gb"],
            "mode": hp["mode"],
        },
        confidence,
        excel_path,
        warnings,
    )

    return {
        "document_type": doc_type,
        "hardware_profile": {
            "gpu": hp["gpu"],
            "cpu_cores": hp["cpu_cores"],
            "ram_gb": hp["ram_gb"],
            "mode": hp["mode"],
        },
        "structured_data": final_data,  # Already a list of rows
        "extraction_schema": schema,
        "confidence": confidence,
        "excel_file_path": excel_path,
        "warnings": warnings,
    }


def reduce_results(
    schema: Dict[str, Any],
    results: List[Tuple[str, Dict[str, Any]]],
    doc_type: str = "generic",
) -> Tuple[Dict[str, Any], List[str]]:

    agg: Dict[str, Any] = {}
    warn: List[str] = []

    for cid, res in results:
        if not isinstance(res, dict):
            continue

        raw_fields = res.get("fields", {})

        # Preserve header/items structure from extraction
        for k, v in raw_fields.items():

            # Handle header fields
            if k == "header" and isinstance(v, dict):
                if "header" not in agg:
                    agg["header"] = {}
                for hk, hv in v.items():
                    if hv is not None and hv != "" and hv != 0:
                        existing = agg["header"].get(hk)
                        # Prefer longer, more complete values over template/short values
                        if existing is None or existing == "":
                            agg["header"][hk] = hv
                        elif isinstance(hv, str) and isinstance(existing, str):
                            if len(hv) > len(existing):
                                agg["header"][hk] = hv

            # Handle items array
            elif k == "items" and isinstance(v, list):
                if "items" not in agg:
                    agg["items"] = []

                for item in v:
                    if not isinstance(item, dict):
                        continue
                    # Get item name from any common field name
                    name = str(item.get("item_name", item.get("item", item.get("product", item.get("name", ""))))).strip()
                    if not name:
                        continue  # Skip items with no name

                    qty = item.get("quantity", item.get("qty", 0)) or 0
                    price = item.get("unit_price", item.get("price", 0)) or 0

                    # Check if this item already exists
                    is_duplicate = False
                    is_fragment = False
                    norm_name = name.lower()

                    for existing_item in agg["items"]:
                        existing_name = str(existing_item.get("item_name", existing_item.get("item", existing_item.get("product", existing_item.get("name", ""))))).strip().lower()
                        existing_price = existing_item.get("unit_price", 0) or 0

                        # Same name = duplicate
                        if norm_name == existing_name:
                            is_duplicate = True
                            break

                        # Check if current item is a fragment of existing (e.g., "Windows software" vs "Mobile Coach for Windows")
                        # If this name is much shorter (less than 80% of length) AND contained in existing, skip it
                        if len(name) < len(existing_name) * 0.8 and norm_name in existing_name:
                            is_fragment = True
                            break
                        
                        # Check if existing is a fragment of current (replace with longer)
                        if len(existing_name) < len(name) * 0.8 and existing_name in norm_name:
                            existing_item["item_name"] = name
                            is_duplicate = True
                            break

                        # Fuzzy name match - check if one contains the other
                        if norm_name in existing_name or existing_name in norm_name:
                            # Keep the longer/more complete name
                            if len(name) > len(existing_name):
                                existing_item["item_name"] = name
                            is_duplicate = True
                            break

                        # Check for partial word matches (e.g., "Data On The Run" vs "Data On The Run Pocket PC database software")
                        name_words = set(norm_name.split())
                        existing_words = set(existing_name.split())
                        if name_words and existing_words:
                            # If significant word overlap AND same price, it's the same item
                            common_words = name_words.intersection(existing_words)
                            has_word_overlap = len(common_words) >= min(len(name_words), len(existing_words)) * 0.5
                            
                            # Check if prices are similar (within $0.10) - different prices = different items
                            price_similar = abs(price - existing_price) < 0.10 if price and existing_price else True
                            
                            if has_word_overlap and price_similar:
                                # Merge: keep longer name, pick best price if available
                                if len(name) > len(existing_item.get("item_name", "")):
                                    existing_item["item_name"] = name
                                # If this item has a price and existing doesn't, use it
                                if price and not existing_item.get("unit_price"):
                                    existing_item["unit_price"] = price
                                is_duplicate = True
                                break

                    if is_fragment:
                        continue  # Skip fragmented item names
                    
                    if not is_duplicate:
                        # Normalize item to use standard field names
                        normalized_item = {
                            "item_name": name,
                            "quantity": qty or 1,  # Default to 1 if not specified
                            "unit_price": price
                        }
                        # Add any other fields from original item
                        for k_item, v_item in item.items():
                            if k_item not in normalized_item:
                                normalized_item[k_item] = v_item
                        agg["items"].append(normalized_item)

            # Handle other fields (for backward compatibility)
            else:
                if isinstance(v, dict) and "value" in v:
                    val = v["value"]
                    conf = v.get("confidence", 0.0)
                else:
                    val = v
                    conf = 1.0

                if k not in agg:
                    agg[k] = {"value": val, "confidence": conf}
                else:
                    if conf > agg[k].get("confidence", 0.0):
                        agg[k] = {"value": val, "confidence": conf}

        w = res.get("warnings", [])
        if isinstance(w, list):
            warn.extend(w)

    return agg, warn[:50]


def map_to_custom_columns(data: Dict[str, Any], custom_columns: List[str]) -> Dict[str, Any]:
    mapped = {}

    def norm(x):
        return x.lower().replace("_", "").replace(" ", "")

    for col in custom_columns:
        target = norm(col)
        best_match = None

        for k in data.keys():
            if norm(k) == target:
                best_match = k
                break

        if not best_match:
            for k in data.keys():
                if target in norm(k) or norm(k) in target:
                    best_match = k
                    break

        mapped[col] = data.get(best_match) if best_match else None

    return mapped


def compute_confidence(merged: Dict[str, Any]) -> float:
    vals = []

    for v in merged.values():
        try:
            vals.append(float(v.get("confidence", 0.0)))
        except Exception:
            continue

    if not vals:
        return 0.0

    return sum(vals) / len(vals)

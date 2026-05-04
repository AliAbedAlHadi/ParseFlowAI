import os
import re
import json
import hashlib
import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional, Union


def base_dir() -> str:
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def ensure_dirs() -> Dict[str, str]:
    b = base_dir()
    paths = {
        "data": os.path.join(b, "data"),
        "exports": os.path.join(b, "data", "exports"),
        "logs": os.path.join(b, "logs"),
    }
    for p in paths.values():
        os.makedirs(p, exist_ok=True)
    return paths


def now_ts() -> str:
    return datetime.utcnow().strftime("%Y%m%d_%H%M%S")


def try_extract_json(text: str) -> Optional[Any]:
    if not text:
        return None
    # 1. Try cleaning common markdown or extra text
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    # 2. Extract balanced braces
    candidates = []
    stack = []
    for i, ch in enumerate(text):
        if ch == "{":
            stack.append(i)
        elif ch == "}":
            if stack:
                start = stack.pop()
                if not stack:
                    segment = text[start : i + 1]
                    candidates.append(segment)
    
    for c in candidates:
        try:
            return json.loads(c)
        except Exception:
            continue
            
    # 3. Fallback to regex if nested extraction failed
    blocks = re.findall(r"\{[\s\S]*\}", text)
    for blk in blocks:
        try:
            # Try to find the outermost JSON structure in the match
            # (sometimes regex grabs too much if there are multiple objects)
            return json.loads(blk)
        except Exception:
            continue
            
    return None


def normalize_fields(fields: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalizes field names to snake_case and assigns confidence scores.
    """
    normalized = {}

    for k, v in fields.items():
        norm_key = k.lower().replace(" ", "_")

        if isinstance(v, dict) and "value" in v:
            normalized[norm_key] = v
        else:
            # Assign confidence based on whether value is present
            if v is not None and v != "" and v != []:
                conf = 0.9
            else:
                conf = 0.3
            normalized[norm_key] = {"value": v, "confidence": conf}

    return normalized


def strict_normalize_for_schema(fields: Dict[str, Any], schema_name: str) -> Dict[str, Any]:
    """
    Enforces a strict schema, merges duplicates, and normalizes values.
    Now uses fixed structured schema (header + items).
    """
    from schemas import DOCUMENT_SCHEMAS

    schema = DOCUMENT_SCHEMAS.get(schema_name, DOCUMENT_SCHEMAS["generic"])

    normalized = {}

    # 1. Initialize with nulls
    for key in schema.keys():
        if schema[key].get("type") == "array":
            normalized[key] = []
        else:
            normalized[key] = {"value": None, "confidence": 0.0}

    # 2. Map fields and handle common aliases
    aliases = {
        "invoice_date": ["date", "date_invoice", "billing_date", "inv_date"],
        "company": ["vendor", "seller", "issuer", "merchant"],
        "customer": ["bill_to", "ship_to", "client", "buyer"],
        "subtotal": ["net_amount", "amount_before_tax"],
        "total": ["total_amount", "grand_total", "amount_due"]
    }

    raw_normalized = normalize_fields(fields)

    for k, v in raw_normalized.items():
        target_key = k.lower().replace(" ", "_")
        # Check aliases
        for canonical, alt_list in aliases.items():
            if target_key in alt_list:
                target_key = canonical
                break

        if target_key in normalized:
            if isinstance(normalized[target_key], list):
                if isinstance(v["value"], list):
                    normalized[target_key].extend(v["value"])
            else:
                if v["confidence"] >= normalized[target_key]["confidence"]:
                    normalized[target_key] = v

    # 3. Post-process: type conversion and cleaning
    for key, val in normalized.items():
        if not isinstance(val, dict):
            continue

        current_val = val.get("value")

        # Fixed schema logic (array/float/int)
        if schema[key].get("type") == "array":
            # Ensure items in array are cleaned and deduplicated
            if key == "items" and schema_name == "invoice":
                cleaned_items = []
                seen_items = set()  # Track seen items to avoid duplicates
                if isinstance(current_val, list):
                    for item in current_val:
                        if isinstance(item, dict):
                            description = str(item.get("description", "")).strip()
                            quantity = int(float(item.get("quantity", 0)) if item.get("quantity") else 0)
                            price = float(item.get("price", 0.0) if item.get("price") else 0.0)
                            confidence = float(item.get("confidence", 0.3))
                            
                            # Create unique key for deduplication
                            item_key = (description, quantity, price)
                            if item_key not in seen_items and description:  # Skip empty descriptions
                                seen_items.add(item_key)
                                cleaned_items.append({
                                    "description": description,
                                    "quantity": quantity,
                                    "price": price,
                                    "confidence": confidence
                                })
                normalized[key] = cleaned_items
            elif key == "key_entities" and schema_name == "generic":
                # Handle key_entities deduplication for generic schema
                cleaned_entities = []
                seen_entities = set()
                if isinstance(current_val, list):
                    for entity in current_val:
                        if isinstance(entity, dict):
                            description = str(entity.get("description", "")).strip()
                            if description and description not in seen_entities:
                                seen_entities.add(description)
                                cleaned_entities.append({
                                    "description": description,
                                    "quantity": int(float(entity.get("quantity", 0)) if entity.get("quantity") else 0),
                                    "price": float(entity.get("price", 0.0) if entity.get("price") else 0.0),
                                    "confidence": float(entity.get("confidence", 0.3))
                                })
                normalized[key] = cleaned_entities
            elif key == "dates" and schema_name == "generic":
                # Handle dates array - remove nulls and duplicates
                cleaned_dates = []
                seen_dates = set()
                if isinstance(current_val, list):
                    for date_item in current_val:
                        if isinstance(date_item, dict):
                            date_str = str(date_item.get("date", "")).strip()
                            confidence = float(date_item.get("confidence", 0.3))
                            if date_str and date_str not in seen_dates:
                                seen_dates.add(date_str)
                                cleaned_dates.append({
                                    "date": date_str,
                                    "confidence": confidence
                                })
                normalized[key] = cleaned_dates
        elif schema[key].get("type") in ["float", "integer"]:
            if current_val is not None:
                try:
                    num_str = re.sub(r'[^\d.]', '', str(current_val))
                    if schema[key]["type"] == "float":
                        normalized[key]["value"] = float(num_str) if num_str else None
                    else:
                        normalized[key]["value"] = int(float(num_str)) if num_str else None
                except (ValueError, TypeError):
                    normalized[key] = {"value": None, "confidence": 0.0}

    return normalized


def device_fingerprint() -> str:
    try:
        import platform
        import psutil

        parts = [
            platform.node(),
            platform.system(),
            platform.machine(),
            str(psutil.cpu_count(logical=True) or 0),
            str(int(psutil.virtual_memory().total / (1024**3))),
        ]
    except Exception:
        parts = ["unknown"]
    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def bounded(n: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, n))


def normalize_extraction(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalization Layer: Enforce clean invoice + items structure from LLM output.

    Rules:
    - NO duplication allowed
    - NO repeated items
    - NO mixing header into items
    - NO alias mapping here
    - NO flattening here

    Args:
        data: Raw LLM extraction output with "header" and "items"

    Returns:
        Normalized structure: {"invoice": {...}, "items": [...]}
    """
    print(f"[DEBUG normalize] Input keys: {list(data.keys())}")

    # Extract header and items from LLM output
    header = data.get("header", {})
    items = data.get("items", [])

    # Normalize invoice fields (header)
    invoice = {}
    for key, value in header.items():
        if value is not None and value != "" and value != 0:
            invoice[key] = value

    # Normalize items - deduplicate by key fields
    unique_items = []
    seen_items = set()

    for item in items:
        if not isinstance(item, dict):
            continue

        # Normalize item name for better deduplication
        item_name = str(item.get("item_name", "")).strip().lower()
        quantity = item.get("quantity", 0)
        unit_price = item.get("unit_price", 0)

        # Create a signature for deduplication (normalized)
        signature = (item_name, quantity, unit_price)

        if signature not in seen_items:
            seen_items.add(signature)
            unique_items.append(item)

    print(f"[DEBUG normalize] Invoice fields: {list(invoice.keys())}")
    print(f"[DEBUG normalize] Unique items: {len(unique_items)}")

    return {
        "invoice": invoice,
        "items": unique_items
    }


def flatten_to_rows(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Flattening Layer: Convert normalized structure into rows deterministically.

    Each row = 1 item + invoice header fields repeated.

    Rules:
    - 1 row per item
    - invoice header fields repeated safely across rows
    - NO LLM calls
    - NO alias resolution
    - NO re-merging

    Args:
        data: Normalized structure from normalize_extraction()

    Returns:
        List of flattened rows
    """
    invoice = data.get("invoice", {})
    items = data.get("items", [])

    print(f"[DEBUG flatten] Invoice fields: {list(invoice.keys())}")
    print(f"[DEBUG flatten] Items to flatten: {len(items)}")

    # If no items, create one row with just invoice
    if not items:
        return [invoice]

    # Create one row per item with invoice fields repeated
    rows = []
    for item in items:
        row = {**invoice, **item}
        rows.append(row)

    print(f"[DEBUG flatten] Generated {len(rows)} rows")
    return rows


def map_to_user_columns(data: Dict[str, Any], custom_columns: List[str]) -> List[Dict[str, Any]]:
    """
    Map schema keys to user column names and reorder.

    This layer:
    1. Maps schema keys (snake_case) to user column names (Title Case)
    2. Reorders columns to match user specification

    Args:
        data: Flattened rows from flatten_to_rows() with schema keys
        custom_columns: List of user-specified column names (UI labels)

    Returns:
        Rows with schema keys mapped to user column names and reordered
    """
    if not custom_columns or not data:
        return data

    # Build mapping from schema keys to user column names
    schema_to_user = {
        "company_name": "Company Name",
        "address": "Address",
        "website": "Website",
        "email": "Email",
        "phone": "Phone",
        "fax": "Fax",
        "tax_id_number": "Tax ID Number",
        "purchase_order_number": "Purchase Order Number",
        "bill_to": "Bill To",
        "ship_to": "Ship To",
        "item_name": "Item Name",
        "description": "Description",
        "quantity": "Quantity",
        "unit_price": "Unit Price",
        "line_total": "Line Total",
        "subtotal": "Subtotal",
        "taxes": "Taxes",
        "total_amount": "Total Amount",
        "balance_due": "Balance Due",
        "invoice_number": "Invoice Number",
        "date": "Date",
        "vendor_name": "Vendor Name",
        "customer_name": "Customer Name"
    }

    # Map each row from schema keys to user column names
    mapped_rows = []
    for row in data:
        mapped_row = {}
        for schema_key, value in row.items():
            user_col = schema_to_user.get(schema_key, schema_key.replace("_", " ").title())
            mapped_row[user_col] = value
        mapped_rows.append(mapped_row)

    # Reorder columns to match user specification
    # Only include columns that exist in the data
    existing_columns = set()
    for row in mapped_rows:
        existing_columns.update(row.keys())

    ordered_columns = [col for col in custom_columns if col in existing_columns]
    remaining_columns = [col for col in existing_columns if col not in ordered_columns]
    final_column_order = ordered_columns + remaining_columns

    # Reorder each row
    ordered_rows = []
    for row in mapped_rows:
        ordered_row = {col: row[col] for col in final_column_order if col in row}
        ordered_rows.append(ordered_row)

    return ordered_rows

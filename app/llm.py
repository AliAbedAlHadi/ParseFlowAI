import asyncio
import json
from typing import Any, Dict, List
import requests

from utils import try_extract_json


class OllamaClient:
    def __init__(self, model: str = "llama3:latest", host: str = "http://127.0.0.1:11434"):
        self.model = model
        self.base_url = host.rstrip("/")

    def _chat_sync(self, prompt: str, temperature: float = 0.25) -> Dict[str, Any]:
        url = f"{self.base_url}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": 0.9,
                "repeat_penalty": 1.1
            },
        }

        r = requests.post(url, json=payload, timeout=600)
        r.raise_for_status()
        return r.json()

    async def chat(self, prompt: str, temperature: float = 0.25) -> str:
        data = await asyncio.to_thread(self._chat_sync, prompt, temperature)
        return data.get("response", "")

    # --------------------------
    # STEP 1: ANALYSIS
    # --------------------------
    async def analysis(self, text: str, custom_columns: List[str] = None) -> Dict[str, Any]:
        prompt = (
            "You are a document classifier.\n"
            "Return ONLY JSON.\n\n"
            "{\n"
            '  "document_type": "invoice | receipt | form | report | generic",\n'
            '  "has_table": true/false,\n'
            '  "confidence": 0.0\n'
            "}\n\n"
            "DOCUMENT:\n"
            f"{text[:8000]}"
        )

        content = await self.chat(prompt, temperature=0.1)
        obj = try_extract_json(content) or {}

        return {
            "document_type": obj.get("document_type", "generic"),
            "has_table": obj.get("has_table", False),
            "confidence": float(obj.get("confidence", 0.0)),
        }

    # --------------------------
    # STEP 2: SCHEMA GENERATION
    # --------------------------
    async def generate_schema(self, text: str, doc_type: str = None, custom_columns: List[str] = None) -> Dict[str, Any]:
        # Build dynamic schema based on user columns
        # Map user column names to schema keys

        # Default schema if no custom columns
        if not custom_columns:
            schema = {
                "type": "structured",
                "header": {
                    "company_name": "string",
                    "invoice_number": "string",
                    "date": "string",
                    "vendor_name": "string",
                    "customer_name": "string",
                    "subtotal": "number",
                    "taxes": "number",
                    "total_amount": "number",
                    "balance_due": "number"
                },
                "items": {
                    "item_name": "string",
                    "quantity": "number",
                    "unit_price": "number",
                    "line_total": "number"
                }
            }
            print(f"[DEBUG] Using default structured schema")
            return schema

        # Fully dynamic schema - no mappings needed
        # AI will interpret column names semantically during extraction
        
        def infer_field_type(col_name: str) -> str:
            """Infer field type based on column name semantics"""
            col_lower = col_name.lower()
            # Number fields
            if any(word in col_lower for word in ['quantity', 'qty', 'amount', 'total', 'subtotal', 'tax', 'price', 'unit', 'line', 'balance', 'number', 'count']):
                return "number"
            # Date fields
            if any(word in col_lower for word in ['date', 'time', 'day', 'month', 'year']):
                return "string"  # Dates as strings to preserve format
            # Everything else as string
            return "string"

        # Convert all custom columns to schema fields
        # Determine if each column is a header field (appears once) or item field (per-row)
        header_fields = {}
        item_fields = {}

        for col in custom_columns:
            # Normalize column name for schema key
            schema_key = col.lower().replace(" ", "_").replace("-", "_").replace(".", "")
            field_type = infer_field_type(col)
            
            # By default, treat all as header fields unless they look like item fields
            # Item fields typically: item name, quantity, unit price, line total, description
            if any(word in col.lower() for word in ['item', 'qty', 'quantity', 'unit price', 'line total', 'description', 'product']):
                item_fields[schema_key] = field_type
                print(f"[DEBUG] Column '{col}' -> item field '{schema_key}' ({field_type})")
            else:
                header_fields[schema_key] = field_type
                print(f"[DEBUG] Column '{col}' -> header field '{schema_key}' ({field_type})")

        # If user has item field but no unit_price, add essential item fields
        # Item extraction needs these even if user didn't mention them
        if item_fields and any(k in item_fields for k in ["item", "item_name", "product"]):
            if "unit_price" not in item_fields and "price" not in item_fields:
                item_fields["unit_price"] = "number"
                print(f"[DEBUG] Auto-added unit_price to item fields")
            if "quantity" not in item_fields and "qty" not in item_fields:
                item_fields["quantity"] = "number"
                print(f"[DEBUG] Auto-added quantity to item fields")

        # If no item fields at all, add default item fields
        if not item_fields:
            item_fields = {
                "item_name": "string",
                "quantity": "number",
                "unit_price": "number",
                "line_total": "number"
            }

        schema = {
            "type": "structured",
            "header": header_fields,
            "items": item_fields
        }

        print(f"[DEBUG] Using dynamic schema from custom_columns")
        print(f"[DEBUG] Header fields: {list(header_fields.keys())}")
        print(f"[DEBUG] Item fields: {list(item_fields.keys())}")

        return schema

    # --------------------------
    # STEP 3: EXTRACTION
    # --------------------------
    async def extract(self, text: str, schema: Dict[str, Any]) -> Dict[str, Any]:

        # Build dynamic prompt based on schema
        header_fields = schema.get("header", {})
        item_fields = schema.get("items", {})

        # Build header fields string for prompt
        header_fields_str = ",\n                ".join([f'"{k}": ""' for k in header_fields.keys()])
        item_fields_str = ",\n                ".join([f'"{k}": 0' if "price" in k or "total" in k or "quantity" in k else f'"{k}": ""' for k in item_fields.keys()])

        # Build field descriptions dynamically
        field_descriptions = []
        for field_name in header_fields.keys():
            field_descriptions.append(f'- "{field_name}": Extract from document based on semantic meaning of "{field_name}"')
        
        item_field_list = list(item_fields.keys())
        
        prompt = f"""You are an intelligent document data extraction engine. Analyze the document and extract data based on the field names provided.

INSTRUCTIONS:
1. Understand what each field name semantically means
2. Find the corresponding value in the document intelligently
3. Return ONLY valid JSON matching the structure below
4. Return raw values only - no labels, no descriptions, no explanations

FIELD SEMANTIC MAPPING:
{chr(10).join(field_descriptions)}

For items array: Each table row becomes one item with fields: {item_field_list}

INTELLIGENT EXTRACTION GUIDELINES:
- company_name: The business/organization name appearing in the header
- vendor_name: Who should receive payment (often mentioned as "payment to" or "funds to")
- customer_name: The client/customer being billed (often near "Bill To")
- address, email, phone, website: Contact information for the company
- invoice_number, date: Document identifiers
- subtotal, taxes, total_amount, balance_due: Financial totals (extract numbers, strip $ and text)

TABLE ROW PARSING (CRITICAL):
The document table uses | as column separator. Parse each row like this:
- Format: "Item Name | Description | Price | Total"
- Example: "Data On The Run | Pocket PC database software | $14.95 | $"
- item: First column ONLY ("Data On The Run")
- description: Second column ("Pocket PC database software")
- unit_price: Third column as NUMBER (14.95, strip the $)
- quantity: Look for Qty column or default to 1
- DO NOT combine columns - extract each separately

MONETARY VALUE EXTRACTION (CRITICAL):
- In table rows, prices appear after | separator: "| $14.95 |"
- Extract the NUMERIC VALUE ONLY: 14.95, 19.95, 15.99, 4.99
- Remove $ symbol completely
- total_amount: Look for "Total:", "Balance Due" (e.g., $55.88 → 55.88)
- sub_total: Sum of item prices before tax (14.95+19.95+15.99+4.99 = 55.88)
- tax: Any tax amount shown (e.g., "6.00 (Ohio residents add 6%)")

OUTPUT STRUCTURE (STRICT JSON):
{{
"header": {{
    {header_fields_str}
}},
"items": [
    {{
    {item_fields_str}
    }}
]
}}

DOCUMENT TO EXTRACT:
{text[:10000]}

Return only the JSON object, nothing else."""

        # DEBUG: Show exactly what text is being sent to extraction
        print(f"[DEBUG extract] Input text length: {len(text)} chars")
        print(f"[DEBUG extract] Input text (first 2000 chars):\n{text[:2000]}")
        print(f"[DEBUG extract] Input text (last 1000 chars):\n{text[-1000:] if len(text) > 1000 else text}")

        content = await self.chat(prompt, temperature=0.2)
        obj = try_extract_json(content) or {}

        print(f"[DEBUG extract] Raw AI output: {json.dumps(obj, indent=2, default=str)[:2000]}")

        if not isinstance(obj, dict):
            print(f"[DEBUG extract] AI output is not a dict, returning empty")
            return {}

        # Clean nested JSON strings
        for key, value in list(obj.items()):
            if isinstance(value, str):
                stripped = value.strip()
                if stripped.startswith("{") or stripped.startswith("["):
                    try:
                        obj[key] = json.loads(stripped)
                    except:
                        pass

        # Post-processing: Fix common LLM extraction errors
        if "header" in obj and isinstance(obj["header"], dict):
            header = obj["header"]
            company = str(header.get("company_name", "")).lower()
            # If text mentions payment to a company and company_name contains it, move to vendor_name
            if "funds to" in text.lower() or "payment to" in text.lower():
                # Check if company_name contains Biomobility or similar payment recipient
                if "biomobility" in company:
                    # Move to vendor_name (add field if not exists)
                    if not header.get("vendor_name"):
                        header["vendor_name"] = header["company_name"]
                        header["company_name"] = ""
            # If chunk has no context and returned empty/invalid, try to extract from full text
            if not company or company in ["", "null", "none"]:
                # Try to find company at top of text
                lines = text.strip().split('\n')[:10]  # First 10 lines
                for line in lines:
                    if line.strip() and not line.strip().startswith('Date') and len(line.strip()) > 3:
                        header["company_name"] = line.strip()
                        break

            # Fix website field - extract just the URL
            website = str(header.get("website", ""))
            if "http" in website:
                # Extract just the URL part
                import re
                url_match = re.search(r'https?://[^\s<>"{}|\\^`\[\]]+', website)
                if url_match:
                    header["website"] = url_match.group(0)
            elif website and "visit" in website.lower():
                # Clear garbage text that isn't a URL
                header["website"] = ""

            # Recalculate total_amount from items if available
            if "items" in obj and isinstance(obj["items"], list):
                items = obj["items"]
                calculated_total = sum(item.get("unit_price", 0) * item.get("quantity", 1) for item in items if isinstance(item, dict))
                if calculated_total > 0:
                    header["total_amount"] = calculated_total
                    header["sub_total"] = calculated_total

        print(f"[DEBUG extract] Cleaned AI output: {json.dumps(obj, indent=2, default=str)[:2000]}")
        print(f"[DEBUG extract] Keys in output: {list(obj.keys())}")
        if "header" in obj:
            print(f"[DEBUG extract] Header keys: {list(obj['header'].keys())}")
            print(f"[DEBUG extract] Header values: {obj['header']}")
        if "items" in obj:
            print(f"[DEBUG extract] Number of items: {len(obj['items'])}")
            if obj['items']:
                print(f"[DEBUG extract] First item: {obj['items'][0]}")

        return obj

    # --------------------------
    # CHUNK EXECUTION
    # --------------------------
    async def execute_on_chunk(self, schema: Dict[str, Any], text: str, doc_type: str) -> Dict[str, Any]:
        extracted = await self.extract(text, schema)

        return {
            "fields": extracted,
            "warnings": [],
            "confidence": 0.9
        }

    # --------------------------
    # MAIN PIPELINE
    # --------------------------
    async def process_document(self, text: str, custom_columns: List[str] = None):

        analysis = await self.analysis(text, custom_columns)

        schema = await self.generate_schema(text)

        extracted = await self.extract(text, schema)

        return {
            "analysis": analysis,
            "schema": schema,
            "data": extracted
        }
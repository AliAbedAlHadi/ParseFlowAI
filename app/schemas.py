from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class HardwareProfile(BaseModel):
    gpu: str
    cpu_cores: int
    ram_gb: int
    mode: str


class ProcessRequest(BaseModel):
    custom_columns: Optional[List[str]] = None


class ProcessResponse(BaseModel):
    document_type: str
    hardware_profile: HardwareProfile
    structured_data: List[Dict[str, Any]]
    confidence_scores: Dict[str, float]
    extraction_schema: Dict[str, Any]
    confidence: float
    excel_file_path: str
    warnings: List[str]


class HealthResponse(BaseModel):
    status: str
    is_model_active: bool
    hardware: HardwareProfile
    errors: List[str]


class LicenseRequest(BaseModel):
    license_key: str


class LicenseResponse(BaseModel):
    ok: bool
    message: str
    device: Optional[str] = None


class HistoryItem(BaseModel):
    id: int
    created_at: str
    document_type: Optional[str]
    hardware_profile: Dict[str, Any]
    confidence: float
    excel_file_path: str
    warnings: List[str]


class HistoryResponse(BaseModel):
    items: List[HistoryItem]


# --- FIXED SCHEMAS REGISTRY ---

DOCUMENT_SCHEMAS = {
    "invoice": {
        "company": {"type": "string", "description": "The name of the company issuing the invoice"},
        "address": {"type": "string", "description": "Full billing or shipping address"},
        "email": {"type": "string", "description": "Contact email"},
        "phone": {"type": "string", "description": "Contact phone number"},
        "invoice_date": {"type": "string", "description": "Date of invoice in YYYY-MM-DD format"},
        "customer": {"type": "string", "description": "The name of the customer receiving the invoice"},
        "items": {
            "type": "array",
            "description": "List of line items",
            "items_schema": {
                "description": "string",
                "quantity": "integer",
                "price": "float"
            }
        },
        "subtotal": {"type": "float", "description": "Total amount before tax"},
        "tax": {"type": "float", "description": "Tax amount"},
        "total": {"type": "float", "description": "Final total amount including tax"}
    },
    "receipt": {
        "store_name": {"type": "string"},
        "date": {"type": "string"},
        "total": {"type": "float"},
        "currency": {"type": "string"},
        "items": {
            "type": "array",
            "items_schema": {
                "description": "string",
                "price": "float"
            }
        }
    },
    "form": {
        "name": {"type": "string"},
        "id_number": {"type": "string"},
        "date_of_birth": {"type": "string"},
        "address": {"type": "string"},
        "signature_present": {"type": "boolean"}
    },
    "generic": {
        "title": {"type": "string"},
        "summary": {"type": "string"},
        "key_entities": {"type": "array"},
        "dates": {"type": "array"}
    }
}

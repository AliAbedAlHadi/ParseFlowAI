from typing import Any, Dict, List, Optional
import os
import json
import traceback
import tempfile
from contextlib import asynccontextmanager
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from hardware import detect_hardware
from llm import OllamaClient
from pipeline import run_pipeline
from db import init_db, get_history, save_edited_data, get_edited_data
from licenses import validate_and_activate
from schemas import ProcessResponse, HealthResponse, LicenseRequest, LicenseResponse, HistoryResponse
from utils import ensure_dirs, now_ts


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    ensure_dirs()
    init_db()
    yield
    # Shutdown logic (if any)


app = FastAPI(title="ParseFlow AI", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure directories exist before mounting
dirs = ensure_dirs()
app.mount("/exports", StaticFiles(directory=dirs["exports"]), name="exports")


@app.get("/health", response_model=HealthResponse)
def health():
    hp = detect_hardware()
    model_ok = OllamaClient().model_status().get("ok", False)
    return {
        "status": "ok" if model_ok else "degraded",
        "is_model_active": bool(model_ok),
        "hardware": {"gpu": hp["gpu"], "cpu_cores": hp["cpu_cores"], "ram_gb": hp["ram_gb"], "mode": hp["mode"]},
        "errors": [] if model_ok else ["Ollama not reachable"],
    }


@app.post("/license-check", response_model=LicenseResponse)
def license_check(req: LicenseRequest):
    res = validate_and_activate(req.license_key)
    return res


@app.get("/history", response_model=HistoryResponse)
def history():
    items = get_history()
    return {"items": items}


@app.post("/save-edited-data")
async def save_edited(session_id: str = Form(...), data: str = Form(...)):
    try:
        from utils import now_ts
        data_list = json.loads(data)
        save_edited_data(session_id, data_list)
        return JSONResponse(content={"success": True, "message": "Data saved successfully"})
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "message": str(e)})


@app.post("/export-edited-data")
async def export_edited(data: str = Form(...)):
    try:
        from export import export_to_excel, cleanup_old_exports
        from utils import now_ts, ensure_dirs
        import pandas as pd

        data_list = json.loads(data)

        # Use temporary file for export
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp_file:
            output_path = tmp_file.name

        # Create DataFrame from edited data
        df = pd.DataFrame(data_list)

        # Export to Excel
        df.to_excel(output_path, index=False, engine='openpyxl')

        # Generate filename for download
        timestamp = now_ts().replace(":", "-").replace(" ", "_")
        filename = f"edited_export_{timestamp}.xlsx"

        # Copy to exports directory for serving
        dirs = ensure_dirs()
        export_path = os.path.join(dirs["exports"], filename)
        import shutil
        shutil.copy2(output_path, export_path)

        # Delete temporary file
        os.unlink(output_path)
        print(f"[DEBUG] Deleted temporary export file: {output_path}")

        # Clean up old export files
        cleanup_old_exports(dirs["exports"])

        return JSONResponse(content={"success": True, "excel_file_path": export_path, "filename": filename})
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "message": str(e)})


@app.post("/process-document", response_model=ProcessResponse)
async def process_document(file: UploadFile = File(...), custom_columns: Optional[str] = Form(None)):
    print(f"[DEBUG API] Received custom_columns: {custom_columns} (type: {type(custom_columns)})")
    try:
        # Parse custom_columns if provided as a JSON string
        cols = None
        if custom_columns:
            try:
                # Try parsing as JSON array first
                cols = json.loads(custom_columns)
                if not isinstance(cols, list):
                    cols = [str(cols)]
            except:
                # Fallback to comma-separated string
                cols = [c.strip() for c in custom_columns.split(",") if c.strip()]

        # 🛡️ Debug: Ensure columns are captured
        print(f"[DEBUG API] Parsed cols: {cols}")

        # Use temporary file for upload
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp_file:
            tmp_path = tmp_file.name
            tmp_file.write(await file.read())

        try:
            result = await run_pipeline(tmp_path, custom_columns=cols)
            return JSONResponse(content=result)
        finally:
            # Delete temporary file after processing
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
                print(f"[DEBUG] Deleted temporary file: {tmp_path}")
    except Exception as e:
        tb = traceback.format_exc()
        print(f"ERROR: {str(e)}")
        print(tb)  # Print full traceback to terminal
        
        # Log to file for later inspection
        dirs = ensure_dirs()
        log_file = os.path.join(dirs["logs"], "error.log")
        with open(log_file, "a") as f:
            f.write(f"\n[{now_ts()}] ERROR: {str(e)}\n{tb}\n{'-'*50}\n")
            
        return JSONResponse(
            status_code=500,
            content={
                "document_type": "",
                "hardware_profile": {"gpu": "", "cpu_cores": 0, "ram_gb": 0, "mode": "low"},
                "structured_data": [],
                "schema": {},
                "confidence": 0.0,
                "excel_file_path": "",
                "warnings": [str(e), tb],
            },
        )
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",   # change if your filename is different
        host="0.0.0.0",
        port=8000,
        reload=True
    )
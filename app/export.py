import os
import json
import pandas as pd
import time
from typing import Any, Dict, List
from utils import ensure_dirs, now_ts


# 🔥 Normalize keys (snake_case → Title Case)
def normalize_key(key: str) -> str:
    return key.replace("_", " ").title()


def export_to_excel(structured_data: List[Dict[str, Any]], custom_columns: List[str] = None) -> str:
    dirs = ensure_dirs()
    ts = now_ts()
    out_path = os.path.join(dirs["exports"], f"parseflow_{ts}.xlsx")

    # Export Layer: Only handles formatting and writing
    # Data is already flattened and ordered by previous layers

    # Format values (convert complex types to strings)
    rows = []
    for row in structured_data:
        clean_row = {}
        for k, v in row.items():
            if isinstance(v, (list, dict)):
                v = json.dumps(v)
            clean_row[k] = v
        rows.append(clean_row)

    print(f"[DEBUG export] Number of rows to export: {len(rows)}")

    df = pd.DataFrame(rows)

    # Handle empty dataframe - create empty sheet with headers if available
    if df.empty:
        # If we have rows but they're empty dicts, try to get column names from first row
        if structured_data and isinstance(structured_data[0], dict):
            df = pd.DataFrame(columns=list(structured_data[0].keys()))
        else:
            # Create empty dataframe with no columns
            df = pd.DataFrame()

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Data")

    # Clean up old export files (older than 1 hour)
    cleanup_old_exports(dirs["exports"])

    return out_path


def cleanup_old_exports(exports_dir: str, max_age_hours: int = 1):
    """Delete export files older than max_age_hours"""
    try:
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600

        for filename in os.listdir(exports_dir):
            if filename.endswith('.xlsx'):
                file_path = os.path.join(exports_dir, filename)
                file_age = current_time - os.path.getmtime(file_path)

                if file_age > max_age_seconds:
                    os.unlink(file_path)
                    print(f"[DEBUG] Cleaned up old export file: {filename}")
    except Exception as e:
        print(f"[DEBUG] Error cleaning up old exports: {e}")
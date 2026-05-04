import os
import json
import sqlite3
from typing import Any, Dict, List, Optional, Tuple
from utils import ensure_dirs


def db_path() -> str:
    dirs = ensure_dirs()
    return os.path.join(dirs["data"], "parseflow.sqlite3")


def get_conn() -> sqlite3.Connection:
    p = db_path()
    conn = sqlite3.connect(p, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            document_type TEXT,
            hardware_profile TEXT NOT NULL,
            confidence REAL NOT NULL,
            excel_file_path TEXT NOT NULL,
            warnings TEXT NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS license (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            license_key TEXT NOT NULL,
            device_hash TEXT NOT NULL,
            activated INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS edited_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            data_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()


def add_history(created_at: str, document_type: str, hardware_profile: Dict[str, Any], confidence: float, excel_file_path: str, warnings: List[str]) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO history (created_at, document_type, hardware_profile, confidence, excel_file_path, warnings) VALUES (?, ?, ?, ?, ?, ?)",
        (created_at, document_type, json.dumps(hardware_profile), confidence, excel_file_path, json.dumps(warnings)),
    )
    conn.commit()
    conn.close()


def get_history(limit: int = 50) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, created_at, document_type, hardware_profile, confidence, excel_file_path, warnings FROM history ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    out = []
    for r in rows:
        out.append(
            {
                "id": r["id"],
                "created_at": r["created_at"],
                "document_type": r["document_type"],
                "hardware_profile": json.loads(r["hardware_profile"]),
                "confidence": r["confidence"],
                "excel_file_path": r["excel_file_path"],
                "warnings": json.loads(r["warnings"]),
            }
        )
    return out


def get_license() -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT license_key, device_hash, activated, created_at FROM license WHERE id=1")
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "license_key": row["license_key"],
        "device_hash": row["device_hash"],
        "activated": bool(row["activated"]),
        "created_at": row["created_at"],
    }


def set_license(license_key: str, device_hash: str, activated: bool, created_at: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM license WHERE id=1")
    cur.execute(
        "INSERT INTO license (id, license_key, device_hash, activated, created_at) VALUES (1, ?, ?, ?, ?)",
        (license_key, device_hash, 1 if activated else 0, created_at),
    )
    conn.commit()
    conn.close()


def save_edited_data(session_id: str, data: List[Dict[str, Any]]) -> int:
    conn = get_conn()
    cur = conn.cursor()
    from utils import now_ts
    cur.execute(
        "INSERT INTO edited_data (session_id, data_json, created_at) VALUES (?, ?, ?)",
        (session_id, json.dumps(data), now_ts()),
    )
    conn.commit()
    last_id = cur.lastrowid
    conn.close()
    return last_id


def get_edited_data(session_id: str) -> Optional[List[Dict[str, Any]]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT data_json FROM edited_data WHERE session_id = ? ORDER BY id DESC LIMIT 1", (session_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return json.loads(row["data_json"])

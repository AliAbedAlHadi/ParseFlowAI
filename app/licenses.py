from typing import Dict
from db import get_license, set_license
from utils import device_fingerprint, now_ts


def validate_and_activate(license_key: str) -> Dict:
    if not license_key or len(license_key) < 8:
        return {"ok": False, "message": "invalid_license_key"}
    device = device_fingerprint()
    current = get_license()
    if current:
        if current["device_hash"] != device:
            return {"ok": False, "message": "device_mismatch"}
        if current["license_key"] != license_key:
            return {"ok": False, "message": "license_mismatch"}
        return {"ok": True, "message": "already_activated"}
    set_license(license_key=license_key, device_hash=device, activated=True, created_at=now_ts())
    return {"ok": True, "message": "activated", "device": device}

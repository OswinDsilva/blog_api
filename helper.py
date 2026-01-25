from typing import Dict
from datetime import datetime
import base64
import json
import binascii
from fastapi import HTTPException,status

def encode_cursor(created_at : datetime, post_id : int) -> str:
    data = {"created_at" : created_at.isoformat(), "id" : post_id}
    return base64.b64encode(json.dumps(data).encode()).decode()

def decode_cursor(cursor: str) -> Dict:
    try:
        decoded = base64.b64decode(cursor)
        data = json.loads(decoded)
        data["created_at"] = datetime.fromisoformat(data["created_at"])
        return data
    except (binascii.Error, json.JSONDecodeError, KeyError, ValueError):
        raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "Invalid cursor format")
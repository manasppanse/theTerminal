"SHA-256 Verification Helpers for Raw Archive Content."

from __future__ import annotations

import hashlib

def sha256_hex(data: bytes) -> str:
    "Return the SHA-256 Hex Digest for the Provided Bytes."
    return hashlib.sha256(data).hexdigest()

def verify_document(doc_id: str, raw_bytes: bytes) -> bool:
    "Check whether Raw Bytes Hash to the Expected Document ID."
    return sha256_hex(raw_bytes).casefold() == doc_id.strip().casefold()

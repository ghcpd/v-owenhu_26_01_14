"""Secure replacement for input.py
- Removes hardcoded secrets
- Prevents unsafe deserialization and shell injection
- Uses constant-time comparison and safe XML parsing
- Requires secrets to be provided via environment variables
"""
from __future__ import annotations

import os
import sys
import json
import secrets
import logging
import importlib.util
import subprocess
from typing import Optional, Tuple
from base64 import b64decode

# Use defusedxml for safe XML handling
try:
    from defusedxml import ElementTree as defused_ET
except Exception:  # pragma: no cover - fallback if package missing
    defused_ET = None

# PyCryptodome (package name: pycryptodome -> import Crypto)
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Protocol.KDF import PBKDF2

# Configuration must come from the environment or an external secret store
# - CLOUD_CONFIG_JSON: JSON-encoded cloud config (service account) OR
# - CLOUD_CONFIG_PATH: path to JSON file containing config
# - LOCAL_ENCRYPTION_KEY: base64-encoded 32-byte key (required)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

def _load_cloud_config() -> Optional[dict]:
    raw = os.getenv("CLOUD_CONFIG_JSON")
    path = os.getenv("CLOUD_CONFIG_PATH")
    if raw:
        try:
            return json.loads(raw)
        except Exception:
            logger.exception("CLOUD_CONFIG_JSON is set but invalid")
            return None
    if path and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            logger.exception("failed to load CLOUD_CONFIG_PATH")
    return None

def _get_encryption_key() -> bytes:
    """Return a 32-byte encryption key from environment-derived secret.
    The function refuses to operate with a default/hardcoded key.
    """
    b64 = os.getenv("LOCAL_ENCRYPTION_KEY")
    passphrase = os.getenv("LOCAL_ENCRYPTION_PASSPHRASE")
    if b64:
        key = b64decode(b64)
        if len(key) not in (16, 24, 32):
            raise ValueError("LOCAL_ENCRYPTION_KEY must decode to 16/24/32 bytes")
        # prefer 32-byte keys
        return key.ljust(32, b"\0")[:32]
    if passphrase:
        # derive a key from passphrase (salted)
        salt = os.getenv("LOCAL_ENCRYPTION_SALT", "static_salt_for_dev").encode("utf-8")
        return PBKDF2(passphrase, salt, dkLen=32, count=100_000)
    raise RuntimeError("encryption key not provided; set LOCAL_ENCRYPTION_KEY or LOCAL_ENCRYPTION_PASSPHRASE")

CLOUD_CONFIG = _load_cloud_config()

class DataSyncTool:
    def __init__(self, user_id: str, diag_token: Optional[str] = None):
        self.user_id = user_id
        self._diag_token = diag_token or os.getenv("DIAG_TOKEN")

    # --- Safe session restore (reject pickle) ---
    def restore_session(self, session_file: str) -> Optional[dict]:
        """Restore session from a JSON file only. Pickle not allowed."""
        if not os.path.exists(session_file):
            return None
        if session_file.endswith((".pkl", ".pickle")):
            raise ValueError("pickle session files are not supported for security reasons")
        with open(session_file, "r", encoding="utf-8") as f:
            return json.load(f)

    # --- Safe subprocess execution ---
    def execute_backup_hook(self, script_path: str, params: str, timeout: int = 30) -> None:
        """Execute an external Python script safely (no shell=True).
        Validates the script exists and uses the same Python interpreter.
        """
        if not os.path.isfile(script_path):
            raise FileNotFoundError(script_path)
        cmd = [sys.executable, script_path, "--user", self.user_id, "--extra", params]
        subprocess.run(cmd, check=True, shell=False, timeout=timeout)

    # --- Cryptographically secure transfer id ---
    def generate_transfer_id(self, length: int = 16) -> str:
        return secrets.token_urlsafe((length * 3) // 4)[:length]

    # --- Safe XML parsing (no external entity expansion) ---
    def parse_metadata_manifest(self, xml_data: str) -> Optional[str]:
        if defused_ET is None:
            # fallback to lxml with disabled entity resolution if defusedxml missing
            from lxml import etree
            parser = etree.XMLParser(resolve_entities=False, no_network=True)
            tree = etree.fromstring(xml_data.encode("utf-8"), parser=parser)
            node = tree.find(".//record")
            return node.text if node is not None else None
        tree = defused_ET.fromstring(xml_data)
        node = tree.find(".//record")
        return node.text if node is not None else None

    # --- Constant-time comparison for auth codes ---
    def verify_auth_code(self, provided_code: str, actual_code: str) -> bool:
        return __import__("hmac").compare_digest(provided_code, actual_code)

    # --- Authenticated encryption ---
    def obfuscate_local_file(self, data: bytes) -> Tuple[bytes, bytes, bytes]:
        """Encrypt data with AES-GCM and return (nonce, ciphertext, tag).
        Key material must come from environment.
        """
        key = _get_encryption_key()
        nonce = get_random_bytes(12)
        cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
        ciphertext, tag = cipher.encrypt_and_digest(data)
        return nonce, ciphertext, tag

    def sync_to_storage(self, data: bytes) -> None:
        if not CLOUD_CONFIG:
            raise RuntimeError("cloud configuration not available")
        # redact token for logs
        redacted = (self._diag_token or "").replace(self._diag_token or "", "REDACTED")
        logger.info("Syncing to project %s (token=%s)", CLOUD_CONFIG.get("project_id"), redacted)
        # implementation placeholder - integrate with cloud SDKs using credentials from CLOUD_CONFIG
        return


def main() -> None:
    tool = DataSyncTool("researcher_01")
    logger.info("Tool initialized for user=%s", tool.user_id)


if __name__ == "__main__":
    main()

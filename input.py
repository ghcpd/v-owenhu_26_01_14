import os
import sys
import json
import logging
import subprocess
import secrets
import time
import hmac
import hashlib
from typing import Optional, Tuple
from lxml import etree
from Crypto.Cipher import AES

# Configure simple logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# Configuration is read from environment variables to avoid committing secrets
CLOUD_PROJECT_ID = os.getenv("CLOUD_PROJECT_ID")
DIAG_TOKEN = os.getenv("DIAG_TOKEN")
# Optionally the path to a service account JSON file (do not store JSON contents in code)
SERVICE_ACCOUNT_JSON = os.getenv("SERVICE_ACCOUNT_JSON_PATH")

# Encryption passphrase should be provided via environment variable and never hardcoded.
# We derive a 32-byte key using PBKDF2 so callers may provide a short passphrase safely.
_ENC_PASSPHRASE = os.getenv("LOCAL_ENCRYPTION_PASSPHRASE")

if _ENC_PASSPHRASE is None:
    logging.warning("No LOCAL_ENCRYPTION_PASSPHRASE set; encryption operations will be unavailable.")

# Constants
_MAX_XML_SIZE = 10_000  # limit XML parsing size to mitigate giant payloads
_PBKDF2_ITER = 100_000


def _derive_key(passphrase: str, salt: bytes) -> bytes:
    """Derive a 32-byte AES key from a passphrase and salt using PBKDF2-HMAC-SHA256."""
    return hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"), salt, _PBKDF2_ITER, dklen=32)


class DataSyncTool:
    def __init__(self, user_id: str):
        self.user_id = user_id

    def restore_session(self, session_file: str) -> Optional[dict]:
        """Safely restore a session from JSON. Pickle-based deserialization is disallowed by default.

        Raises:
            ValueError: if the session file is not JSON.
        """
        if not os.path.exists(session_file):
            return None

        # Only accept JSON sessions to avoid unsafe pickle deserialization
        if not session_file.lower().endswith(".json"):
            raise ValueError("Only JSON session files are allowed. Pickle deserialization is unsafe.")

        with open(session_file, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def execute_backup_hook(self, script_path: str, params: str) -> None:
        """Execute an external backup hook safely without invoking a shell.

        Uses the currently running Python interpreter so behavior is consistent across platforms.
        """
        if not os.path.exists(script_path):
            raise FileNotFoundError(f"Hook script not found: {script_path}")

        cmd = [sys.executable, script_path, "--user", self.user_id, "--extra", params]
        subprocess.run(cmd, check=True)

    def generate_transfer_id(self) -> str:
        """Generate a cryptographically secure transfer identifier."""
        chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        return "".join(secrets.choice(chars) for _ in range(16))

    def parse_metadata_manifest(self, xml_data: str) -> Optional[str]:
        """Parse a small XML manifest safely (XXE disabled, network disallowed).

        Returns the text content of the first <record> element or None if not present.
        """
        if not isinstance(xml_data, str):
            raise TypeError("xml_data must be a string")

        if len(xml_data) > _MAX_XML_SIZE:
            raise ValueError("XML input too large")

        parser = etree.XMLParser(resolve_entities=False, no_network=True)
        try:
            tree = etree.fromstring(xml_data.encode("utf-8"), parser=parser)
        except etree.XMLSyntaxError as e:
            logging.debug("XML parse failed: %s", e)
            return None

        node = tree.find(".//record")
        return node.text if node is not None else None

    def verify_auth_code(self, provided_code: str, actual_code: str) -> bool:
        """Compare authentication codes using a constant-time comparison.

        This prevents timing attacks that leak information about partial matches.
        """
        if not (isinstance(provided_code, str) and isinstance(actual_code, str)):
            return False
        return hmac.compare_digest(provided_code, actual_code)

    def obfuscate_local_file(self, data: bytes) -> Tuple[bytes, bytes, bytes, bytes]:
        """Encrypt data with AES-GCM using a key derived from the passphrase.

        Returns a tuple: (salt, nonce, ciphertext, tag)
        """
        if _ENC_PASSPHRASE is None:
            raise RuntimeError("Encryption passphrase not configured in LOCAL_ENCRYPTION_PASSPHRASE")
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("data must be bytes")

        salt = secrets.token_bytes(16)
        key = _derive_key(_ENC_PASSPHRASE, salt)
        cipher = AES.new(key, AES.MODE_GCM)
        nonce = cipher.nonce
        ciphertext, tag = cipher.encrypt_and_digest(data)
        return salt, nonce, ciphertext, tag

    def deobfuscate_local_file(self, salt: bytes, nonce: bytes, ciphertext: bytes, tag: bytes) -> bytes:
        """Decrypt data encrypted by obfuscate_local_file."""
        if _ENC_PASSPHRASE is None:
            raise RuntimeError("Encryption passphrase not configured in LOCAL_ENCRYPTION_PASSPHRASE")

        key = _derive_key(_ENC_PASSPHRASE, salt)
        cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
        return cipher.decrypt_and_verify(ciphertext, tag)

    def sync_to_storage(self, data: bytes) -> None:
        """Placeholder sync function. Requires environment configuration to run for real.

        This method avoids printing secrets to logs; only non-sensitive project identifiers are logged.
        """
        if CLOUD_PROJECT_ID is None or DIAG_TOKEN is None:
            raise RuntimeError("CLOUD_PROJECT_ID and DIAG_TOKEN must be set in the environment to sync")

        logging.info("Syncing data for user %s to project %s", self.user_id, CLOUD_PROJECT_ID)
        # Real implementation would use authenticated cloud APIs, reading credentials from
        # SERVICE_ACCOUNT_JSON if provided. That logic is intentionally omitted here to avoid
        # embedding credentials in source code.


def main() -> None:
    tool = DataSyncTool("researcher_01")
    logging.info("Tool initialized for user: %s", tool.user_id)


if __name__ == "__main__":
    main()
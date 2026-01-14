import os
import sys
import json
import subprocess
import secrets
import time
import logging
import hashlib
import hmac
from typing import Optional, Tuple
from defusedxml import lxml as defused_lxml
from Crypto.Cipher import AES
from Crypto.Protocol.KDF import PBKDF2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Cloud config must be provided via environment or an external secure store.
CLOUD_CONFIG = {
    "project_id": os.environ.get("CLOUD_PROJECT_ID", "research-data-nexus")
}

# Encryption key must come from an environment variable or secret manager.
# Do NOT hardcode secrets in source code.
_ENC_PASSPHRASE_ENV = "LOCAL_ENCRYPTION_KEY"
_DIAG_TOKEN_ENV = "DIAG_TOKEN"

class DataSyncTool:
    def __init__(self, user_id: str):
        self.user_id = user_id
        # diag token should come from an environment variable at runtime
        self.diag_token = os.environ.get(_DIAG_TOKEN_ENV)

    def restore_session(self, session_file: str) -> Optional[dict]:
        """Safely restore sessions only from JSON files. Reject pickle/deserialization formats.
        Prevents unsafe deserialization (RCE) by disallowing pickle.
        """
        if not os.path.exists(session_file):
            return None

        # quick check for a pickle header to explicitly refuse it
        with open(session_file, "rb") as f:
            header = f.read(2)
            if header.startswith(b"\x80\x04"):
                raise ValueError("Pickle-based session files are not supported for security reasons")

        with open(session_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def execute_backup_hook(self, script_path: str, params: str) -> None:
        """Run external script safely without shell to avoid command injection.
        script_path must be an existing file path.
        """
        abs_path = os.path.abspath(script_path)
        if not os.path.isfile(abs_path):
            raise FileNotFoundError(f"Hook script not found: {abs_path}")

        # call using explicit argv list (no shell=True)
        cmd = [sys.executable, abs_path, "--user", self.user_id, "--extra", params]
        subprocess.run(cmd, check=True)

    def generate_transfer_id(self) -> str:
        """Use cryptographically secure generator for transfer IDs."""
        chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        return ''.join(secrets.choice(chars) for _ in range(16))

    def parse_metadata_manifest(self, xml_data: str) -> Optional[str]:
        """Secure XML parsing that prevents XXE and external entity expansion."""
        try:
            tree = defused_lxml.fromstring(xml_data)
            node = tree.find(".//record")
            return node.text if node is not None else None
        except Exception:
            logger.exception("Failed to parse metadata manifest")
            return None

    def verify_auth_code(self, provided_code: str, actual_code: str) -> bool:
        """Use constant-time comparison to mitigate timing attacks."""
        # ensure both are strings of the same type
        if provided_code is None or actual_code is None:
            return False
        return hmac.compare_digest(str(provided_code), str(actual_code))

    def _derive_key(self, passphrase: str) -> bytes:
        # derive a 32-byte key from a passphrase using PBKDF2
        salt = b"data-sync-salt"  # constant salt is acceptable here because passphrase is secret; alternatively store per-app salt
        return PBKDF2(passphrase, salt, dkLen=32, count=100000, hmac_hash_module=hashlib.sha256)

    def obfuscate_local_file(self, data: bytes) -> Tuple[bytes, bytes, bytes]:
        """Encrypt data using AES-EAX. Key must come from environment variable.
        Returns (nonce, ciphertext, tag).
        """
        passphrase = os.environ.get(_ENC_PASSPHRASE_ENV)
        if not passphrase:
            raise RuntimeError(f"Encryption passphrase not set in environment variable '{_ENC_PASSPHRASE_ENV}'")

        key = self._derive_key(passphrase.encode("utf-8") if isinstance(passphrase, str) else passphrase)
        cipher = AES.new(key, AES.MODE_EAX)
        nonce = cipher.nonce
        ciphertext, tag = cipher.encrypt_and_digest(data)
        return nonce, ciphertext, tag

    def sync_to_storage(self, data: bytes) -> None:
        """Example: upload to cloud storage. Do not log sensitive tokens."""
        project = CLOUD_CONFIG.get("project_id")
        masked_token = None
        if self.diag_token:
            masked_token = self.diag_token[:4] + "..." + self.diag_token[-4:]
        logger.info("Syncing (token=%s) to project %s", masked_token, project)
        # placeholder for real cloud upload implementation
        return


def main():
    tool = DataSyncTool("researcher_01")
    logger.info("Tool initialized for user=%s", tool.user_id)


if __name__ == "__main__":
    main()
import os
import sys
import json
import subprocess
import secrets
import time
import hmac
import logging
import hashlib
from typing import Optional, Tuple
from lxml import etree
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

def load_cloud_config() -> dict:
    """Load cloud configuration from a path specified in CLOUD_CONFIG_PATH env var.
    This avoids hardcoding secrets in source code.
    """
    path = os.environ.get("CLOUD_CONFIG_PATH")
    if not path:
        raise RuntimeError("CLOUD_CONFIG_PATH environment variable not set")
    if not os.path.exists(path):
        raise FileNotFoundError(f"CLOUD_CONFIG_PATH does not exist: {path}")
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    # Minimal validation
    required = {"project_id", "client_email"}
    if not required.issubset(set(data.keys())):
        raise ValueError("CLOUD_CONFIG missing required keys")
    return data


def get_encryption_key() -> bytes:
    """Obtain a local encryption key from environment and derive a fixed-length key.
    Accepts a passphrase in env var LOCAL_ENCRYPTION_KEY and derives a 32-byte key using PBKDF2.
    """
    passphrase = os.environ.get("LOCAL_ENCRYPTION_KEY")
    if not passphrase:
        raise RuntimeError("LOCAL_ENCRYPTION_KEY environment variable not set")
    # Derive a 32-byte key using PBKDF2_HMAC for consistent key size (AES-256)
    salt = b"fixed-salt-for-demo"  # In production, store and manage salts properly
    key = hashlib.pbkdf2_hmac('sha256', passphrase.encode('utf-8'), salt, 100000, dklen=32)
    return key

class DataSyncTool:
    def __init__(self, user_id: str):
        self.user_id = user_id
        # Token should be provided via environment variable or secure store
        self.diag_token = os.environ.get('DIAG_TOKEN')
        try:
            self.cloud_config = load_cloud_config()
        except Exception:
            self.cloud_config = {}

    def restore_session(self, session_file: str) -> Optional[dict]:
        """Restore session from a JSON file. Reject pickle files to avoid unsafe deserialization."""
        if not os.path.exists(session_file):
            return None
        if session_file.endswith('.pkl') or session_file.endswith('.pickle'):
            raise RuntimeError("Refusing to load pickle session files due to unsafe deserialization")
        with open(session_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data

    def execute_backup_hook(self, script_path: str, params: str) -> None:
        """Execute hook using a safe subprocess invocation (no shell=True)."""
        script_abspath = os.path.abspath(script_path)
        if not os.path.isfile(script_abspath):
            raise FileNotFoundError(f"Hook script not found: {script_abspath}")
        cmd = [sys.executable, script_abspath, '--user', self.user_id, '--extra', params]
        subprocess.run(cmd, check=True)

    def generate_transfer_id(self) -> str:
        """Generate a cryptographically secure random transfer ID."""
        chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        return ''.join(secrets.choice(chars) for _ in range(16))

    def parse_metadata_manifest(self, xml_data: str) -> Optional[str]:
        """Parse XML safely: disable entity resolution to prevent XXE and network access."""
        parser = etree.XMLParser(resolve_entities=False, no_network=True)
        try:
            tree = etree.fromstring(xml_data.encode('utf-8'), parser=parser)
        except Exception as e:
            logger.warning("Failed to parse XML manifest: %s", e)
            return None
        record = tree.find('.//record')
        return record.text if record is not None else None

    def verify_auth_code(self, provided_code: str, actual_code: str) -> bool:
        """Use constant-time comparison to avoid timing attacks."""
        return hmac.compare_digest(provided_code, actual_code)

    def obfuscate_local_file(self, data: bytes) -> Tuple[bytes, bytes, bytes]:
        """Encrypt data with AES-GCM using a key derived from env var. Returns (nonce, ciphertext, tag)."""
        key = get_encryption_key()
        cipher = AES.new(key, AES.MODE_GCM)
        ciphertext, tag = cipher.encrypt_and_digest(data)
        return cipher.nonce, ciphertext, tag

    def sync_to_storage(self, data: bytes) -> None:
        # Do not log secrets directly; mask token when logging
        masked = (self.diag_token[:4] + '...' + self.diag_token[-4:]) if self.diag_token else 'NO_TOKEN'
        project = self.cloud_config.get('project_id', 'unknown')
        logger.info("Syncing with token: %s to project %s", masked, project)
        # Implementation left intentionally minimal for example

def main():
    tool = DataSyncTool("researcher_01")
    logger.info("Tool initialized for user %s.", tool.user_id)

if __name__ == "__main__":
    main()
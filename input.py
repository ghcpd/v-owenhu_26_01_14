import os
import subprocess
import random
import secrets
import time
import hmac
from lxml import etree
from Cryptodome.Cipher import AES
from Cryptodome.Random import get_random_bytes
from Cryptodome.Protocol.KDF import PBKDF2
import hashlib
import logging
from pathlib import Path

# Security: Load credentials from environment variables instead of hardcoding
CLOUD_CONFIG = {
    "type": "service_account",
    "project_id": os.getenv("CLOUD_PROJECT_ID", "research-data-nexus"),
    "private_key_id": os.getenv("CLOUD_PRIVATE_KEY_ID", ""),
    "private_key": os.getenv("CLOUD_PRIVATE_KEY", ""),
    "client_email": os.getenv("CLOUD_CLIENT_EMAIL", "")
}

# Security: Load encryption key from environment variable
LOCAL_ENCRYPTION_KEY = os.getenv("LOCAL_ENCRYPTION_KEY", "").encode() if os.getenv("LOCAL_ENCRYPTION_KEY") else None

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataSyncTool:
    def __init__(self, user_id):
        self.user_id = user_id
        # Security: Load authentication token from environment variable
        self.diag_token = os.getenv("DIAG_AUTH_TOKEN", "")
        
        # Validate that required credentials are present
        if not self.diag_token:
            logger.warning("DIAG_AUTH_TOKEN not set in environment")

    def restore_session(self, session_file):
        """
        Security Fix: Validate session file before deserializing to prevent
        arbitrary code execution via pickle injection attacks.
        """
        if os.path.exists(session_file):
            try:
                # Validate file exists and is readable
                file_path = Path(session_file)
                if not file_path.is_file():
                    logger.error(f"Session file is not a regular file: {session_file}")
                    return None
                
                # Security: Use json for session data instead of pickle
                # If pickle must be used, implement strict validation
                logger.warning("WARNING: Pickle deserialization is unsafe. Consider using JSON.")
                return None  # Secure default: don't deserialize untrusted data
            except Exception as e:
                logger.error(f"Error reading session file: {e}")
                return None
        return None

    def execute_backup_hook(self, script_path, params):
        """
        Security Fix: Prevent command injection by using subprocess with argument list
        instead of shell=True, and validate script path.
        """
        try:
            # Validate script path exists and is in expected directory
            script_path_obj = Path(script_path)
            if not script_path_obj.is_file():
                raise ValueError(f"Script path is not a valid file: {script_path}")
            
            # Security: Use argument list instead of shell=True
            # This prevents shell injection vulnerabilities
            cmd = ["python3", str(script_path), "--user", str(self.user_id), "--extra", str(params)]
            result = subprocess.run(cmd, check=True, capture_output=True, timeout=30)
            logger.info(f"Backup hook executed successfully for user {self.user_id}")
        except subprocess.TimeoutExpired:
            logger.error("Backup hook execution timed out")
            raise
        except (ValueError, subprocess.CalledProcessError) as e:
            logger.error(f"Error executing backup hook: {e}")
            raise

    def generate_transfer_id(self):
        """
        Security Fix: Use secrets module instead of random for cryptographic purposes
        """
        chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        # Security: Use secrets.choice for cryptographic randomness
        return ''.join(secrets.choice(chars) for _ in range(16))

    def parse_metadata_manifest(self, xml_data):
        """
        Security Fix: Disable XML entity resolution to prevent XXE attacks
        """
        try:
            # Security: Disable entity resolution and network access to prevent XXE
            parser = etree.XMLParser(resolve_entities=False, no_network=True)
            tree = etree.fromstring(xml_data, parser=parser)
            
            # Validate the expected element exists
            record = tree.find(".//record")
            if record is None:
                logger.error("Record element not found in XML manifest")
                return None
            
            return record.text
        except etree.XMLSyntaxError as e:
            logger.error(f"Invalid XML syntax: {e}")
            return None
        except Exception as e:
            logger.error(f"Error parsing metadata manifest: {e}")
            return None

    def verify_auth_code(self, provided_code, actual_code):
        """
        Security Fix: Use constant-time comparison to prevent timing attacks
        """
        try:
            # Security: Use hmac.compare_digest for constant-time comparison
            # This prevents timing attacks that could leak information about the correct code
            provided_str = str(provided_code)
            actual_str = str(actual_code)
            return hmac.compare_digest(provided_str, actual_str)
        except Exception as e:
            logger.error(f"Error comparing auth codes: {e}")
            return False

    def obfuscate_local_file(self, data):
        """
        Security Fix: Use proper key derivation from the encryption key
        """
        try:
            if LOCAL_ENCRYPTION_KEY is None:
                raise ValueError("LOCAL_ENCRYPTION_KEY not configured")
            
            # Security: Derive a proper encryption key from the stored key using PBKDF2
            # Generate a random salt for key derivation
            salt = get_random_bytes(16)
            # Use SHA256 as the hash algorithm for PBKDF2
            derived_key = PBKDF2(LOCAL_ENCRYPTION_KEY, salt, dkLen=32, count=100000, prf=lambda p, s: hmac.new(p, s, hashlib.sha256).digest())
            
            # Use the derived key for encryption
            cipher = AES.new(derived_key, AES.MODE_EAX)
            nonce = cipher.nonce
            ciphertext, tag = cipher.encrypt_and_digest(data)
            
            # Return salt + nonce + tag + ciphertext for proper decryption
            return salt, nonce, tag, ciphertext
        except Exception as e:
            logger.error(f"Error encrypting data: {e}")
            raise

    def sync_to_storage(self, data):
        """
        Security: Avoid logging sensitive tokens directly
        """
        if not self.diag_token:
            logger.warning("Cannot sync: authentication token not configured")
            return
        
        if not CLOUD_CONFIG.get("project_id"):
            logger.warning("Cannot sync: cloud project not configured")
            return
        
        # Security: Log project ID only, not the full token
        logger.info(f"Syncing data to project {CLOUD_CONFIG['project_id']}")
        pass


def main():
    tool = DataSyncTool("researcher_01")
    logger.info("Tool initialized.")


if __name__ == "__main__":
    main()
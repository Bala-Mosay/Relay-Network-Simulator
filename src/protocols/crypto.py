import base64
import json
from typing import List, Dict, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class CryptoManager:
    def __init__(self, password: bytes = None):
        self.password = password or b'relay_network_simulator_password_32byte!!'
        self.fernet = self._create_fernet()

    def _create_fernet(self) -> Fernet:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'relay_network_salt',
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.password))
        return Fernet(key)

    def encrypt_message(self, message: str) -> str:
        return self.fernet.encrypt(message.encode()).decode()

    def decrypt_message(self, encrypted_message: str) -> str:
        return self.fernet.decrypt(encrypted_message.encode()).decode()

    def create_onion_packet(self, original_message: str, path: List[str]) -> List[str]:
        layers = []
        current_message = original_message

        for node_id in reversed(path):
            layer_data = {
                'next_hop': path[path.index(node_id) + 1] if path.index(node_id) + 1 < len(path) else 'DESTINATION',
                'payload': current_message
            }
            current_message = self.encrypt_message(json.dumps(layer_data))
            layers.insert(0, current_message)

        return layers

    def peel_onion_layer(self, encrypted_layer: str) -> Dict[str, Any]:
        try:
            decrypted = self.decrypt_message(encrypted_layer)
            return json.loads(decrypted)
        except Exception as e:
            raise ValueError(f"Failed to decrypt onion layer: {e}")
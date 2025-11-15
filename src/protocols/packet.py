import json
from typing import List, Optional
from enum import Enum


class MessageType(Enum):
    DATA = "data"
    CONTROL = "control"
    ROUTING = "routing"
    HEARTBEAT = "heartbeat"


class Packet:
    def __init__(self, packet_id: str, source_id: str, destination_id: str,
                 message_type: MessageType, payload: str, timestamp: float,
                 ttl: int = 10, path: Optional[List[str]] = None):
        self.packet_id = packet_id
        self.source_id = source_id
        self.destination_id = destination_id
        self.message_type = message_type
        self.payload = payload
        self.timestamp = timestamp
        self.ttl = ttl
        self.path = path or []

    def add_path_node(self, node_id: str):
        self.path.append(node_id)

    def get_previous_node(self) -> Optional[str]:
        return self.path[-2] if len(self.path) >= 2 else None

    def to_dict(self):
        return {
            'packet_id': self.packet_id,
            'source_id': self.source_id,
            'destination_id': self.destination_id,
            'message_type': self.message_type.value,
            'payload': self.payload,
            'timestamp': self.timestamp,
            'ttl': self.ttl,
            'path': self.path
        }
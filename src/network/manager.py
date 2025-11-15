import asyncio
import json
import logging
import time
import uuid
from typing import Dict, List, Optional

# ABSOLUTE IMPORTS
from src.protocols.packet import Packet, MessageType
from src.network.node import Node

class NetworkManager:
    def __init__(self):
        self.nodes: Dict[str, Node] = {}
        self.message_log: List[Packet] = []
        self.logger = logging.getLogger("NetworkManager")
        self._setup_logger()
        self.is_running = False

    def _setup_logger(self):
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)

    async def add_node(self, node_id: str) -> Node:
        if node_id in self.nodes:
            raise ValueError(f"Node {node_id} already exists")

        node = Node(node_id, self)
        self.nodes[node_id] = node

        await self._update_routing_tables()

        self.logger.info(f"Added node {node_id}. Total nodes: {len(self.nodes)}")
        return node

    async def remove_node(self, node_id: str):
        if node_id in self.nodes:
            await self.nodes[node_id].stop()
            del self.nodes[node_id]
            await self._update_routing_tables()
            self.logger.info(f"Removed node {node_id}")

    async def send_packet(self, packet: Packet):
        self.message_log.append(packet)

        if packet.destination_id in self.nodes:
            await self.nodes[packet.destination_id].receive_packet(packet)
        else:
            self.logger.warning(f"Destination node {packet.destination_id} not found")

    async def send_packet_to_node(self, packet: Packet, node_id: str):
        if node_id in self.nodes:
            await self.nodes[node_id].receive_packet(packet)
        else:
            self.logger.warning(f"Node {node_id} not found")

    async def _update_routing_tables(self):
        node_ids = list(self.nodes.keys())

        for node_id, node in self.nodes.items():
            neighbors = [n for n in node_ids if n != node_id]
            neighbors = neighbors[:min(3, len(neighbors))]

            node.neighbors = neighbors

            routing_table = {}
            for dest_id in node_ids:
                if dest_id == node_id:
                    continue
                if dest_id in neighbors:
                    routing_table[dest_id] = dest_id
                elif neighbors:
                    routing_table[dest_id] = neighbors[0]

            node.routing_table = routing_table

            control_packet = Packet(
                packet_id=str(uuid.uuid4()),
                source_id="NETWORK_MANAGER",
                destination_id=node_id,
                message_type=MessageType.CONTROL,
                payload=json.dumps({
                    'command': 'ROUTING_UPDATE',
                    'routing_table': routing_table,
                    'neighbors': neighbors
                }),
                timestamp=time.time()
            )
            await self.send_packet(control_packet)

    def get_network_stats(self) -> Dict:
        total_stats = {
            'total_packets_received': 0,
            'total_packets_forwarded': 0,
            'total_packets_dropped': 0,
            'total_encryption_operations': 0,
            'node_stats': {}
        }

        for node_id, node in self.nodes.items():
            total_stats['node_stats'][node_id] = node.stats
            total_stats['total_packets_received'] += node.stats['packets_received']
            total_stats['total_packets_forwarded'] += node.stats['packets_forwarded']
            total_stats['total_packets_dropped'] += node.stats['packets_dropped']
            total_stats['total_encryption_operations'] += node.stats['encryption_operations']

        total_stats['total_nodes'] = len(self.nodes)
        total_stats['total_messages'] = len(self.message_log)

        return total_stats

    def visualize_network(self):
        print("\n" + "=" * 60)
        print("NETWORK VISUALIZATION & STATISTICS")
        print("=" * 60)

        for node_id, node in self.nodes.items():
            print(f"🔗 Node {node_id}")
            print(f"   Neighbors: {node.neighbors}")
            print(
                f"   Stats: Rcvd={node.stats['packets_received']}, Fwd={node.stats['packets_forwarded']}, Drop={node.stats['packets_dropped']}")

        stats = self.get_network_stats()
        print(f"\n📊 NETWORK SUMMARY:")
        print(f"   Total Nodes: {stats['total_nodes']}")
        print(f"   Total Messages: {stats['total_messages']}")
        print(f"   Total Packets Received: {stats['total_packets_received']}")
        print(f"   Total Packets Forwarded: {stats['total_packets_forwarded']}")
        print(f"   Total Encryption Operations: {stats['total_encryption_operations']}")

        if self.message_log:
            print(f"\n📨 RECENT MESSAGES (last 5):")
            for msg in self.message_log[-5:]:
                path_str = ' -> '.join(msg.path) if msg.path else 'direct'
                payload_preview = msg.payload[:40] + '...' if len(msg.payload) > 40 else msg.payload
                print(f"   {msg.source_id} → {msg.destination_id}: {payload_preview} (Path: {path_str})")

        print("=" * 60)
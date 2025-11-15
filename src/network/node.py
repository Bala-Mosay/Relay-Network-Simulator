import asyncio
import json
import logging
import time
import uuid
import random
from typing import Dict, List, Optional

# ABSOLUTE IMPORTS
from src.protocols.packet import Packet, MessageType
from src.protocols.crypto import CryptoManager


class Node:
    def __init__(self, node_id: str, network_manager: 'NetworkManager'):
        self.node_id = node_id
        self.network_manager = network_manager
        self.crypto = CryptoManager()
        self.neighbors: List[str] = []
        self.routing_table: Dict[str, str] = {}
        self.message_queue = asyncio.Queue()
        self.is_running = False

        self.stats = {
            'packets_received': 0,
            'packets_forwarded': 0,
            'packets_dropped': 0,
            'encryption_operations': 0
        }

        self.logger = self._setup_logger()

    def _setup_logger(self):
        logger = logging.getLogger(f"Node_{self.node_id}")
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    async def start(self):
        self.is_running = True
        self.logger.info(f"Node {self.node_id} started with neighbors: {self.neighbors}")

        while self.is_running:
            try:
                packet = await asyncio.wait_for(self.message_queue.get(), timeout=1.0)
                await self._process_packet(packet)
                self.message_queue.task_done()
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.logger.error(f"Error processing packet: {e}")

    async def stop(self):
        self.is_running = False
        self.logger.info(f"Node {self.node_id} stopped. Stats: {self.stats}")

    async def receive_packet(self, packet: Packet):
        await self.message_queue.put(packet)

    async def _process_packet(self, packet: Packet):
        self.stats['packets_received'] += 1

        if packet.path is None:
            packet.path = []
        packet.add_path_node(self.node_id)

        self.logger.info(f"Processing packet {packet.packet_id} from {packet.source_id} to {packet.destination_id}")

        packet.ttl -= 1
        if packet.ttl <= 0:
            self.stats['packets_dropped'] += 1
            self.logger.warning(f"Packet {packet.packet_id} TTL expired")
            return

        if await self._handle_onion_packet(packet):
            return

        source = packet.get_previous_node()
        if source:
            self.routing_table[source] = source

        if packet.message_type == MessageType.DATA:
            await self._handle_data_packet(packet)
        elif packet.message_type == MessageType.CONTROL:
            await self._handle_control_packet(packet)
        elif packet.message_type == MessageType.HEARTBEAT:
            await self._handle_heartbeat(packet)

    async def _handle_onion_packet(self, packet: Packet) -> bool:
        try:
            data = json.loads(packet.payload)
            if 'onion_layers' in data and 'final_dest' in data:
                onion_layers = data['onion_layers']
                final_destination = data['final_dest']

                if not onion_layers:
                    self.logger.warning("No onion layers left to decrypt")
                    return True

                self.stats['encryption_operations'] += 1
                decrypted_layer = self.crypto.peel_onion_layer(onion_layers[0])
                next_hop = decrypted_layer['next_hop']
                remaining_payload = decrypted_layer['payload']

                self.logger.info(f"🧅 Onion layer peeled. Next hop: {next_hop}")

                if next_hop == 'DESTINATION':
                    final_packet = Packet(
                        packet_id=packet.packet_id,
                        source_id=packet.source_id,
                        destination_id=self.node_id,
                        message_type=MessageType.DATA,
                        payload=remaining_payload,
                        timestamp=time.time(),
                        path=packet.path.copy()
                    )
                    print(
                        f"🎯 NODE {self.node_id} DELIVERED ONION MESSAGE: '{remaining_payload}' (Path: {' -> '.join(packet.path)})")
                    return True
                else:
                    remaining_layers = onion_layers[1:]
                    forward_packet = Packet(
                        packet_id=packet.packet_id,
                        source_id=packet.source_id,
                        destination_id=next_hop,
                        message_type=MessageType.DATA,
                        payload=json.dumps({
                            'onion_layers': remaining_layers,
                            'final_dest': final_destination
                        }),
                        timestamp=time.time(),
                        path=packet.path.copy()
                    )
                    print(
                        f"🧅 NODE {self.node_id} FORWARDING ONION to {next_hop} (Layers left: {len(remaining_layers)})")
                    await self.network_manager.send_packet_to_node(forward_packet, next_hop)
                    self.stats['packets_forwarded'] += 1
                    return True
        except (json.JSONDecodeError, KeyError, ValueError):
            pass
        return False

    async def _handle_data_packet(self, packet: Packet):
        if packet.destination_id == self.node_id:
            self.logger.info(f"📨 Received message at {self.node_id}: {packet.payload}")
            print(f"🎯 NODE {self.node_id} DELIVERED: '{packet.payload}' (Path: {' -> '.join(packet.path)})")
        else:
            await self._forward_packet(packet)

    async def _handle_control_packet(self, packet: Packet):
        try:
            control_data = json.loads(packet.payload)
            command = control_data.get('command')

            if command == 'NEIGHBOR_UPDATE':
                self.neighbors = control_data.get('neighbors', [])
                self.logger.info(f"Updated neighbors: {self.neighbors}")
            elif command == 'ROUTING_UPDATE':
                self.routing_table.update(control_data.get('routing_table', {}))
        except json.JSONDecodeError:
            self.logger.warning(f"Invalid control packet payload: {packet.payload}")

    async def _handle_heartbeat(self, packet: Packet):
        self.logger.debug(f"Heartbeat from {packet.source_id}")
        response = Packet(
            packet_id=str(uuid.uuid4()),
            source_id=self.node_id,
            destination_id=packet.source_id,
            message_type=MessageType.HEARTBEAT,
            payload="ACK",
            timestamp=time.time()
        )
        await self.network_manager.send_packet(response)

    async def _forward_packet(self, packet: Packet):
        next_hop = self._determine_next_hop(packet.destination_id)

        if next_hop and next_hop in self.neighbors:
            self.stats['packets_forwarded'] += 1
            self.logger.info(f"➡️ Forwarding packet {packet.packet_id} from {self.node_id} to {next_hop}")
            print(f"🔄 NODE {self.node_id} FORWARDING to {next_hop} (Path: {' -> '.join(packet.path)})")
            await self.network_manager.send_packet_to_node(packet, next_hop)
        else:
            self.stats['packets_dropped'] += 1
            self.logger.warning(f"No route to {packet.destination_id} for packet {packet.packet_id}")
            print(f"❌ NODE {self.node_id} DROPPED packet - No route to {packet.destination_id}")

    def _determine_next_hop(self, destination_id: str) -> Optional[str]:
        return self.routing_table.get(destination_id) or (
            destination_id if destination_id in self.neighbors else None
        )

    async def send_message(self, destination_id: str, message: str, use_onion_routing: bool = False):
        if use_onion_routing:
            await self._send_onion_message(destination_id, message)
        else:
            packet = Packet(
                packet_id=str(uuid.uuid4()),
                source_id=self.node_id,
                destination_id=destination_id,
                message_type=MessageType.DATA,
                payload=message,
                timestamp=time.time()
            )
            print(f"🚀 NODE {self.node_id} SENDING to {destination_id}: '{message}'")
            await self.network_manager.send_packet(packet)

    async def _send_onion_message(self, destination_id: str, message: str):
        available_nodes = [n for n in self.network_manager.nodes.keys()
                           if n != self.node_id and n != destination_id]

        if len(available_nodes) < 2:
            self.logger.warning("Not enough nodes for onion routing")
            await self.send_message(destination_id, message)
            return

        path = [self.node_id] + random.sample(available_nodes, 2) + [destination_id]
        onion_layers = self.crypto.create_onion_packet(message, path)

        first_hop_packet = Packet(
            packet_id=str(uuid.uuid4()),
            source_id=self.node_id,
            destination_id=path[1],
            message_type=MessageType.DATA,
            payload=json.dumps({'onion_layers': onion_layers, 'final_dest': destination_id}),
            timestamp=time.time()
        )

        self.logger.info(f"Sending onion message through path: {path}")
        print(f"🧅 NODE {self.node_id} SENDING ONION MESSAGE through path: {' -> '.join(path)}")
        await self.network_manager.send_packet(first_hop_packet)
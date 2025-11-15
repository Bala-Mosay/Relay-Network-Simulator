import asyncio
import json

# ABSOLUTE IMPORT
from src.network.manager import NetworkManager


class RelayNetworkSimulator:
    def __init__(self):
        self.network = NetworkManager()
        self.running = False

    async def initialize_network(self, num_nodes: int = 5):
        print(f"🎯 Initializing network with {num_nodes} nodes...")

        for i in range(num_nodes):
            node_id = f"node_{i}"
            await self.network.add_node(node_id)

        for node in self.network.nodes.values():
            asyncio.create_task(node.start())

        await asyncio.sleep(1)
        print(f"✅ Network initialized successfully!")

    async def demo_basic_messaging(self):
        print(f"\n🔵 === DEMO 1: Basic Messaging ===")

        if len(self.network.nodes) >= 2:
            nodes = list(self.network.nodes.values())
            await nodes[0].send_message(nodes[1].node_id, "Hello from Node 0!")
            await asyncio.sleep(1)

    async def demo_onion_routing(self):
        print(f"\n🟡 === DEMO 2: Onion Routing ===")

        if len(self.network.nodes) >= 4:
            nodes = list(self.network.nodes.values())
            source = nodes[0]
            destination = nodes[3]

            print(f"Sending secret message from {source.node_id} to {destination.node_id} via onion routing...")
            await source.send_message(destination.node_id, "Top Secret Message!", use_onion_routing=True)
            await asyncio.sleep(2)

    async def demo_network_stress(self):
        print(f"\n🔴 === DEMO 3: Network Stress Test ===")

        nodes = list(self.network.nodes.values())
        if len(nodes) < 3:
            return

        tasks = []
        for i in range(10):
            source = nodes[i % len(nodes)]
            dest = nodes[(i + 1) % len(nodes)]
            tasks.append(
                source.send_message(dest.node_id, f"Stress test message {i}")
            )

        await asyncio.gather(*tasks, return_exceptions=True)
        await asyncio.sleep(2)

    async def run_interactive_mode(self):
        self.running = True
        print(f"🎮 Relay Network Simulator - Interactive Mode")
        print("Commands: send, stats, visualize, add_node, remove_node, quit")

        while self.running:
            try:
                command = input(f"\nsimulator> ").strip().split()

                if not command:
                    continue

                if command[0] == 'quit':
                    self.running = False
                elif command[0] == 'stats':
                    stats = self.network.get_network_stats()
                    print(f"Network Statistics:")
                    print(json.dumps(stats, indent=2))
                elif command[0] == 'visualize':
                    self.network.visualize_network()
                elif command[0] == 'send' and len(command) >= 3:
                    source_id = command[1]
                    dest_id = command[2]
                    message = ' '.join(command[3:])

                    if source_id in self.network.nodes:
                        await self.network.nodes[source_id].send_message(dest_id, message)
                        print(f"Message sent from {source_id} to {dest_id}")
                    else:
                        print(f"Error: Node {source_id} not found")
                elif command[0] == 'add_node':
                    new_id = f"node_{len(self.network.nodes)}"
                    await self.network.add_node(new_id)
                    await self.network.nodes[new_id].start()
                    print(f"Added new node: {new_id}")
                elif command[0] == 'remove_node' and len(command) >= 2:
                    node_id = command[1]
                    await self.network.remove_node(node_id)
                    print(f"Removed node: {node_id}")
                else:
                    print("Unknown command. Available: send, stats, visualize, add_node, remove_node, quit")

            except KeyboardInterrupt:
                self.running = False
            except Exception as e:
                print(f"Error: {e}")

    async def run_automated_demo(self):
        print(f"🚀 Starting Automated Demo...")
        print(f"==========================================")

        await self.initialize_network(6)
        await asyncio.sleep(1)

        await self.demo_basic_messaging()
        await asyncio.sleep(1)

        await self.demo_onion_routing()
        await asyncio.sleep(1)

        await self.demo_network_stress()
        await asyncio.sleep(1)

        stats = self.network.get_network_stats()
        print(f"\n✅ === FINAL NETWORK STATISTICS ===")
        print(json.dumps(stats, indent=2))

        self.network.visualize_network()

        for node in self.network.nodes.values():
            await node.stop()
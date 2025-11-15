import asyncio
import argparse
import logging
from simulation.simulator import RelayNetworkSimulator


def setup_logging():
    """Configure logging for the entire application"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler()]
    )


async def main():
    parser = argparse.ArgumentParser(description='Relay Network Simulator')
    parser.add_argument('--mode', choices=['interactive', 'demo'], default='demo',
                        help='Run mode: interactive or demo')
    parser.add_argument('--nodes', type=int, default=6,
                        help='Number of nodes in the network')

    args = parser.parse_args()

    simulator = RelayNetworkSimulator()

    try:
        if args.mode == 'demo':
            await simulator.run_automated_demo()
        else:
            await simulator.initialize_network(args.nodes)
            await simulator.run_interactive_mode()
    except KeyboardInterrupt:
        print("\nShutting down simulator...")
    finally:
        print("Simulation completed!")


if __name__ == "__main__":
    setup_logging()
    asyncio.run(main())
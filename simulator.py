"""Root CLI entry point for running Ataxx simulations.

Usage:
    python simulator.py --player_1 random_agent --player_2 random_agent
"""

from src.simulation.simulator import Simulator, get_args, main

__all__ = ["Simulator", "get_args", "main"]

if __name__ == "__main__":
    main()

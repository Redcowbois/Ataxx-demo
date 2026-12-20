"""Built-in and student Ataxx agents.

Importing this package registers all available agents with ``AGENT_REGISTRY``.
"""

from .base import Agent
from .greedy_corners_agent import StudentAgent as GreedyCornersAgent
from .human_agent import HumanAgent
from .mcts_agent import StudentAgent as MCTSAgent
from .random_agent import RandomAgent
from .student_agent import StudentAgent

__all__ = [
    "Agent",
    "GreedyCornersAgent",
    "HumanAgent",
    "MCTSAgent",
    "RandomAgent",
    "StudentAgent",
]

"""
LoadMate LangGraph Agent Module.

Provides:
- AgentState: Typed state container for dispatch decision loop.
- NextAction: Enum of agent decisions ('clarification', 'ready', 'error').
- create_initial_state: Helper to initialize clean AgentState.
- create_cargo_agent: Builds and compiles the LangGraph cargo dispatch workflow.
- run_cargo_agent: Convenience function to execute the full agent decision loop.
- Individual nodes: extract_cargo_node, validate_cargo_node, decision_node, clarification_node, ready_node.
"""

from app.agent.graph import (
    create_cargo_agent,
    route_decision,
    run_cargo_agent,
)
from app.agent.nodes import (
    clarification_node,
    decision_node,
    extract_cargo_node,
    get_default_extractor,
    make_extract_cargo_node,
    ready_node,
    validate_cargo_node,
)
from app.agent.state import (
    AgentState,
    NextAction,
    create_initial_state,
)

__all__ = [
    "AgentState",
    "NextAction",
    "clarification_node",
    "create_cargo_agent",
    "create_initial_state",
    "decision_node",
    "extract_cargo_node",
    "get_default_extractor",
    "make_extract_cargo_node",
    "ready_node",
    "route_decision",
    "run_cargo_agent",
    "validate_cargo_node",
]

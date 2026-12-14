"""
LangGraph Agent Workflow and Conditional Routing for LoadMate Cargo Dispatch.

Graph topology:
    [START]
       │
       ▼
  extract_cargo_node
       │
       ▼
  validate_cargo_node
       │
       ▼
   decision_node ────(incomplete / error)───► clarification_node ──► [END]
       │
   (complete)
       │
       ▼
   ready_node ──────────────────────────────► [END]
"""

from typing import Optional

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agent.nodes import (
    clarification_node,
    decision_node,
    make_extract_cargo_node,
    ready_node,
    validate_cargo_node,
)
from app.agent.state import AgentState, NextAction, create_initial_state
from app.schemas.cargo import CargoRequest, SupportedLanguage
from app.services.gemini_extractor import GeminiCargoExtractor


def route_decision(state: AgentState) -> str:
    """
    Conditional routing function evaluated after decision_node.

    Returns:
        'ready_node' if the cargo request is fully validated and complete.
        'clarification_node' if mandatory fields are missing or an error occurred.
    """
    next_action = state.get("next_action")
    is_complete = state.get("is_complete", False)
    missing_fields = state.get("missing_fields") or []

    if next_action == NextAction.READY.value and is_complete and len(missing_fields) == 0:
        return "ready_node"
    return "clarification_node"


def create_cargo_agent(
    extractor: Optional[GeminiCargoExtractor] = None,
) -> CompiledStateGraph:
    """
    Build and compile the LangGraph Cargo Dispatch Agent workflow.

    Args:
        extractor: Optional GeminiCargoExtractor instance (e.g. for testing with mocks).

    Returns:
        CompiledStateGraph: Executable LangGraph instance.
    """
    workflow = StateGraph(AgentState)

    # Add nodes
    extract_node_fn = make_extract_cargo_node(extractor)
    workflow.add_node("extract_cargo_node", extract_node_fn)
    workflow.add_node("validate_cargo_node", validate_cargo_node)
    workflow.add_node("decision_node", decision_node)
    workflow.add_node("clarification_node", clarification_node)
    workflow.add_node("ready_node", ready_node)

    # Connect workflow edges
    workflow.add_edge(START, "extract_cargo_node")
    workflow.add_edge("extract_cargo_node", "validate_cargo_node")
    workflow.add_edge("validate_cargo_node", "decision_node")

    # Add conditional branching from decision_node
    workflow.add_conditional_edges(
        "decision_node",
        route_decision,
        {
            "ready_node": "ready_node",
            "clarification_node": "clarification_node",
        },
    )

    # Terminal edges
    workflow.add_edge("ready_node", END)
    workflow.add_edge("clarification_node", END)

    return workflow.compile()


def run_cargo_agent(
    user_message: str,
    existing_request: Optional[CargoRequest] = None,
    extractor: Optional[GeminiCargoExtractor] = None,
    language_hint: Optional[SupportedLanguage] = None,
) -> AgentState:
    """
    Convenience function to run the LoadMate Cargo Agent decision loop.

    Args:
        user_message: Raw user text in Sinhala, Tamil, English, Singlish, or Tanglish.
        existing_request: Optional existing CargoRequest from prior turns.
        extractor: Optional custom or mocked GeminiCargoExtractor.

    Returns:
        AgentState: Final state dict containing cargo_request, next_action,
                    is_complete, missing_fields, clarification_message, etc.
    """
    initial_state = create_initial_state(
        user_message=user_message,
        existing_request=existing_request,
        language_hint=language_hint,
    )
    agent = create_cargo_agent(extractor=extractor)
    final_state = agent.invoke(initial_state)
    return final_state

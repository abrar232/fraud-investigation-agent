"""
LangGraph StateGraph definition — the main orchestrator.
Defines the planner–executor pattern: planner decomposes the case,
specialist agents execute in sequence, guardrails validate the output.
"""

from langgraph.graph import StateGraph, END
from state import FraudInvestigationState


def build_graph():
    graph = StateGraph(FraudInvestigationState)

    # ── Node registration (implementations imported as we build each agent) ──
    from agents.planner import planner_node
    from agents.transaction_analyst import transaction_analyst_node
    from agents.policy_retriever import policy_retriever_node
    from agents.decision_orchestrator import decision_orchestrator_node
    from guardrails.guardrail_runner import guardrail_node

    graph.add_node("planner", planner_node)
    graph.add_node("transaction_analyst", transaction_analyst_node)
    graph.add_node("policy_retriever", policy_retriever_node)
    graph.add_node("decision_orchestrator", decision_orchestrator_node)
    graph.add_node("guardrails", guardrail_node)

    # ── Edge definitions ────────────────────────────────────────────────────
    graph.set_entry_point("planner")
    graph.add_edge("planner", "transaction_analyst")
    graph.add_edge("transaction_analyst", "policy_retriever")
    graph.add_edge("policy_retriever", "decision_orchestrator")
    graph.add_edge("decision_orchestrator", "guardrails")

    # ── Conditional exit: guardrail pass → END, fail → escalate ────────────
    graph.add_conditional_edges(
        "guardrails",
        lambda state: "end" if state.get("guardrail_passed") else "escalate",
        {
            "end": END,
            "escalate": END,   # Both terminate for now; escalation path added in Phase 5
        }
    )

    return graph.compile()


# Compiled graph — imported by FastAPI and Streamlit
fraud_graph = build_graph()
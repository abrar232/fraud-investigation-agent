"""
Shared state schema for the fraud investigation multi-agent system.
All agents read from and write to this TypedDict — it is the single
source of truth passed through the LangGraph StateGraph.
"""

from typing import TypedDict, Annotated, Optional
from langgraph.graph.message import add_messages


class FraudInvestigationState(TypedDict):
    # ── Input ──────────────────────────────────────────────────────────────
    case_id: str
    case_type: str                        # "card_dispute" | "merchant_query" | "transaction_anomaly"
    raw_input: str                        # Raw case description submitted by the operator
    customer_id: Optional[str]
    merchant_id: Optional[str]
    transaction_ids: list[str]

    # ── Planner outputs ────────────────────────────────────────────────────
    investigation_plan: Optional[list[str]]
    required_agents: Optional[list[str]]

    # ── Transaction analyst outputs ────────────────────────────────────────
    transaction_data: Optional[dict]
    fraud_signals: Optional[dict]
    anomaly_findings: Optional[str]

    # ── Policy retriever (RAG) outputs ────────────────────────────────────
    retrieved_policy_chunks: Optional[list[dict]]
    policy_context: Optional[str]

    # ── Decision orchestrator outputs ──────────────────────────────────────
    draft_decision: Optional[str]
    final_decision: Optional[str]
    decision_code: Optional[str]          # "APPROVE" | "DECLINE" | "ESCALATE" | "REQUEST_INFO"
    confidence_score: Optional[float]
    reasoning: Optional[str]

    # ── Guardrail outputs ─────────────────────────────────────────────────
    guardrail_passed: Optional[bool]
    guardrail_violations: Optional[list[str]]
    llm_critique: Optional[str]

    # ── Observability ─────────────────────────────────────────────────────
    agent_trace: Annotated[list, add_messages]
    error: Optional[str]
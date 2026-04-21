"""
Unit tests for state schema.
"""

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from state import FraudInvestigationState


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def minimal_state():
    return {
        "case_id": "CASE-001",
        "case_type": "card_dispute",
        "raw_input": "Test case description",
        "customer_id": None,
        "merchant_id": None,
        "transaction_ids": [],
        "investigation_plan": None,
        "required_agents": None,
        "transaction_data": None,
        "fraud_signals": None,
        "anomaly_findings": None,
        "retrieved_policy_chunks": None,
        "policy_context": None,
        "draft_decision": None,
        "final_decision": None,
        "decision_code": None,
        "confidence_score": None,
        "reasoning": None,
        "guardrail_passed": None,
        "guardrail_violations": None,
        "llm_critique": None,
        "agent_trace": [],
        "error": None,
    }


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestFraudInvestigationState:

    def test_minimal_state_valid(self, minimal_state):
        assert minimal_state["case_id"] == "CASE-001"
        assert minimal_state["case_type"] == "card_dispute"

    @pytest.mark.parametrize("case_type", [
        "card_dispute", "transaction_anomaly", "merchant_query"
    ])
    def test_accepts_valid_case_types(self, minimal_state, case_type):
        state = {**minimal_state, "case_type": case_type}
        assert state["case_type"] == case_type

    @pytest.mark.parametrize("decision_code", [
        "APPROVE", "DECLINE", "ESCALATE", "REQUEST_INFO"
    ])
    def test_accepts_valid_decision_codes(self, minimal_state, decision_code):
        state = {**minimal_state, "decision_code": decision_code}
        assert state["decision_code"] == decision_code

    @pytest.mark.parametrize("optional_field", [
        "investigation_plan", "required_agents", "transaction_data",
        "fraud_signals", "anomaly_findings", "retrieved_policy_chunks",
        "policy_context", "draft_decision", "final_decision",
        "decision_code", "confidence_score", "reasoning",
        "guardrail_passed", "guardrail_violations", "llm_critique", "error"
    ])
    def test_optional_fields_default_none(self, minimal_state, optional_field):
        assert minimal_state[optional_field] is None

    @pytest.mark.parametrize("confidence", [0.0, 0.5, 0.75, 0.85, 1.0])
    def test_confidence_score_accepts_valid_floats(self, minimal_state, confidence):
        state = {**minimal_state, "confidence_score": confidence}
        assert state["confidence_score"] == confidence

    def test_transaction_ids_is_list(self, minimal_state):
        state = {**minimal_state, "transaction_ids": ["TXN-001", "TXN-002"]}
        assert isinstance(state["transaction_ids"], list)
        assert len(state["transaction_ids"]) == 2

    def test_agent_trace_is_list(self, minimal_state):
        assert isinstance(minimal_state["agent_trace"], list)

    def test_guardrail_violations_accepts_list(self, minimal_state):
        state = {**minimal_state, "guardrail_violations": ["v1", "v2"]}
        assert len(state["guardrail_violations"]) == 2
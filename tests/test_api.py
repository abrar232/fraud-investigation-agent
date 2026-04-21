"""
Integration tests for FastAPI endpoints.
"""

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from api.main import app


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def mock_graph_result():
    return {
        "decision_code": "ESCALATE",
        "confidence_score": 0.85,
        "final_decision": "Case escalated for senior review.",
        "reasoning": "High risk indicators detected across multiple signals.",
        "guardrail_passed": True,
        "guardrail_violations": [],
        "llm_critique": "Decision is well-reasoned and compliant.",
        "investigation_plan": ["Step 1: Analyse transactions", "Step 2: Retrieve policies"],
        "anomaly_findings": "High ML fraud score detected.",
        "agent_trace": [
            MagicMock(content="[PLANNER] Plan created: 3 steps."),
            MagicMock(content="[TRANSACTION_ANALYST] Analysed 2 transaction(s)."),
            MagicMock(content="[POLICY_RETRIEVER] Retrieved 5 chunks."),
            MagicMock(content="[DECISION_ORCHESTRATOR] Decision: ESCALATE (confidence: 0.85)"),
            MagicMock(content="[GUARDRAILS] Passed: True. Violations: 0."),
        ],
    }

@pytest.fixture
def valid_payload():
    return {
        "case_type": "card_dispute",
        "raw_input": "Customer disputes a GBP 1200 transaction.",
        "customer_id": "CUST-001",
        "merchant_id": "MERCH-001",
        "transaction_ids": ["TXN-001", "TXN-002"],
    }


# ── Health tests ─────────────────────────────────────────────────────────────

class TestHealthEndpoint:

    def test_returns_200(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_returns_ok_status(self, client):
        assert client.get("/health").json()["status"] == "ok"

    def test_returns_service_name(self, client):
        assert "service" in client.get("/health").json()


# ── Investigate endpoint tests ────────────────────────────────────────────────

class TestInvestigateEndpoint:

    def test_valid_request_returns_200(self, client, valid_payload, mock_graph_result):
        with patch("api.main.fraud_graph") as mock_graph:
            mock_graph.invoke.return_value = mock_graph_result
            response = client.post("/investigate", json=valid_payload)
        assert response.status_code == 200

    @pytest.mark.parametrize("field", [
        "case_id", "decision_code", "confidence_score",
        "final_decision", "reasoning", "guardrail_passed",
        "guardrail_violations", "investigation_plan", "agent_trace"
    ])
    def test_response_has_required_field(self, client, valid_payload, mock_graph_result, field):
        with patch("api.main.fraud_graph") as mock_graph:
            mock_graph.invoke.return_value = mock_graph_result
            response = client.post("/investigate", json=valid_payload)
        assert field in response.json()

    def test_case_id_has_correct_prefix(self, client, valid_payload, mock_graph_result):
        with patch("api.main.fraud_graph") as mock_graph:
            mock_graph.invoke.return_value = mock_graph_result
            response = client.post("/investigate", json=valid_payload)
        assert response.json()["case_id"].startswith("CASE-")

    def test_each_call_generates_unique_case_id(self, client, valid_payload, mock_graph_result):
        ids = set()
        for _ in range(3):
            with patch("api.main.fraud_graph") as mock_graph:
                mock_graph.invoke.return_value = mock_graph_result
                response = client.post("/investigate", json=valid_payload)
            ids.add(response.json()["case_id"])
        assert len(ids) == 3

    @pytest.mark.parametrize("missing_field", ["case_type", "raw_input"])
    def test_missing_required_field_returns_422(self, client, valid_payload, missing_field):
        payload = {k: v for k, v in valid_payload.items() if k != missing_field}
        response = client.post("/investigate", json=payload)
        assert response.status_code == 422

    @pytest.mark.parametrize("case_type", ["card_dispute", "transaction_anomaly", "merchant_query"])
    def test_all_case_types_accepted(self, client, valid_payload, mock_graph_result, case_type):
        with patch("api.main.fraud_graph") as mock_graph:
            mock_graph.invoke.return_value = mock_graph_result
            payload = {**valid_payload, "case_type": case_type}
            response = client.post("/investigate", json=payload)
        assert response.status_code == 200

    def test_optional_fields_can_be_omitted(self, client, mock_graph_result):
        with patch("api.main.fraud_graph") as mock_graph:
            mock_graph.invoke.return_value = mock_graph_result
            response = client.post("/investigate", json={
                "case_type": "card_dispute",
                "raw_input": "Minimal case.",
            })
        assert response.status_code == 200

    def test_graph_error_returns_500(self, client, valid_payload):
        with patch("api.main.fraud_graph") as mock_graph:
            mock_graph.invoke.side_effect = Exception("Graph execution failed")
            response = client.post("/investigate", json=valid_payload)
        assert response.status_code == 500

    def test_graph_invoked_with_correct_case_type(self, client, valid_payload, mock_graph_result):
        with patch("api.main.fraud_graph") as mock_graph:
            mock_graph.invoke.return_value = mock_graph_result
            client.post("/investigate", json=valid_payload)
        call_args = mock_graph.invoke.call_args[0][0]
        assert call_args["case_type"] == "card_dispute"
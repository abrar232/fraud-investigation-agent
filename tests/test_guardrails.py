"""
Unit tests for guardrail rule-based checks.
"""

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from guardrails.guardrail_runner import run_rule_based_checks


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def valid_state():
    return {
        "confidence_score": 0.85,
        "decision_code": "APPROVE",
        "reasoning": "Detailed reasoning trail with sufficient length to pass validation checks",
        "draft_decision": "Decision text",
        "policy_context": "Policy context",
        "case_type": "card_dispute",
    }

@pytest.fixture
def low_confidence_state(valid_state):
    return {**valid_state, "confidence_score": 0.50}

@pytest.fixture
def missing_decision_state(valid_state):
    return {**valid_state, "decision_code": None}

@pytest.fixture
def missing_reasoning_state(valid_state):
    return {**valid_state, "reasoning": ""}

@pytest.fixture
def short_reasoning_state(valid_state):
    return {**valid_state, "reasoning": "Too short"}


# ── Tests ─────────────────────────────────────────────────────────────────────

class TestRuleBasedGuardrails:

    def test_valid_state_has_no_violations(self, valid_state):
        violations = run_rule_based_checks(valid_state)
        assert violations == []

    def test_low_confidence_triggers_violation(self, low_confidence_state):
        violations = run_rule_based_checks(low_confidence_state)
        assert len(violations) >= 1
        assert any("confidence" in v.lower() for v in violations)

    def test_missing_decision_code_triggers_violation(self, missing_decision_state):
        violations = run_rule_based_checks(missing_decision_state)
        assert any("decision" in v.lower() for v in violations)

    def test_missing_reasoning_triggers_violation(self, missing_reasoning_state):
        violations = run_rule_based_checks(missing_reasoning_state)
        assert any("reasoning" in v.lower() for v in violations)

    def test_short_reasoning_triggers_violation(self, short_reasoning_state):
        violations = run_rule_based_checks(short_reasoning_state)
        assert any("reasoning" in v.lower() for v in violations)

    @pytest.mark.parametrize("confidence,should_fail", [
        (0.80, False),
        (0.65, False),
        (0.60, False),
        (0.59, True),
        (0.50, True),
        (0.00, True),
    ])
    def test_confidence_threshold_boundary(self, valid_state, confidence, should_fail):
        state = {**valid_state, "confidence_score": confidence}
        violations = run_rule_based_checks(state)
        confidence_violations = [v for v in violations if "confidence" in v.lower()]
        if should_fail:
            assert len(confidence_violations) >= 1
        else:
            assert len(confidence_violations) == 0

    @pytest.mark.parametrize("decision_code", ["APPROVE", "DECLINE", "ESCALATE", "REQUEST_INFO"])
    def test_all_valid_decision_codes_pass(self, valid_state, decision_code):
        state = {**valid_state, "decision_code": decision_code}
        violations = run_rule_based_checks(state)
        decision_violations = [v for v in violations if "decision" in v.lower()]
        assert len(decision_violations) == 0

    def test_multiple_violations_detected_simultaneously(self, valid_state):
        bad_state = {**valid_state, "confidence_score": 0.30, "reasoning": "Short", "decision_code": None}
        violations = run_rule_based_checks(bad_state)
        assert len(violations) >= 2

    def test_violations_are_strings(self, low_confidence_state):
        violations = run_rule_based_checks(low_confidence_state)
        assert all(isinstance(v, str) for v in violations)

    def test_no_violations_returns_empty_list(self, valid_state):
        violations = run_rule_based_checks(valid_state)
        assert isinstance(violations, list)
        assert len(violations) == 0
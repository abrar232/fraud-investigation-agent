"""
Guardrail runner — combines rule-based validation and LLM self-critique.
Validates the decision orchestrator output before it leaves the system.
"""

import json
from langchain_core.messages import HumanMessage
from langchain_anthropic import ChatAnthropic
from config import settings
from state import FraudInvestigationState

llm = ChatAnthropic(
    model=settings.primary_model,
    api_key=settings.anthropic_api_key,
    max_tokens=1024,
)

CRITIQUE_PROMPT = """You are a compliance guardrail system at American Express.
Review this fraud/dispute decision for hallucinations, compliance violations, and reasoning gaps.

CASE TYPE: {case_type}
DECISION CODE: {decision_code}
CONFIDENCE SCORE: {confidence_score}
REASONING: {reasoning}
DRAFT DECISION: {draft_decision}
POLICY CONTEXT USED: {policy_context}

Check for:
1. Hallucinated policy references (policies cited that don't exist in the context)
2. Reasoning that contradicts the evidence
3. Missing mandatory escalation triggers (confidence < 0.75, vulnerable customer, high value)
4. Non-compliant language or decisions

Respond in JSON:
{{
    "critique_passed": true | false,
    "issues_found": ["issue 1", "issue 2"] or [],
    "critique_summary": "One sentence assessment"
}}

Respond with valid JSON only."""


MANDATORY_ESCALATION_RULES = [
    {
        "rule": "Low confidence auto-escalation",
        "check": lambda state: (state.get("confidence_score") or 0) < settings.guardrail_confidence_threshold,
        "violation": f"Confidence score below threshold — mandatory escalation required",
    },
    {
        "rule": "Missing decision code",
        "check": lambda state: not state.get("decision_code"),
        "violation": "No decision code present in orchestrator output",
    },
    {
        "rule": "Missing reasoning trail",
        "check": lambda state: not state.get("reasoning") or len(state.get("reasoning", "")) < 20,
        "violation": "Reasoning trail absent or insufficient — not auditable",
    },
]


def run_rule_based_checks(state: FraudInvestigationState) -> list[str]:
    violations = []
    for rule in MANDATORY_ESCALATION_RULES:
        if rule["check"](state):
            violations.append(rule["violation"])
    return violations


def guardrail_node(state: FraudInvestigationState) -> dict:
    # ── Step 1: Rule-based checks ───────────────────────────────────────────
    violations = run_rule_based_checks(state)

    # ── Step 2: LLM self-critique ───────────────────────────────────────────
    critique_prompt = CRITIQUE_PROMPT.format(
        case_type=state["case_type"],
        decision_code=state.get("decision_code", "UNKNOWN"),
        confidence_score=state.get("confidence_score", 0.0),
        reasoning=state.get("reasoning", "")[:1000],
        draft_decision=state.get("draft_decision", "")[:500],
        policy_context=state.get("policy_context", "")[:800],
    )

    critique_response = llm.invoke([HumanMessage(content=critique_prompt)])

    try:
        text = critique_response.content.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        critique_result = json.loads(text.strip())
    except Exception:
        critique_result = {
            "critique_passed": False,
            "issues_found": ["LLM critique parsing failed"],
            "critique_summary": "Critique system error — treating as failed.",
        }

    if not critique_result.get("critique_passed"):
        violations.extend(critique_result.get("issues_found", []))

    guardrail_passed = len(violations) == 0

    # ── Step 3: Override decision to ESCALATE if guardrail failed ───────────
    final_decision = state.get("draft_decision", "")
    decision_code = state.get("decision_code", "ESCALATE")
    if not guardrail_passed:
        decision_code = "ESCALATE"
        final_decision = (
            f"[GUARDRAIL OVERRIDE] Original decision overridden due to compliance violations. "
            f"Case escalated for human review. Violations: {'; '.join(violations)}"
        )

    trace_entry = HumanMessage(
        content=f"[GUARDRAILS] Passed: {guardrail_passed}. "
                f"Violations: {len(violations)}. "
                f"LLM critique: {critique_result.get('critique_summary', 'N/A')}",
        name="guardrails"
    )

    return {
        "guardrail_passed": guardrail_passed,
        "guardrail_violations": violations,
        "llm_critique": critique_result.get("critique_summary", ""),
        "final_decision": final_decision,
        "decision_code": decision_code,
        "agent_trace": [trace_entry],
    }
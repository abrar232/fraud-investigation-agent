"""
Decision orchestrator agent.
Synthesises transaction analyst findings and retrieved policy context
into a final structured decision with reasoning trail.
"""

import json
from langchain_core.messages import HumanMessage
from langchain_anthropic import ChatAnthropic
from config import settings
from state import FraudInvestigationState

llm = ChatAnthropic(
    model=settings.primary_model,
    api_key=settings.anthropic_api_key,
    max_tokens=2048,
)

DECISION_PROMPT = """You are a senior fraud investigation decision officer at American Express.
Make a final case decision based on all available evidence and applicable policies.

CASE DETAILS:
- Case ID: {case_id}
- Case Type: {case_type}
- Original Description: {raw_input}

INVESTIGATION PLAN:
{investigation_plan}

TRANSACTION ANALYST FINDINGS:
{anomaly_findings}

APPLICABLE POLICY CONTEXT:
{policy_context}

Based on the evidence and policies above, produce a decision in this exact JSON format:
{{
    "decision_code": "APPROVE" | "DECLINE" | "ESCALATE" | "REQUEST_INFO",
    "confidence_score": 0.0-1.0,
    "reasoning": "Step-by-step reasoning trail referencing specific evidence and policy",
    "draft_decision": "Full formal decision text as would be communicated internally",
    "key_factors": ["factor 1", "factor 2", "factor 3"],
    "policy_references": ["Policy name 1", "Policy name 2"]
}}

Decision codes:
- APPROVE: Evidence supports the cardmember claim, proceed with chargeback/refund
- DECLINE: Evidence supports the merchant/no fraud, cardmember liability confirmed
- ESCALATE: Case requires human senior review (high value, organised crime, ATO, confidence below 0.6)
- REQUEST_INFO: Additional documentation needed before decision can be made

Confidence guidance:
- Score 0.85-1.0: Clear-cut case, strong evidence one way
- Score 0.65-0.85: Moderate confidence, some ambiguity
- Score below 0.60: Escalate — too much uncertainty for automated decision

For low-risk cases with clear evidence (single small transaction, no fraud signals, normal spending pattern),
assign DECLINE or APPROVE with confidence 0.75-0.90. Not every case needs escalation.

Respond with valid JSON only."""


def decision_orchestrator_node(state: FraudInvestigationState) -> dict:
    prompt = DECISION_PROMPT.format(
        case_id=state["case_id"],
        case_type=state["case_type"],
        raw_input=state["raw_input"],
        investigation_plan="\n".join(state.get("investigation_plan", [])),
        anomaly_findings=state.get("anomaly_findings", "No findings available."),
        policy_context=state.get("policy_context", "No policy context available."),
    )

    response = llm.invoke([HumanMessage(content=prompt)])

    try:
        text = response.content.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        result = json.loads(text.strip())
    except Exception:
        result = {
            "decision_code": "ESCALATE",
            "confidence_score": 0.0,
            "reasoning": "Decision parsing failed — escalating for human review.",
            "draft_decision": "System error during decision synthesis. Manual review required.",
            "key_factors": ["System error"],
            "policy_references": [],
        }

    trace_entry = HumanMessage(
        content=f"[DECISION_ORCHESTRATOR] Decision: {result['decision_code']} "
                f"(confidence: {result['confidence_score']})",
        name="decision_orchestrator"
    )

    return {
        "draft_decision": result["draft_decision"],
        "decision_code": result["decision_code"],
        "confidence_score": result["confidence_score"],
        "reasoning": result["reasoning"],
        "agent_trace": [trace_entry],
    }
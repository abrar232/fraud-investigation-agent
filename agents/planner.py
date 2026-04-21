"""
Planner agent — entry point of the graph.
Decomposes the incoming case into an ordered investigation plan
and decides which specialist agents are needed.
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

PLANNER_PROMPT = """You are a senior fraud investigation planner at American Express.
Your job is to analyse an incoming case and produce a structured investigation plan.

Case Details:
- Case ID: {case_id}
- Case Type: {case_type}
- Description: {raw_input}
- Customer ID: {customer_id}
- Merchant ID: {merchant_id}
- Transaction IDs: {transaction_ids}

Produce a JSON response with exactly this structure:
{{
    "investigation_plan": [
        "Step 1: ...",
        "Step 2: ...",
        "Step 3: ..."
    ],
    "required_agents": ["transaction_analyst", "policy_retriever", "decision_orchestrator"],
    "case_summary": "One sentence summary of what needs investigating"
}}

Be specific to the case type. For card disputes focus on authorisation and chargeback eligibility.
For fraud focus on risk signals and velocity. For merchant queries focus on merchant risk profile.
Respond with valid JSON only."""


def planner_node(state: FraudInvestigationState) -> dict:
    prompt = PLANNER_PROMPT.format(
        case_id=state["case_id"],
        case_type=state["case_type"],
        raw_input=state["raw_input"],
        customer_id=state.get("customer_id", "N/A"),
        merchant_id=state.get("merchant_id", "N/A"),
        transaction_ids=", ".join(state.get("transaction_ids", [])),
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
            "investigation_plan": ["Analyse transactions", "Retrieve policies", "Make decision"],
            "required_agents": ["transaction_analyst", "policy_retriever", "decision_orchestrator"],
            "case_summary": state["raw_input"][:100],
        }

    trace_entry = HumanMessage(
        content=f"[PLANNER] Plan created: {len(result['investigation_plan'])} steps. "
                f"Agents required: {result['required_agents']}",
        name="planner"
    )

    return {
        "investigation_plan": result["investigation_plan"],
        "required_agents": result["required_agents"],
        "agent_trace": [trace_entry],
    }
"""
Transaction analyst agent.
Fetches transaction records and fraud signals via internal tools,
then produces a structured anomaly findings report.
"""

from langchain_core.messages import HumanMessage
from langchain_anthropic import ChatAnthropic
from config import settings
from state import FraudInvestigationState
from tools.transaction_ledger import get_transactions, get_customer_account, get_merchant_profile
from tools.fraud_signals import get_fraud_signals, get_network_signals
import json

llm = ChatAnthropic(
    model=settings.primary_model,
    api_key=settings.anthropic_api_key,
    max_tokens=1024,
)

ANALYST_PROMPT = """You are a fraud analyst at American Express. Analyse the following data
and produce a concise anomaly findings report.

Case Type: {case_type}
Transaction Data: {transaction_data}
Fraud Signals: {fraud_signals}
Network Signals: {network_signals}
Customer Account: {customer_account}
Merchant Profile: {merchant_profile}

Produce a structured findings report covering:
1. Key risk indicators identified
2. Anomalies detected (velocity, geo, device, amount)
3. Customer risk context
4. Overall risk assessment (LOW / MEDIUM / HIGH / CRITICAL)
5. Recommended next steps

Be specific and reference actual values from the data provided."""


def transaction_analyst_node(state: FraudInvestigationState) -> dict:
    transaction_ids = state.get("transaction_ids", [])
    customer_id = state.get("customer_id")
    merchant_id = state.get("merchant_id")

    # ── Tool calls ──────────────────────────────────────────────────────────
    transaction_data = get_transactions(transaction_ids, customer_id)
    fraud_signal_data = get_fraud_signals(transaction_ids, customer_id)
    network_signal_data = get_network_signals(transaction_ids)
    customer_account = get_customer_account(customer_id) if customer_id else {}
    merchant_profile = get_merchant_profile(merchant_id) if merchant_id else {}

    # ── LLM analysis ───────────────────────────────────────────────────────
    prompt = ANALYST_PROMPT.format(
        case_type=state["case_type"],
        transaction_data=json.dumps(transaction_data, indent=2),
        fraud_signals=json.dumps(fraud_signal_data, indent=2),
        network_signals=json.dumps(network_signal_data, indent=2),
        customer_account=json.dumps(customer_account, indent=2),
        merchant_profile=json.dumps(merchant_profile, indent=2),
    )

    response = llm.invoke([HumanMessage(content=prompt)])
    findings = response.content.strip()

    trace_entry = HumanMessage(
        content=f"[TRANSACTION_ANALYST] Analysed {len(transaction_ids)} transaction(s). "
                f"Fraud signals retrieved. Findings report generated.",
        name="transaction_analyst"
    )

    return {
        "transaction_data": transaction_data,
        "fraud_signals": fraud_signal_data,
        "anomaly_findings": findings,
        "agent_trace": [trace_entry],
    }
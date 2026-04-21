"""
Streamlit frontend for the AmEx Fraud Investigation Agent.
"""

import streamlit as st
import httpx
import json

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="AmEx Fraud Investigation Agent",
    page_icon="🔍",
    layout="wide",
)

st.title("🔍 AmEx Fraud Investigation Agent")
st.caption("Multi-agent LLM system for card dispute and fraud case resolution")

# ── Sidebar — case input ────────────────────────────────────────────────────
with st.sidebar:
    st.header("Submit Investigation Case")

    case_type = st.selectbox(
        "Case Type",
        ["card_dispute", "transaction_anomaly", "merchant_query"],
    )

    raw_input = st.text_area(
        "Case Description",
        placeholder="Describe the case in detail...",
        height=150,
    )

    customer_id = st.text_input("Customer ID", placeholder="CUST-001")
    merchant_id = st.text_input("Merchant ID (optional)", placeholder="MERCH-001")

    txn_input = st.text_input(
        "Transaction IDs (comma separated)",
        placeholder="TXN-001, TXN-002",
    )

    submitted = st.button("🚀 Run Investigation", type="primary", use_container_width=True)

# ── Preset test cases ───────────────────────────────────────────────────────
st.subheader("Quick Test Cases")
col1, col2, col3 = st.columns(3)

presets = {
    "Card Dispute — Dubai": {
        "case_type": "card_dispute",
        "raw_input": "Customer disputes a GBP 1200 transaction at a luxury retailer in Dubai. Customer states they were in London at the time.",
        "customer_id": "CUST-001",
        "merchant_id": "MERCH-001",
        "transaction_ids": ["TXN-001", "TXN-002"],
    },
    "Transaction Anomaly — Velocity": {
        "case_type": "transaction_anomaly",
        "raw_input": "Multiple high-value transactions detected in rapid succession across 3 countries within 2 hours. Possible card cloning suspected.",
        "customer_id": "CUST-042",
        "merchant_id": "MERCH-007",
        "transaction_ids": ["TXN-101", "TXN-102", "TXN-103"],
    },
    "Merchant Query — High Chargeback": {
        "case_type": "merchant_query",
        "raw_input": "Merchant flagged for elevated chargeback rate of 7.2% over the last 30 days. Review required to determine if merchant agreement should be suspended.",
        "customer_id": None,
        "merchant_id": "MERCH-999",
        "transaction_ids": ["TXN-201", "TXN-202"],
    },
}

preset_result = None
with col1:
    if st.button("Card Dispute — Dubai", use_container_width=True):
        preset_result = presets["Card Dispute — Dubai"]
with col2:
    if st.button("Transaction Anomaly — Velocity", use_container_width=True):
        preset_result = presets["Transaction Anomaly — Velocity"]
with col3:
    if st.button("Merchant Query — High Chargeback", use_container_width=True):
        preset_result = presets["Merchant Query — High Chargeback"]

# ── Run investigation ───────────────────────────────────────────────────────
def run_investigation(payload: dict):
    with st.spinner("Running multi-agent investigation... (this takes 20-40 seconds)"):
        try:
            response = httpx.post(
                f"{API_URL}/investigate",
                json=payload,
                timeout=120,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            st.error(f"API error: {e.response.text}")
            return None
        except Exception as e:
            st.error(f"Connection error: {str(e)}")
            return None


payload = None

if preset_result:
    payload = preset_result

if submitted and raw_input:
    payload = {
        "case_type": case_type,
        "raw_input": raw_input,
        "customer_id": customer_id or None,
        "merchant_id": merchant_id or None,
        "transaction_ids": [t.strip() for t in txn_input.split(",") if t.strip()],
    }

if payload:
    result = run_investigation(payload)

    if result:
        # ── Decision banner ─────────────────────────────────────────────────
        st.divider()
        decision_code = result["decision_code"]
        confidence = result["confidence_score"]
        guardrail_passed = result["guardrail_passed"]

        colour_map = {
            "APPROVE": "🟢",
            "DECLINE": "🔴",
            "ESCALATE": "🟡",
            "REQUEST_INFO": "🔵",
        }
        icon = colour_map.get(decision_code, "⚪")

        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Decision", f"{icon} {decision_code}")
        col_b.metric("Confidence Score", f"{confidence:.0%}")
        col_c.metric("Guardrail", "✅ Passed" if guardrail_passed else "❌ Override")

        st.caption(f"**Case ID:** {result['case_id']}")

        # ── Tabs ────────────────────────────────────────────────────────────
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📋 Final Decision",
            "🔎 Anomaly Findings",
            "⚖️ Guardrails",
            "📜 Investigation Plan",
            "🧭 Agent Trace",
        ])

        with tab1:
            st.subheader("Final Decision")
            st.write(result["final_decision"])
            st.subheader("Reasoning Trail")
            st.write(result["reasoning"])

        with tab2:
            st.subheader("Transaction Anomaly Findings")
            st.markdown(result["anomaly_findings"])

        with tab3:
            st.subheader("Guardrail Assessment")
            if guardrail_passed:
                st.success("All guardrail checks passed.")
            else:
                st.error("Guardrail violations detected — decision overridden to ESCALATE.")

            st.write("**LLM Critique:**", result["llm_critique"])

            if result["guardrail_violations"]:
                st.subheader("Violations")
                for v in result["guardrail_violations"]:
                    st.warning(v)

        with tab4:
            st.subheader("Investigation Plan")
            for i, step in enumerate(result["investigation_plan"], 1):
                st.write(f"**{i}.** {step}")

        with tab5:
            st.subheader("Agent Trace")
            valid_tags = ["[PLANNER]", "[TRANSACTION_ANALYST]", "[POLICY_RETRIEVER]", "[DECISION_ORCHESTRATOR]", "[GUARDRAILS]"]
            for entry in result["agent_trace"]:
                entry_str = str(entry) if not isinstance(entry, str) else entry
                if not any(tag in entry_str for tag in valid_tags):
                    continue
                if "[PLANNER]" in entry_str:
                    st.info(entry_str)
                elif "[TRANSACTION_ANALYST]" in entry_str:
                    st.warning(entry_str)
                elif "[POLICY_RETRIEVER]" in entry_str:
                    st.success(entry_str)
                elif "[DECISION_ORCHESTRATOR]" in entry_str:
                    if "ESCALATE" in entry_str or "DECLINE" in entry_str:
                        st.error(entry_str)
                    else:
                        st.success(entry_str)
                elif "[GUARDRAILS]" in entry_str:
                    st.info(entry_str)
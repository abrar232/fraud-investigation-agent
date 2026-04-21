"""
FastAPI backend — receives investigation cases and runs them through the agent graph.
"""

import uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from graph import fraud_graph
from observability.langfuse_tracer import create_trace, finalise_trace
from observability.structured_logger import log_event, log_decision, log_error

app = FastAPI(
    title="AmEx Fraud Investigation Agent",
    description="Multi-agent LLM system for fraud investigation and card dispute resolution",
    version="0.1.0",
)


class CaseRequest(BaseModel):
    case_type: str                        # "card_dispute" | "merchant_query" | "transaction_anomaly"
    raw_input: str
    customer_id: Optional[str] = None
    merchant_id: Optional[str] = None
    transaction_ids: list[str] = []


class CaseResponse(BaseModel):
    case_id: str
    decision_code: str
    confidence_score: float
    final_decision: str
    reasoning: str
    guardrail_passed: bool
    guardrail_violations: list[str]
    llm_critique: str
    investigation_plan: list[str]
    anomaly_findings: str
    agent_trace: list[str]


@app.get("/health")
def health():
    return {"status": "ok", "service": "fraud-investigation-agent"}


@app.post("/investigate", response_model=CaseResponse)
def investigate(request: CaseRequest):
    case_id = f"CASE-{uuid.uuid4().hex[:8].upper()}"

    input_state = {
        "case_id": case_id,
        "case_type": request.case_type,
        "raw_input": request.raw_input,
        "customer_id": request.customer_id,
        "merchant_id": request.merchant_id,
        "transaction_ids": request.transaction_ids,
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

    # ── Langfuse trace ──────────────────────────────────────────────────────
    trace = create_trace(case_id, request.case_type, request.model_dump())
    log_event("CASE_STARTED", case_id, "api", {"case_type": request.case_type})

    try:
        result = fraud_graph.invoke(input_state)
    except Exception as e:
        log_error(case_id, "graph", str(e))
        raise HTTPException(status_code=500, detail=f"Graph execution error: {str(e)}")

    log_decision(
        case_id,
        result.get("decision_code", "UNKNOWN"),
        result.get("confidence_score", 0.0),
        result.get("guardrail_passed", False),
    )

    finalise_trace(trace, {
        "decision_code": result.get("decision_code"),
        "confidence_score": result.get("confidence_score"),
        "guardrail_passed": result.get("guardrail_passed"),
    }, result.get("guardrail_passed", False))

    # ── Format agent trace for response ────────────────────────────────────
    trace_messages = []
    for msg in result.get("agent_trace", []):
        if hasattr(msg, "content"):
            trace_messages.append(msg.content)
        else:
            trace_messages.append(str(msg))

    return CaseResponse(
        case_id=case_id,
        decision_code=result.get("decision_code", "UNKNOWN"),
        confidence_score=result.get("confidence_score", 0.0),
        final_decision=result.get("final_decision", ""),
        reasoning=result.get("reasoning", ""),
        guardrail_passed=result.get("guardrail_passed", False),
        guardrail_violations=result.get("guardrail_violations", []),
        llm_critique=result.get("llm_critique", ""),
        investigation_plan=result.get("investigation_plan", []),
        anomaly_findings=result.get("anomaly_findings", ""),
        agent_trace=trace_messages,
    )
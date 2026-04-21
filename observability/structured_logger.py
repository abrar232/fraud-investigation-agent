"""
Structured logger — outputs JSON logs compatible with AWS CloudWatch.
Every agent action is logged as a structured event.
"""

import json
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("fraud-agent")


def log_event(event_type: str, case_id: str, agent: str, data: dict):
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "case_id": case_id,
        "agent": agent,
        "data": data,
    }
    logger.info(json.dumps(entry))


def log_error(case_id: str, agent: str, error: str):
    log_event("ERROR", case_id, agent, {"error": error})


def log_decision(case_id: str, decision_code: str, confidence: float, guardrail_passed: bool):
    log_event("DECISION", case_id, "decision_orchestrator", {
        "decision_code": decision_code,
        "confidence_score": confidence,
        "guardrail_passed": guardrail_passed,
    })
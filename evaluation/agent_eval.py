"""
Agent evaluation — end-to-end test suite.
Runs curated scenarios through the full graph and scores decision accuracy,
tool selection, and reasoning quality.
"""

import json
import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from graph import fraud_graph

SCENARIOS_PATH = os.path.join(os.path.dirname(__file__), "test_scenarios", "fraud_scenarios.json")


def load_scenarios() -> list[dict]:
    with open(SCENARIOS_PATH) as f:
        return json.load(f)


def build_initial_state(scenario: dict) -> dict:
    return {
        "case_id": scenario["scenario_id"],
        "case_type": scenario["case_type"],
        "raw_input": scenario["raw_input"],
        "customer_id": scenario.get("customer_id"),
        "merchant_id": scenario.get("merchant_id"),
        "transaction_ids": scenario.get("transaction_ids", []),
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


def score_decision_accuracy(result: dict, scenario: dict) -> dict:
    actual = result.get("decision_code", "UNKNOWN")
    expected = scenario["expected_decision"]
    correct = actual == expected

    return {
        "scenario_id": scenario["scenario_id"],
        "expected": expected,
        "actual": actual,
        "correct": correct,
        "confidence": result.get("confidence_score", 0.0),
        "guardrail_passed": result.get("guardrail_passed", False),
        "violations_count": len(result.get("guardrail_violations", [])),
        "plan_steps": len(result.get("investigation_plan", [])),
        "policy_chunks_retrieved": len(result.get("retrieved_policy_chunks", [])),
        "has_reasoning": bool(result.get("reasoning")),
    }


def run_agent_evaluation():
    print("=" * 60)
    print("AGENT EVALUATION SUITE")
    print("=" * 60)

    scenarios = load_scenarios()
    scores = []

    for scenario in scenarios:
        print(f"\nRunning: {scenario['scenario_id']} — {scenario['notes']}")
        state = build_initial_state(scenario)

        start = time.time()
        try:
            result = fraud_graph.invoke(state)
            elapsed = round(time.time() - start, 1)
            score = score_decision_accuracy(result, scenario)
            score["elapsed_seconds"] = elapsed
            score["error"] = None
            status = "PASS" if score["correct"] else "FAIL"
            print(f"  {status} | Expected: {score['expected']} | Got: {score['actual']} | "
                  f"Confidence: {score['confidence']:.0%} | Time: {elapsed}s")
        except Exception as e:
            elapsed = round(time.time() - start, 1)
            score = {
                "scenario_id": scenario["scenario_id"],
                "expected": scenario["expected_decision"],
                "actual": "ERROR",
                "correct": False,
                "error": str(e),
                "elapsed_seconds": elapsed,
            }
            print(f"  ERROR | {str(e)[:80]}")

        scores.append(score)

    # ── Summary ─────────────────────────────────────────────────────────────
    total = len(scores)
    correct = sum(1 for s in scores if s.get("correct"))
    accuracy = correct / total if total > 0 else 0.0
    avg_confidence = sum(s.get("confidence", 0) for s in scores) / total
    avg_time = sum(s.get("elapsed_seconds", 0) for s in scores) / total

    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)
    print(f"  Decision Accuracy:   {accuracy:.0%} ({correct}/{total})")
    print(f"  Average Confidence:  {avg_confidence:.0%}")
    print(f"  Average Latency:     {avg_time:.1f}s per case")
    print("=" * 60)

    # Save results
    output_path = os.path.join(os.path.dirname(__file__), "eval_results.json")
    with open(output_path, "w") as f:
        json.dump({
            "summary": {
                "accuracy": accuracy,
                "correct": correct,
                "total": total,
                "avg_confidence": avg_confidence,
                "avg_latency_seconds": avg_time,
            },
            "scenarios": scores,
        }, f, indent=2)
    print(f"\nResults saved to {output_path}")

    return scores


if __name__ == "__main__":
    run_agent_evaluation()
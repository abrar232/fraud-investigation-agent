"""
Mock fraud signals feed.
Simulates real-time and batch fraud scoring signals from AmEx's fraud detection platform.
In production these would come from internal ML scoring services and rule engines.
"""

import random
from datetime import datetime


def get_fraud_signals(transaction_ids: list[str], customer_id: str = None) -> dict:
    """
    Retrieve fraud signal scores for a set of transactions.
    Returns velocity checks, geo-anomaly flags, device fingerprint signals, and ML risk scores.
    """
    signals = []
    for txn_id in transaction_ids:
        random.seed(txn_id + "fraud")  # Different seed from ledger for independent signals
        ml_score = round(random.uniform(0.0, 1.0), 3)
        risk_band = (
            "CRITICAL" if ml_score > 0.85 else
            "HIGH"     if ml_score > 0.65 else
            "MEDIUM"   if ml_score > 0.40 else
            "LOW"
        )

        signals.append({
            "transaction_id": txn_id,
            "ml_fraud_score": ml_score,
            "risk_band": risk_band,
            "velocity_flag": random.choice([True, False, False, False]),
            "geo_anomaly": random.choice([True, False, False]),
            "device_fingerprint_match": random.choice([True, True, True, False]),
            "ip_reputation_score": round(random.uniform(0.0, 1.0), 3),
            "card_not_present_risk": random.choice([True, False]),
            "unusual_merchant_category": random.choice([True, False, False]),
            "time_of_day_anomaly": random.choice([True, False, False, False]),
            "rule_engine_flags": random.sample([
                "HIGH_VALUE_ONLINE", "NEW_MERCHANT", "FOREIGN_CURRENCY",
                "RAPID_SUCCESSION", "DORMANT_CARD_ACTIVITY"
            ], k=random.randint(0, 2)),
            "signal_timestamp": datetime.now().isoformat(),
        })

    customer_risk = None
    if customer_id:
        random.seed(customer_id + "risk")
        customer_risk = {
            "customer_id": customer_id,
            "overall_risk_score": round(random.uniform(0.0, 1.0), 3),
            "account_takeover_probability": round(random.uniform(0.0, 0.5), 3),
            "recent_password_change": random.choice([True, False]),
            "new_device_detected": random.choice([True, False]),
            "address_change_last_30_days": random.choice([True, False]),
        }

    return {
        "transaction_signals": signals,
        "customer_risk_profile": customer_risk,
        "query_timestamp": datetime.now().isoformat(),
    }


def get_network_signals(transaction_ids: list[str]) -> dict:
    """
    Network-level signals — cross-merchant and cross-customer pattern detection.
    Simulates signals that would come from AmEx's graph-based fraud detection network.
    """
    random.seed(str(transaction_ids))
    return {
        "linked_fraud_cases": random.randint(0, 3),
        "merchant_compromise_alert": random.choice([True, False, False, False]),
        "card_testing_pattern": random.choice([True, False, False]),
        "compromised_batch_indicator": random.choice([True, False, False, False]),
        "network_alert_level": random.choice(["NONE", "LOW", "MEDIUM", "HIGH"]),
    }
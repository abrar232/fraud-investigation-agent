"""
Mock internal transaction ledger API.
Simulates what would be a real AmEx internal service call in production.
Returns transaction history, merchant data, and customer account info.
"""

import random
from datetime import datetime, timedelta
from faker import Faker

fake = Faker()


def get_transactions(transaction_ids: list[str], customer_id: str = None) -> dict:
    """
    Fetch transaction records by ID.
    In production this would be an authenticated HTTP call to an internal ledger service.
    """
    transactions = []
    for txn_id in transaction_ids:
        random.seed(txn_id)  # Deterministic output per transaction ID
        amount = round(random.uniform(10.0, 4500.0), 2)
        days_ago = random.randint(0, 30)
        txn_date = (datetime.now() - timedelta(days=days_ago)).isoformat()
        merchant_category = random.choice([
            "RETAIL", "RESTAURANT", "TRAVEL", "ONLINE", "ATM", "FUEL", "LUXURY"
        ])
        country = random.choice(["GBR", "USA", "FRA", "NLD", "ARE", "SGP", "GBR", "GBR"])
        status = random.choice(["POSTED", "POSTED", "POSTED", "PENDING", "DECLINED"])

        transactions.append({
            "transaction_id": txn_id,
            "amount_gbp": amount,
            "currency": random.choice(["GBP", "USD", "EUR"]),
            "merchant_name": fake.company(),
            "merchant_category": merchant_category,
            "merchant_country": country,
            "transaction_date": txn_date,
            "status": status,
            "channel": random.choice(["CONTACTLESS", "CHIP_PIN", "ONLINE", "MAGSTRIPE"]),
            "customer_id": customer_id or f"CUST-{random.randint(100000, 999999)}",
            "card_present": random.choice([True, True, False]),
        })

    return {
        "transactions": transactions,
        "total_count": len(transactions),
        "query_timestamp": datetime.now().isoformat(),
    }


def get_customer_account(customer_id: str) -> dict:
    """Fetch customer account summary."""
    random.seed(customer_id)
    return {
        "customer_id": customer_id,
        "account_status": random.choice(["ACTIVE", "ACTIVE", "ACTIVE", "RESTRICTED"]),
        "card_tier": random.choice(["STANDARD", "GOLD", "PLATINUM", "CENTURION"]),
        "account_age_years": round(random.uniform(0.5, 15.0), 1),
        "average_monthly_spend_gbp": round(random.uniform(500, 12000), 2),
        "previous_disputes": random.randint(0, 5),
        "country_of_residence": "GBR",
        "high_value_customer": random.choice([True, False]),
    }


def get_merchant_profile(merchant_id: str) -> dict:
    """Fetch merchant profile and risk indicators."""
    random.seed(merchant_id)
    return {
        "merchant_id": merchant_id,
        "merchant_name": fake.company(),
        "category": random.choice(["RETAIL", "RESTAURANT", "TRAVEL", "ONLINE", "LUXURY"]),
        "country": random.choice(["GBR", "USA", "FRA", "NLD"]),
        "dispute_rate_percent": round(random.uniform(0.1, 8.5), 2),
        "months_on_platform": random.randint(1, 120),
        "chargeback_history": random.randint(0, 50),
        "risk_tier": random.choice(["LOW", "MEDIUM", "HIGH"]),
    }
"""Semantic business-metric mappings used to guide NL-to-SQL generation."""

SEMANTIC_METRICS = {
    "revenue": {
        "description": "Total credit transactions",
        "sql": "SUM(amount) FILTER (WHERE txn_type = 'credit')",
    },
    "total_debits": {
        "description": "Total debit transactions",
        "sql": "SUM(amount) FILTER (WHERE txn_type = 'debit')",
    },
    "active_customers": {
        "description": "Customers with transactions in last 30 days",
        "sql": (
            "COUNT(DISTINCT a.customer_id) "
            "FROM transactions t JOIN accounts a ON t.account_id = a.account_id "
            "WHERE t.txn_date >= CURRENT_DATE - INTERVAL '30 days'"
        ),
    },
    "total_deposits_today": {
        "description": "Total credit amount posted today",
        "sql": "SUM(amount) FILTER (WHERE txn_type = 'credit' AND DATE(txn_date) = CURRENT_DATE)",
    },
}


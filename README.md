# AI Banking Natural Language to SQL Assistant

## Overview

This project enables business users and analysts to ask banking analytics questions in natural language and automatically converts them into SQL queries that run on a PostgreSQL database. It combines a Streamlit user interface, a local Ollama LLM for SQL generation, and production-style SQL safety and guardrail layers.

## Key Features

- Natural Language -> SQL generation using local LLM (Ollama)
- Schema-aware prompt generation
- Semantic business metrics layer
- SQL safety validator (SELECT-only enforcement)
- Query cost guardrails
- PostgreSQL analytics execution
- Streamlit interactive dashboard
- Query result caching
- Conversation memory for follow-up questions

## Architecture

```text
User Question
  ->
Streamlit UI
  ->
Schema Retrieval + Semantic Metrics
  ->
Ollama LLM (SQL generation)
  ->
SQL Validator
  ->
Query Guardrail
  ->
PostgreSQL
  ->
Results Display
```

## Database Schema

The project uses these core banking tables:

- `branches`
- `customers`
- `accounts`
- `transactions`
- `loans`

Relationship summary:

- One branch has many customers, accounts, and loans.
- One customer can have many accounts and loans.
- One account can have many transactions.

## Example Questions

- Show top 5 customers with highest balance
- Total deposits today
- Branch wise loan totals
- Customers from Mumbai
- Revenue last 7 days

## Example Generated SQL

```sql
SELECT c.full_name, a.balance
FROM customers c
JOIN accounts a ON c.customer_id = a.customer_id
ORDER BY a.balance DESC
LIMIT 5;
```

## Technologies Used

- Python
- Streamlit
- PostgreSQL
- Ollama
- Pandas
- SQLAlchemy

## How to Run the Project

1. Clone repository
2. Create and activate virtual environment
3. Install dependencies

```bash
pip install -r requirements.txt
```

4. Start PostgreSQL and create database (`banking_db`)
5. Load database schema and sample data

```bash
psql -U postgres -d banking_db -f database/create_tables.sql
psql -U postgres -d banking_db -f database/insert_sample_data.sql
```

6. Install Ollama and pull model

```bash
ollama pull llama3
```

7. Run application

```bash
streamlit run app/streamlit_app.py
```

## Project Structure

```text
nl_sql_bank_assistant/
├── app/
│   ├── __init__.py
│   └── streamlit_app.py
├── services/
│   ├── __init__.py
│   ├── llm_service.py
│   ├── query_validator.py
│   ├── semantic_metrics.py
│   └── sql_executor.py
├── utils/
│   ├── __init__.py
│   └── db_connection.py
├── config/
│   ├── __init__.py
│   └── config.py
├── database/
│   ├── create_tables.sql
│   ├── insert_sample_data.sql
│   └── init_db.sql
├── prompts/
│   └── sql_prompt.txt
├── logs/
│   └── .gitkeep
├── requirements.txt
├── setup.sh
├── README.md
├── .env.example
└── .gitignore
```

## Future Improvements

- Query visualization
- Automatic dashboard generation
- Vector database schema retrieval
- Production deployment (container + CI/CD + monitoring)

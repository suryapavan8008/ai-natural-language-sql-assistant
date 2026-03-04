from functools import lru_cache
import logging
from pathlib import Path
import re
import time

import ollama
from sqlalchemy import inspect

from config.config import settings
from services.semantic_metrics import SEMANTIC_METRICS
from utils.db_connection import get_engine

logger = logging.getLogger(__name__)
TABLE_KEYWORDS = {
    "customers": ["customer", "user"],
    "accounts": ["account", "balance"],
    "transactions": ["transaction", "payment"],
    "loans": ["loan"],
    "branches": ["branch"],
}


class LLMServiceError(RuntimeError):
    """Raised when LLM SQL generation fails."""


def _load_prompt_template() -> str:
    """Load prompt template text from prompts/sql_prompt.txt."""
    project_root = Path(__file__).resolve().parents[1]
    prompt_path = project_root / "prompts" / "sql_prompt.txt"
    return prompt_path.read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def _get_schema_metadata() -> dict[str, dict[str, list[dict[str, str]]]]:
    """Load and cache schema metadata so introspection is done only once per process."""
    logger.info("Loading database schema metadata into cache")
    engine = get_engine()
    inspector = inspect(engine)

    schema_map: dict[str, dict[str, list[dict[str, str]]]] = {}
    tables = inspector.get_table_names(schema="public")
    for table_name in sorted(tables):
        columns = inspector.get_columns(table_name, schema="public")
        foreign_keys = inspector.get_foreign_keys(table_name, schema="public")
        schema_map[table_name] = {
            "columns": [{"name": str(c["name"]), "type": str(c["type"])} for c in columns],
            "foreign_keys": [
                {
                    "referred_table": str(fk.get("referred_table", "")),
                    "constrained_columns": ",".join(fk.get("constrained_columns", [])),
                    "referred_columns": ",".join(fk.get("referred_columns", [])),
                }
                for fk in foreign_keys
            ],
        }
    return schema_map


def detect_relevant_tables(question: str, schema_tables: list[str]) -> list[str]:
    """Keyword-based table detection; if no hit, include all known tables."""
    question_lower = question.lower()
    detected_tables: set[str] = set()
    for table, keywords in TABLE_KEYWORDS.items():
        if table not in schema_tables:
            continue
        for keyword in keywords:
            if keyword in question_lower:
                detected_tables.add(table)

    if not detected_tables:
        return sorted([table for table in TABLE_KEYWORDS if table in schema_tables]) or sorted(schema_tables)

    return sorted(detected_tables)


def _build_schema_description(selected_tables: list[str]) -> str:
    """Build prompt-ready schema text for only the selected relevant tables."""
    schema_map = _get_schema_metadata()
    lines = []
    for table_name in selected_tables:
        table = schema_map.get(table_name)
        if not table:
            continue

        lines.append(f"Table: {table_name}")
        for column in table["columns"]:
            lines.append(f"  - {column['name']} ({column['type']})")
        for fk in table["foreign_keys"]:
            lines.append(
                f"  - FK: {fk['constrained_columns']} -> {fk['referred_table']}.{fk['referred_columns']}"
            )
    return "\n".join(lines)


def _strip_markdown(sql_text: str) -> str:
    """Ensure only raw SQL is returned to the caller."""
    cleaned = re.sub(r"^```(?:sql)?", "", sql_text.strip(), flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"```$", "", cleaned).strip()
    return cleaned


def detect_business_metric(question: str):
    """Return matched semantic metric key from user question, if any."""
    question_lower = question.lower()
    for metric in SEMANTIC_METRICS.keys():
        if metric.replace("_", " ") in question_lower:
            return metric
    return None


def _build_metric_context() -> str:
    """Format semantic metric definitions to inject into the LLM prompt."""
    lines = []
    for metric, info in SEMANTIC_METRICS.items():
        lines.append(f"{metric}: {info['description']} -> SQL: {info['sql']}")
    return "\n".join(lines)


def generate_sql_from_question(question: str, conversation_context: str = "") -> str:
    """Generate PostgreSQL SELECT SQL from a natural language question using Ollama."""

    if not question or not question.strip():
        raise LLMServiceError("User question is empty.")

    logger.info("Generating SQL from user question via LLM")

    try:
        prompt_template = _load_prompt_template()
        schema_map = _get_schema_metadata()
        selected_tables = detect_relevant_tables(question.strip(), sorted(schema_map.keys()))
        logger.info("Selected tables for query: %s", ", ".join(selected_tables))
        detected_metric = detect_business_metric(question.strip())
        if detected_metric:
            logger.info("Detected business metric in question: %s", detected_metric)
        schema_description = _build_schema_description(selected_tables)
        base_prompt = prompt_template.format(schema=schema_description, question=question.strip())
        metric_context = _build_metric_context()
        base_prompt = (
            f"{base_prompt}\n\n"
            f"Business metrics available:\n{metric_context}\n"
        )
        prompt = base_prompt
        if conversation_context.strip():
            prompt = (
                f"Conversation context:\n{conversation_context.strip()}\n\n"
                f"{base_prompt}"
            )

        max_retries = 2
        sql_text = ""

        for attempt in range(max_retries + 1):
            try:
                response = ollama.chat(
                    model=settings.ollama_model,
                    messages=[{"role": "user", "content": prompt}],
                )
                sql_text = (response.get("message", {}).get("content") or "").strip()
                if not sql_text:
                    raise LLMServiceError("LLM returned empty output.")
                break
            except Exception as exc:  # pylint: disable=broad-except
                if attempt < max_retries:
                    logger.warning(
                        "LLM request failed on attempt %s. Retrying in 1 second. Error: %s",
                        attempt + 1,
                        exc,
                    )
                    time.sleep(1)
                    continue
                raise

        cleaned_sql = _strip_markdown(sql_text)

        logger.info("SQL generated successfully")
        logger.info("Generated SQL: %s", cleaned_sql)
        return cleaned_sql

    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("LLM SQL generation failed")
        raise LLMServiceError(f"LLM generation failed: {exc}") from exc


def generate_sql_explanation(sql_query: str) -> str:
    """Generate a short plain-English explanation (2-3 sentences) for a SQL query."""
    if not sql_query or not sql_query.strip():
        raise LLMServiceError("SQL query is empty. Cannot generate explanation.")

    logger.info("Generating SQL explanation via LLM")

    explanation_prompt = (
        "Explain the following PostgreSQL query in plain English.\n"
        "Rules:\n"
        "1) Keep it short: maximum 2 to 3 sentences.\n"
        "2) Do not include SQL code blocks.\n"
        "3) Focus on what data is filtered, grouped, and returned.\n\n"
        f"SQL Query:\n{sql_query.strip()}"
    )

    try:
        response = ollama.chat(
            model=settings.ollama_model,
            messages=[{"role": "user", "content": explanation_prompt}],
        )
        explanation = (response.get("message", {}).get("content") or "").strip()
        if not explanation:
            raise LLMServiceError("LLM returned empty explanation.")
        return explanation

    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("SQL explanation generation failed")
        raise LLMServiceError(f"SQL explanation generation failed: {exc}") from exc


def repair_sql_query(original_sql: str, error_message: str) -> str:
    """Repair a SQL query using PostgreSQL error feedback and return SQL-only output."""
    if not original_sql or not original_sql.strip():
        raise LLMServiceError("Original SQL is empty. Cannot repair query.")

    repair_prompt = (
        "You are a PostgreSQL SQL repair assistant.\n"
        "Fix the SQL query based on the PostgreSQL error.\n"
        "Rules:\n"
        "1) Return only one corrected SQL SELECT statement.\n"
        "2) Do not include markdown, comments, or explanations.\n"
        "3) Do not use DROP, DELETE, UPDATE, TRUNCATE, ALTER, INSERT, CREATE, or GRANT.\n\n"
        f"Original SQL:\n{original_sql.strip()}\n\n"
        f"PostgreSQL error:\n{error_message.strip()}"
    )

    try:
        response = ollama.chat(
            model=settings.ollama_model,
            messages=[{"role": "user", "content": repair_prompt}],
        )
        repaired_sql = _strip_markdown((response.get("message", {}).get("content") or "").strip())
        if not repaired_sql:
            raise LLMServiceError("LLM returned empty repaired SQL.")
        return repaired_sql
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("SQL repair generation failed")
        raise LLMServiceError(f"SQL repair generation failed: {exc}") from exc

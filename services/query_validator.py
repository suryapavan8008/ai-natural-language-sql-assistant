import re
from dataclasses import dataclass
import logging

from config.config import settings

logger = logging.getLogger(__name__)

# Keywords that should never be executed from NL-to-SQL assistant.
BLOCKED_KEYWORDS = {
    "DROP",
    "DELETE",
    "UPDATE",
    "TRUNCATE",
    "ALTER",
    "INSERT",
    "CREATE",
    "GRANT",
    "REVOKE",
    "CALL",
    "EXECUTE",
}


class QueryValidationError(ValueError):
    """Raised when generated SQL violates safety guardrails."""


@dataclass
class ValidationResult:
    is_valid: bool
    message: str
    sql: str


def _strip_code_fences(sql_text: str) -> str:
    """Remove markdown code fences if LLM returns ```sql ... ``` formatting."""
    cleaned = re.sub(r"^```(?:sql)?", "", sql_text.strip(), flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"```$", "", cleaned).strip()
    return cleaned


def _extract_first_query(sql_text: str) -> str:
    """Extract SQL starting at the first SELECT/WITH token from noisy LLM output."""
    # Remove inline/backtick markdown noise that can appear around SQL.
    sql_clean = sql_text.replace("```sql", "").replace("```", "").replace("`", "").strip()

    match = re.search(r"\b(select|with)\b", sql_clean, flags=re.IGNORECASE)
    if not match:
        raise QueryValidationError("Only SELECT queries are allowed.")

    return sql_clean[match.start():].strip()


def validate_and_sanitize_sql(sql_text: str) -> ValidationResult:
    """Validate SQL and enforce read-only, single-statement, limited-result query."""
    if not sql_text or not sql_text.strip():
        raise QueryValidationError("Generated SQL is empty.")

    sql = _strip_code_fences(sql_text)
    sql = _extract_first_query(sql)
    normalized = re.sub(r"\s+", " ", sql).strip()
    upper_sql = normalized.upper()

    logger.info("Validating generated SQL")

    # Allow only SELECT queries, including CTE forms that start with WITH.
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        raise QueryValidationError("Only SELECT queries are allowed.")

    # Block dangerous keywords.
    for keyword in BLOCKED_KEYWORDS:
        if re.search(rf"\b{keyword}\b", upper_sql):
            raise QueryValidationError(f"Blocked keyword detected: {keyword}")

    # Reject multiple statements. A single trailing semicolon is fine.
    semicolon_count = normalized.count(";")
    if semicolon_count > 1:
        raise QueryValidationError("Multiple SQL statements are not allowed.")
    if semicolon_count == 1 and not normalized.endswith(";"):
        raise QueryValidationError("Semicolon found in middle of query; multiple statements are not allowed.")

    # Remove a safe trailing semicolon for consistent execution.
    if normalized.endswith(";"):
        normalized = normalized[:-1].strip()
        upper_sql = normalized.upper()

    # Enforce LIMIT when not present.
    if not re.search(r"\bLIMIT\b", upper_sql):
        normalized = f"{normalized} LIMIT {settings.default_result_limit}"

    logger.info("SQL validation passed")
    return ValidationResult(is_valid=True, message="SQL is valid.", sql=normalized)

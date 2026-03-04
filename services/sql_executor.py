import logging
import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from config.config import settings
from services.llm_service import LLMServiceError, repair_sql_query
from services.query_validator import QueryValidationError, validate_and_sanitize_sql
from utils.db_connection import get_engine

logger = logging.getLogger(__name__)
QUERY_CACHE_TTL_SECONDS = 60
_QUERY_RESULT_CACHE: dict[str, dict[str, object]] = {}


class SQLExecutionError(RuntimeError):
    """Raised when SQL execution fails in the database layer."""


@dataclass
class QueryExecutionResult:
    """Return object containing query output and runtime metrics."""

    dataframe: pd.DataFrame
    execution_time_ms: int
    row_count: int


def _get_cached_result(sql_query: str) -> pd.DataFrame | None:
    """Return cached DataFrame when entry is still fresh, otherwise None."""
    cache_entry = _QUERY_RESULT_CACHE.get(sql_query)
    if not cache_entry:
        return None

    cached_at = float(cache_entry["cached_at"])
    if (time.time() - cached_at) > QUERY_CACHE_TTL_SECONDS:
        _QUERY_RESULT_CACHE.pop(sql_query, None)
        return None

    cached_df = cache_entry["dataframe"]
    if isinstance(cached_df, pd.DataFrame):
        return cached_df.copy(deep=True)
    return None


def _set_cached_result(sql_query: str, dataframe: pd.DataFrame) -> None:
    """Store query result in cache with insertion timestamp."""
    _QUERY_RESULT_CACHE[sql_query] = {
        "dataframe": dataframe.copy(deep=True),
        "cached_at": time.time(),
    }


def _get_query_history_logger() -> logging.Logger:
    """Create a dedicated logger that writes query audit entries to logs/query_history.log."""
    query_logger = logging.getLogger("query_history")
    if query_logger.handlers:
        return query_logger

    project_root = Path(__file__).resolve().parents[1]
    log_dir = project_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    handler = logging.FileHandler(log_dir / "query_history.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))
    query_logger.addHandler(handler)
    query_logger.setLevel(logging.INFO)
    query_logger.propagate = False
    return query_logger


def _log_query_history(user_question: str, sql_query: str, row_count: int, execution_time_ms: int) -> None:
    """Persist query execution metadata for traceability and debugging."""
    safe_question = user_question.replace('"', "'").strip()
    safe_sql = " ".join(sql_query.replace('"', "'").split())
    query_logger = _get_query_history_logger()
    query_logger.info(
        'question="%s" | sql="%s" | rows=%s | time=%sms',
        safe_question,
        safe_sql,
        row_count,
        execution_time_ms,
    )


def validate_sql_syntax(sql_query: str) -> None:
    """Validate SQL syntax safely using EXPLAIN before actual query execution."""
    engine = get_engine()
    try:
        with engine.connect() as connection:
            with connection.begin():
                connection.execute(
                    text("SET LOCAL statement_timeout = :timeout_ms"),
                    {"timeout_ms": settings.query_timeout_ms},
                )
                # EXPLAIN parses/plans the query without executing it.
                connection.execute(text(f"EXPLAIN {sql_query}"))
        logger.info("SQL syntax validation passed")
    except SQLAlchemyError as exc:
        logger.exception("SQL syntax validation failed")
        raise SQLExecutionError(f"SQL syntax validation failed: {exc}") from exc
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("SQL syntax validation failed")
        raise SQLExecutionError(f"SQL syntax validation failed: {exc}") from exc


def check_query_cost(engine, sql_query: str) -> None:
    """Block risky full-table scans while allowing filtered/limited queries."""
    sql_lower = sql_query.lower()
    if "select *" in sql_lower and "limit" not in sql_lower and "where" not in sql_lower:
        raise SQLExecutionError(
            "Query blocked: full table scan without LIMIT or WHERE is not allowed."
        )

    explain_sql = f"EXPLAIN {sql_query}"
    try:
        with engine.connect() as conn:
            result = conn.execute(text(explain_sql))
            _ = "\n".join(str(row[0]) for row in result)
    except SQLExecutionError:
        raise
    except SQLAlchemyError as exc:
        logger.exception("Query cost check failed")
        raise SQLExecutionError(f"Query cost check failed: {exc}") from exc
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Query cost check failed")
        raise SQLExecutionError(f"Query cost check failed: {exc}") from exc


def execute_select_query(sql_query: str, user_question: str) -> QueryExecutionResult:
    """Execute validated SELECT SQL with timeout and return DataFrame plus runtime metrics."""
    logger.info("Starting SQL execution")
    engine = get_engine()
    start = time.perf_counter()

    try:
        sql_to_execute = sql_query
        try:
            validate_sql_syntax(sql_to_execute)
        except SQLExecutionError as syntax_error:
            logger.warning("Initial SQL syntax validation failed: %s", syntax_error)
            logger.info("Attempting SQL repair via LLM")

            try:
                repaired_sql = repair_sql_query(sql_to_execute, str(syntax_error))
                validated_repair = validate_and_sanitize_sql(repaired_sql)
                sql_to_execute = validated_repair.sql
                validate_sql_syntax(sql_to_execute)
            except (LLMServiceError, QueryValidationError, SQLExecutionError) as repair_exc:
                raise SQLExecutionError(
                    f"SQL syntax validation failed and repair was unsuccessful: {repair_exc}"
                ) from repair_exc

        check_query_cost(engine, sql_to_execute)

        cached_df = _get_cached_result(sql_to_execute)
        if cached_df is not None:
            logger.info("Cache hit for SQL query")
            execution_time_ms = int((time.perf_counter() - start) * 1000)
            row_count = len(cached_df)
            _log_query_history(user_question, sql_to_execute, row_count, execution_time_ms)
            return QueryExecutionResult(
                dataframe=cached_df,
                execution_time_ms=execution_time_ms,
                row_count=row_count,
            )

        logger.info("Cache miss, executing query")

        # Use a transaction so SET LOCAL applies only to this query execution.
        with engine.connect() as connection:
            with connection.begin():
                connection.execute(
                    text("SET LOCAL statement_timeout = :timeout_ms"),
                    {"timeout_ms": settings.query_timeout_ms},
                )
                result_df = pd.read_sql_query(text(sql_to_execute), connection)
        _set_cached_result(sql_to_execute, result_df)
        execution_time_ms = int((time.perf_counter() - start) * 1000)
        row_count = len(result_df)
        _log_query_history(user_question, sql_to_execute, row_count, execution_time_ms)

        logger.info("SQL execution completed successfully with %s rows in %sms", row_count, execution_time_ms)
        return QueryExecutionResult(
            dataframe=result_df,
            execution_time_ms=execution_time_ms,
            row_count=row_count,
        )

    except SQLAlchemyError as exc:
        logger.exception("Database execution failed")
        raise SQLExecutionError(f"Database execution failed: {exc}") from exc
    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Unexpected error during SQL execution")
        raise SQLExecutionError(f"Unexpected execution error: {exc}") from exc

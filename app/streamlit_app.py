import logging
import sys
from pathlib import Path

import streamlit as st

# Ensure project root is on sys.path when running: streamlit run app/streamlit_app.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from config.config import setup_logging, validate_openai_api_key  # noqa: E402
from services.llm_service import (  # noqa: E402
    LLMServiceError,
    generate_sql_explanation,
    generate_sql_from_question,
)
from services.query_validator import QueryValidationError, validate_and_sanitize_sql  # noqa: E402
from services.sql_executor import SQLExecutionError, execute_select_query  # noqa: E402

setup_logging()
logger = logging.getLogger(__name__)


def main() -> None:
    """Streamlit entry point for natural language to SQL assistant."""
    st.set_page_config(page_title="AI Banking NL2SQL Assistant", layout="wide")
    st.title("AI Banking Natural Language to SQL Assistant")
    st.write("Ask a banking question in plain English and get SQL + query results.")

    try:
        validate_openai_api_key()
    except ValueError as exc:
        logger.error("Configuration error: %s", exc)
        st.error(str(exc))
        st.stop()

    examples = [
        "Show top 5 customers with highest balance",
        "Total transactions today",
        "Customers from Mumbai",
        "Branch wise loan totals",
        "Total credits vs debits in last 7 days",
    ]
    placeholder_option = "Select an example question..."
    selected_example = st.selectbox("Example Questions", [placeholder_option] + examples)

    if "last_selected_example" not in st.session_state:
        st.session_state["last_selected_example"] = placeholder_option
    if "user_question" not in st.session_state:
        st.session_state["user_question"] = ""
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    # Auto-fill text area only when the dropdown selection changes.
    if (
        selected_example != placeholder_option
        and selected_example != st.session_state["last_selected_example"]
    ):
        st.session_state["user_question"] = selected_example
        st.session_state["last_selected_example"] = selected_example

    user_question = st.text_area(
        "Enter your question",
        placeholder="Example: Show top 5 customers with highest account balance",
        height=120,
        key="user_question",
    )

    if st.button("Generate Query", type="primary"):
        if not user_question.strip():
            st.error("Please enter a question before submitting.")
            return

        logger.info("Received user query: %s", user_question.strip())
        st.session_state["chat_history"].append(user_question.strip())
        context = "\n".join(st.session_state["chat_history"][-3:])

        try:
            with st.spinner("Generating SQL, validating, and executing query..."):
                generated_sql = generate_sql_from_question(user_question, context)

                validation = validate_and_sanitize_sql(generated_sql)
                logger.info("Validation result: %s", validation.message)

                execution_result = execute_select_query(validation.sql, user_question)

            with st.expander("Generated SQL", expanded=False):
                st.code(validation.sql, language="sql")

            st.subheader("Query Explanation")
            with st.expander("Explain this query", expanded=False):
                st.caption("Explanation is generated on demand to avoid extra latency.")
                if st.button("Generate Explanation", key="generate_explanation"):
                    logger.info("SQL explanation generation triggered")
                    with st.spinner("Generating explanation..."):
                        explanation = generate_sql_explanation(validation.sql)
                    st.write(explanation)

            st.subheader("Query Results")
            st.dataframe(execution_result.dataframe, use_container_width=True)
            if not execution_result.dataframe.empty:
                csv_data = execution_result.dataframe.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="Download Results as CSV",
                    data=csv_data,
                    file_name="query_results.csv",
                    mime="text/csv",
                )

            st.subheader("Execution Metrics")
            col1, col2 = st.columns(2)
            col1.metric("Rows Returned", execution_result.row_count)
            col2.metric("Execution Time", f"{execution_result.execution_time_ms} ms")

            with st.expander("Recent Query History", expanded=False):
                history_path = PROJECT_ROOT / "logs" / "query_history.log"
                if history_path.exists():
                    history_lines = history_path.read_text(encoding="utf-8").splitlines()
                    recent_lines = history_lines[-10:]
                    if recent_lines:
                        st.code("\n".join(recent_lines))
                    else:
                        st.text("No query history yet")
                else:
                    st.text("No query history yet")

        except QueryValidationError as exc:
            logger.error("Validation error: %s", exc)
            st.error(f"Query blocked by safety rules: {exc}")
        except LLMServiceError as exc:
            logger.error("LLM service error: %s", exc)
            st.error(f"LLM generation failed: {exc}")
        except SQLExecutionError as exc:
            logger.error("SQL execution error: %s", exc)
            st.error(f"SQL execution failed: {exc}")
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Unexpected application error")
            st.error(f"Unexpected error: {exc}")


if __name__ == "__main__":
    main()

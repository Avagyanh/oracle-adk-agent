import base64
from io import BytesIO
import logging
from typing import Union, Optional
from mcp.server.fastmcp.exceptions import ToolError
from pathlib import Path
from .decorators import rdkit_tool
from .db_ops import get_table_overview, execute_query, list_schema_tables

logger = logging.getLogger(__name__)
# ---------------------------------------------------------------------------
# Oracle / DB tools
# ---------------------------------------------------------------------------

@rdkit_tool(description="List all table names in the configured Oracle schema.")
def list_tables() -> dict:
    """
    Returns:
        { "schema": "<owner>", "tables": [ ... ] }
    """
    try:
        from .db_ops import list_schema_tables, _owner
        return {
            "schema": _owner,
            "tables": list_schema_tables()
        }
    except Exception as e:
        logger.exception("list_tables failed")
        raise ToolError(f"list_tables failed: {e}") from e

@rdkit_tool(
    description=(
        "Get schema metadata for Oracle tables. "
        "If `table_name` is provided, returns metadata for that single table. "
        "If `table_name` is omitted or empty, returns a page of tables from the configured TABLE_LIST."
    )
)
def schema_search(
    table_name: Optional[str] = None,
    page: int = 0,
    page_size: int = 10,
) -> dict:
    """
    Returns metadata for Oracle tables in the configured schema.

    Modes:
      1) Single table:
         - If `table_name` is provided (non-empty), returns metadata for that table only.
         - Result shape (single table):
             {
               "schema_name": ...,
               "table_name": ...,
               "table_comment": ...,
               "first_n_columns": ...,
               "columns": [ ... ]
             }

      2) Paged multi-table:
         - If `table_name` is None or empty, returns a page of tables.
         - Tables are taken from the configured TABLE_LIST (or list_schema_tables()).
         - Result shape (page):
             {
               "schema_name": ...,
               "page": page,
               "page_size": page_size,
               "total_tables": N,
               "tables": [
                 {
                   "table_name": ...,
                   "table_comment": ...,
                   "first_n_columns": ...,
                   "columns": [ ... ]
                 },
                 ...
               ]
             }

    Args:
        table_name: Name of a single table (case-insensitive). If omitted/empty,
                    the function returns a page of tables instead.
        page: Zero-based page index when retrieving multiple tables.
        page_size: Number of tables per page when retrieving multiple tables.
    """
    # Normalize table_name
    table_name = (table_name or "").strip()
    # Defensive guards for paging
    if page < 0:
        page = 0
    if page_size <= 0:
        page_size = 10

    # --- Mode 1: single table ---
    if table_name:
        try:
            return get_table_overview(table_name)
        except ToolError:
            raise
        except Exception as e:
            logger.exception("schema_search (single-table) failed")
            raise ToolError(
                f"schema_search failed for table '{table_name}': {e}"
            ) from e

    # --- Mode 2: paged multi-table ---
    try:
        all_tables = list_schema_tables()  # e.g. from ORACLE.TABLE_LIST
    except Exception as e:
        logger.exception("schema_search (multi-table) failed to list tables")
        raise ToolError(f"schema_search failed to list tables: {e}") from e

    total = len(all_tables)
    start = page * page_size
    end = start + page_size
    slice_tables = all_tables[start:end]

    tables_meta = []
    for t in slice_tables:
        try:
            meta = get_table_overview(t)
            # keep only per-table info; schema_name is shared
            tables_meta.append(
                {
                    "table_name": meta.get("table_name"),
                    "table_comment": meta.get("table_comment"),
                    "first_n_columns": meta.get("first_n_columns"),
                    "columns": meta.get("columns"),
                }
            )
        except Exception as e:
            logger.warning(f"schema_search: skipping table {t} due to error: {e}")

    schema_name = None
    if tables_meta:
        # all tables are from the same owner/schema
        # we can peek into the first meta if needed
        schema_name = get_table_overview(slice_tables[0]).get("schema_name")

    return {
        "schema_name": schema_name,
        "page": page,
        "page_size": page_size,
        "total_tables": total,
        "tables": tables_meta,
    }


@rdkit_tool(description="Execute a read-only Oracle SELECT/WITH query and save the full result to CSV.")
def execute_sql(sql: str, label: Optional[str] = None) -> dict:
    """
    Execute a read-only SQL query against the configured Oracle database.

    The full result set is written to a CSV file in the configured results directory.
    A preview of the first rows is returned to the LLM.

    Args:
        sql: The SQL query to execute. Must be a SELECT or WITH query.
        label: Optional short label used in the output CSV filename.

    Returns:
        A dict with keys:
            - sql: the executed SQL
            - columns: list of column names
            - preview_rows: first N rows (for display)
            - row_count: total number of rows written to CSV
            - results_file: full path to the CSV file with all results
    """
    try:
        return execute_query(sql, label=label)
    except ToolError:
        raise
    except Exception as e:
        logger.exception("execute_sql failed")
        raise ToolError(f"execute_sql failed: {e}") from e

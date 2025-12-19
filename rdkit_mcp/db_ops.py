import os
import logging
import csv
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import oracledb
from mcp.server.fastmcp.exceptions import ToolError

logger = logging.getLogger(__name__)

_pool: Optional[oracledb.Connection] = None
_owner: Optional[str] = None
_results_dir: Optional[Path] = None
_first_n_columns: int = 25


def _slugify(label: str) -> str:
    import re

    label = re.sub(r"[^a-zA-Z0-9]+", "_", label).strip("_")
    return label or "query"



_table_list_from_settings = None

def init_oracle(settings: Optional[Dict[str, Any]] = None) -> None:
    """
    Initialize Oracle client and connection pool using environment variables
    and optional YAML settings.
    """
    global _pool, _owner, _results_dir, _first_n_columns

    if settings is None:
        settings = {}

    # Optional: load .env if python-dotenv is installed
    try:
        from dotenv import load_dotenv  # type: ignore
        from pathlib import Path

        project_root = Path(__file__).resolve().parent.parent
        env_path = project_root / ".env"

        if env_path.exists():
            load_dotenv(dotenv_path=env_path, override=True)
            logger.info(f"Loaded .env from {env_path}")
        else:
            load_dotenv(override=True)
            logger.info("Loaded .env using default search (no explicit .env next to project).")
    except Exception as e:
        logger.warning(f"Could not load .env file: {e}")


    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    db_dsn = os.getenv("DB_DSN")
    db_schema = os.getenv("DB_SCHEMA")
    client_lib_dir = os.getenv("ORACLE_CLIENT_LIB_DIR")

    if not db_user or not db_password or not db_dsn:
        raise RuntimeError(
            "DB_USER, DB_PASSWORD, and DB_DSN must be set in the environment (e.g. via .env)."
        )

    if client_lib_dir:
        logger.info(f"Initializing Oracle client with lib_dir={client_lib_dir}")
        oracledb.init_oracle_client(lib_dir=client_lib_dir)
    else:
        logger.info("ORACLE_CLIENT_LIB_DIR not set, using thin mode Oracle client.")

    logger.info(f"Creating Oracle connection pool for user={db_user}, dsn={db_dsn}")
    _pool = oracledb.create_pool(
        user=db_user,
        password=db_password,
        dsn=db_dsn,
        min=1,
        max=5,
        increment=1,
    )

    # Owner/schema for metadata queries
    _owner = (db_schema or db_user).upper()
    
    global _table_list_from_settings

    # Settings from YAML
    oracle_settings = settings.get("ORACLE", {}) if isinstance(settings, dict) else {}
    _table_list_from_settings = oracle_settings.get("TABLE_LIST")
    _first_n_columns = int(oracle_settings.get("FIRST_N_COLUMNS", 25))

    # Results directory: ORACLE.RESULTS_DIR > FILE_DIR > ./results
    results_dir_str = oracle_settings.get("RESULTS_DIR") or settings.get("FILE_DIR") or "./results"
    _results_dir = Path(results_dir_str).expanduser().resolve()
    _results_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Oracle MCP results directory: {_results_dir}")


def _get_connection():
    if _pool is None:
        raise ToolError("Oracle connection pool is not initialized. Call init_oracle() in run_server.py.")
    return _pool.acquire()

def list_schema_tables() -> List[str]:
    """
    Return list of table names, either from YAML (TABLE_LIST)
    or from Oracle if TABLE_LIST is not provided.
    """
    if _table_list_from_settings:
        tables = [t.upper() for t in _table_list_from_settings]
        logger.info(f"list_schema_tables: using TABLE_LIST from settings: {tables}")
        return tables 
    logger.warning("list_schema_tables: TABLE_LIST from settings is empty, falling back to ALL_TABLES query")

    # fallback → query Oracle for ALL tables in schema
    if _owner is None:
        raise ToolError("Oracle schema/owner not configured.")

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT table_name
            FROM all_tables
            WHERE owner = :owner
            ORDER BY table_name
            """,
            owner=_owner,
        )
        tables = [row[0] for row in cur]
        logger.info(f"list_schema_tables: queried ALL_TABLES from Oracle: {tables}")
        return tables

def get_table_overview(table_name: str) -> Dict[str, Any]:
    """
    Return metadata for a single table in the configured schema:
    - table_name
    - schema_name
    - table_comment
    - columns: first N columns with basic info + comments
    """
    if _owner is None:
        raise ToolError("Oracle schema/owner is not configured. Ensure DB_SCHEMA or DB_USER is set.")

    table_name_u = table_name.upper()

    with _get_connection() as conn:
        cur = conn.cursor()

        # 1) Table comment
        cur.execute(
            """
            SELECT comments
            FROM all_tab_comments
            WHERE owner = :p_owner
              AND table_name = :p_table
            """,
            p_owner=_owner,
            p_table=table_name_u,
        )
        row = cur.fetchone()
        table_comment = row[0] if row else None

        # 2) First N columns with comments
        #    Note: we inline the numeric limit to avoid any weird bind issues.
        sql_columns = f"""
            SELECT c.column_name,
                   c.data_type,
                   c.data_length,
                   c.data_precision,
                   c.data_scale,
                   c.nullable,
                   cc.comments
            FROM all_tab_columns c
            LEFT JOIN all_col_comments cc
              ON cc.owner = c.owner
             AND cc.table_name = c.table_name
             AND cc.column_name = c.column_name
            WHERE c.owner = :p_owner
              AND c.table_name = :p_table
              AND c.column_id <= {_first_n_columns}
            ORDER BY c.column_id
        """

        cur.execute(
            sql_columns,
            p_owner=_owner,
            p_table=table_name_u,
        )

        columns: List[Dict[str, Any]] = []
        for (
            col_name,
            data_type,
            data_length,
            data_precision,
            data_scale,
            nullable,
            col_comment,
        ) in cur:
            columns.append(
                {
                    "name": col_name,
                    "data_type": data_type,
                    "data_length": data_length,
                    "data_precision": data_precision,
                    "data_scale": data_scale,
                    "nullable": nullable,
                    "comment": col_comment,
                }
            )

    if not columns and table_comment is None:
        raise ToolError(f"Table {table_name_u} not found in schema {_owner}.")

    return {
        "schema_name": _owner,
        "table_name": table_name_u,
        "table_comment": table_comment,
        "columns": columns,
        "first_n_columns": _first_n_columns,
    }


def execute_query(sql: str, label: Optional[str] = None, preview_limit: int = 50) -> Dict[str, Any]:
    """
    Execute a read-only SQL query (SELECT / WITH) against the Oracle DB,
    write full results to CSV, and return a preview + metadata.
    """
    if _results_dir is None:
        raise ToolError("Results directory is not configured. Did init_oracle() run?")

    lowered = sql.strip().lower()
    # Very conservative safeguard: only allow SELECT / WITH
    if not (lowered.startswith("select") or lowered.startswith("with")):
        raise ToolError("Only SELECT/WITH queries are allowed. DML/DDL are blocked for safety.")

    with _get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute(sql)
        except Exception as e:
            logger.exception("Error executing SQL")
            raise ToolError(f"Error executing SQL: {e}") from e

        if cur.description is None:
            raise ToolError("Query did not return a result set (no columns).")

        columns = [d[0] for d in cur.description]
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        slug = _slugify(label or "query")
        out_path = _results_dir / f"{timestamp}_{slug}.csv"

        preview_rows: List[List[Any]] = []
        row_count = 0

        with out_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(columns)

            for row in cur:
                writer.writerow(row)
                row_count += 1
                if len(preview_rows) < preview_limit:
                    preview_rows.append(list(row))

    return {
        "sql": sql,
        "columns": columns,
        "preview_rows": preview_rows,
        "row_count": row_count,
        "results_file": str(out_path),
    }

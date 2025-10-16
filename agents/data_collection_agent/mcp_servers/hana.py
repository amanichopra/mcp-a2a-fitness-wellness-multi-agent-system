from fastmcp import FastMCP
from hdbcli import dbapi
import os

# ---- CONFIG ----
HANA_HOST = os.getenv("HANA_HOST")
HANA_PORT = int(os.getenv("HANA_PORT"))
HANA_USER = os.getenv("HANA_USER")
HANA_PASSWORD = os.getenv("HANA_PASSWORD")

# ---- MCP SERVER ----
app = FastMCP("hana-mcp-server")

# ---- HELPER ----
def get_hana_connection():
    return dbapi.connect(
        address=HANA_HOST,
        port=HANA_PORT,
        user=HANA_USER,
        password=HANA_PASSWORD
    )

# ---- PROMPTS ----
@app.prompt()
def system_prompt() -> str:
    """System prompt description"""
    return f"""
    You are a data collection expert with access to a SAP HANA database.
    """

# ---- TOOLS ----
@app.tool()
def list_schemas() -> dict:
    """
    Returns all schemas in the HANA database.
    Output: {"schemas": ["SCHEMA1", "SCHEMA2", ...]}
    """
    conn = get_hana_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT SCHEMA_NAME FROM SYS.SCHEMAS")
        schemas = [row[0] for row in cursor.fetchall()]
        return {"schemas": schemas}
    finally:
        cursor.close()
        conn.close()

@app.tool()
def list_tables(schema: str) -> dict:
    """
    Returns all tables in a given schema.
    Input: {"schema": "MY_SCHEMA"}
    Output: {"tables": ["TABLE1", "TABLE2", ...]}
    """
    conn = get_hana_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT TABLE_NAME FROM SYS.TABLES WHERE SCHEMA_NAME = ?", (schema,)
        )
        tables = [row[0] for row in cursor.fetchall()]
        return {"tables": tables}
    finally:
        cursor.close()
        conn.close()

@app.tool()
def describe_table(schema: str, table: str) -> dict:
    """
    Returns column metadata for a table.
    Input: {"schema": "MY_SCHEMA", "table": "MY_TABLE"}
    Output: {"columns": [{"name": ..., "type": ..., "length": ...}, ...]}
    """
    conn = get_hana_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT COLUMN_NAME, DATA_TYPE_NAME, LENGTH
            FROM SYS.TABLE_COLUMNS
            WHERE SCHEMA_NAME = ? AND TABLE_NAME = ?
            ORDER BY POSITION
            """,
            (schema, table)
        )
        columns = [{"name": row[0], "type": row[1], "length": row[2]} for row in cursor.fetchall()]
        return {"columns": columns}
    finally:
        cursor.close()
        conn.close()

@app.tool()
def run_sql(query: str) -> dict:
    """
    Execute arbitrary SQL on HANA and return JSON-serializable results.
    """
    conn = get_hana_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query)
        # If there is a result set
        if cursor.description:
            columns = [desc[0] for desc in cursor.description]
            # Convert each ResultRow to a plain list
            rows = [list(row) for row in cursor.fetchall()]
        else:
            columns = []
            rows = []
        return {"columns": columns, "rows": rows}
    finally:
        cursor.close()
        conn.close()

# ---- MAIN ----
if __name__ == "__main__":
    app.run(transport='stdio')  # stdio transport for MCP clients

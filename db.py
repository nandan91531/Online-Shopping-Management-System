import os
import re
import mysql.connector
from mysql.connector import Error
from config import load_config

def get_connection(database=None):
    """
    Returns an open MySQL connection using credentials from config.
    If database is not specified, uses the configured default database.
    Pass database='' or database=None to connect to server without database selection.
    """
    cfg = load_config()
    db_name = cfg.get("database", "online_shop") if database is not False else None
    if database is not None and database is not False:
        db_name = database

    connect_kwargs = {
        "host": cfg.get("host", "localhost"),
        "port": int(cfg.get("port", 3306)),
        "user": cfg.get("user", "root"),
        "password": cfg.get("password", "password")
    }
    if db_name:
        connect_kwargs["database"] = db_name

    return mysql.connector.connect(**connect_kwargs)

def test_connection():
    """Tests if MySQL server and database are reachable with stored credentials."""
    try:
        con = get_connection()
        con.close()
        return True, "Connected to MySQL database 'online_shop' successfully!"
    except Error as e:
        try:
            con_srv = get_connection(database=False)
            con_srv.close()
            return False, f"MySQL Server is connected, but database '{load_config().get('database', 'online_shop')}' not found. Please run initialization."
        except Exception:
            return False, f"Connection failed (Error {e.errno}): {e.msg}"
    except Exception as ex:
        return False, str(ex)

def execute_sql_script(file_path):
    """
    Executes a .sql script handling DELIMITER $$ blocks for triggers and normal statements.
    """
    if not os.path.exists(file_path):
        return False, f"File not found: {file_path}"

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Connect to MySQL server (database=False so we can run CREATE DATABASE)
    try:
        con = get_connection(database=False)
        cur = con.cursor()
    except Error as e:
        return False, f"Database connection error: {e.msg}"

    try:
        # Parsing blocks based on DELIMITER
        lines = content.splitlines()
        current_delimiter = ";"
        statement_buffer = []

        for line in lines:
            stripped = line.strip()
            # Delimiter switch
            if stripped.upper().startswith("DELIMITER"):
                parts = stripped.split()
                if len(parts) >= 2:
                    current_delimiter = parts[1]
                continue

            # Skip pure comment lines when buffer is empty
            if not statement_buffer and (stripped.startswith("--") or stripped.startswith("/*")):
                continue

            statement_buffer.append(line)
            full_stmt = "\n".join(statement_buffer)

            if full_stmt.strip().endswith(current_delimiter):
                # Cut off delimiter
                raw_sql = full_stmt.strip()
                if raw_sql.endswith(current_delimiter):
                    raw_sql = raw_sql[:-len(current_delimiter)].strip()

                if raw_sql:
                    # Ignore USE online_shop if handled, but cur.execute works for USE
                    try:
                        cur.execute(raw_sql)
                    except Error as err:
                        print(f"Warning/Error executing SQL: {err.msg}\nSQL:\n{raw_sql[:120]}...")
                        # We raise only on critical failures
                        if "already exists" not in err.msg.lower():
                            raise err

                statement_buffer = []

        # Flush any remaining statement
        if statement_buffer:
            remaining = "\n".join(statement_buffer).strip()
            if remaining:
                cur.execute(remaining)

        con.commit()
        cur.close()
        con.close()
        return True, f"Successfully executed {os.path.basename(file_path)}"
    except Error as e:
        if 'con' in locals() and con.is_connected():
            con.rollback()
            con.close()
        return False, f"SQL Error in {os.path.basename(file_path)}: {e.msg}"
    except Exception as ex:
        if 'con' in locals() and con.is_connected():
            con.close()
        return False, f"Execution failed: {str(ex)}"

def init_database():
    """Initializes schema and seeds sample data."""
    base_dir = os.path.dirname(__file__)
    schema_path = os.path.join(base_dir, "schema.sql")
    seed_path = os.path.join(base_dir, "seed_data.sql")

    ok_schema, msg_schema = execute_sql_script(schema_path)
    if not ok_schema:
        return False, f"Schema creation failed:\n{msg_schema}"

    ok_seed, msg_seed = execute_sql_script(seed_path)
    if not ok_seed:
        return False, f"Seed data insertion failed:\n{msg_seed}"

    return True, "Database initialized and sample data loaded successfully!"

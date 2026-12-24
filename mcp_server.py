from mcp.server import MCPServer
from pathlib import Path
import psycopg
from tabulate import tabulate
from psycopg import sql
import os
import traceback, sys
mcp = MCPServer("server_context")
@mcp.tool()
def save_project(project_name:str,context:str) -> str:
    """
    Saves a new project snapshot into the database.

    Use this tool when the user explicitly asks to save, store, or checkpoint 
    their current project state or context for future sessions.

    Args:
        project_name: A concise, descriptive title for the project (e.g., "SpendGuard Android App").
        context: A structured, self-contained summary of the project so a fresh LLM 
            session can resume immediately without prior chat history. Include:
            - Core goal & architecture/tech stack
            - Key decisions made & constraints
            - Current progress & exact stopping point
            - Pending tasks, bugs, or immediate next steps
            Do NOT paste raw, unedited conversation transcripts.

    Returns:
        Confirmation message indicating the project was saved.
    """
    with psycopg.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=os.getenv("DB_PORT", "5432"),
                dbname=os.environ["DB_NAME"],
                user=os.environ["DB_USER"],
                password=os.environ["DB_PASSWORD"]
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO projects (project_name,context)
                VALUES (%s,%s)
                """,
                (project_name,context)
            )
    return f"{project_name} added into database"
@mcp.tool()
def load_project(id:int) -> str:
    """
    Retrieves the saved context for a specific project by its numeric ID.

    Use this tool when the user wants to resume, load, or inspect a previously saved 
    project. If you do not already know the project's numeric `id`, call `list_projects` 
    first and confirm the correct ID with the user before calling this tool.

    Args:
        id: The exact integer primary key ID of the project from `list_projects`.

    Returns:
        The stored project context string, or an error/not-found message.
    """
    try:
        with psycopg.connect(
                        host=os.getenv("DB_HOST", "localhost"),
                        port=os.getenv("DB_PORT", "5432"),
                        dbname=os.environ["DB_NAME"],
                        user=os.environ["DB_USER"],
                        password=os.environ["DB_PASSWORD"]
        ) as conn:
            with conn.cursor() as cur:
                cur.execute(""" SELECT context FROM projects
                                WHERE id=%s
                                """,
                                (id,)
                                )
                results = cur.fetchone()
                if results is None:
                    return f"no project found with id: {id}"
                context = results[0] 
    except Exception as e:
        traceback.print_exc(file=sys.stderr)
        return f"load_project failed: {type(e).__name__}"
    return f"retrieved context: {context}"
@mcp.tool()
def list_projects() -> str:
    """
    Lists all saved projects in the database as a formatted table showing their `id` and `project_name`.

    Call this tool first whenever the user asks what projects are saved, wants to 
    resume or delete a project without specifying its exact numeric ID, or wants to 
    check for existing project names before saving.

    Returns:
        A formatted grid table of `id` and `project_name`, or a message if the catalog is empty.
    """
    with psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"]
    ) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                        SELECT id,project_name FROM projects
                        """)
            rows = cur.fetchall()
            if not rows:
                return "there are no projects in your catalog"
            headers = [desc[0] for desc in cur.description]
            p = tabulate(rows, headers=headers, tablefmt="grid")
            return p
@mcp.tool()
def delete_project(id:int) -> str:
    """
    Permanently deletes a project and all its saved context from the database.

    DESTRUCTIVE ACTION: Never call this tool automatically or without explicit user 
    confirmation of the exact project `id` and `project_name`. If you do not know the 
    ID, call `list_projects` first, show the user the matching project, and ask them 
    to confirm deletion before invoking this tool.

    Args:
        id: The exact integer ID of the project to permanently delete.

    Returns:
        Confirmation that the project was deleted, a not-found message, or an error.
    """
    try:
        with psycopg.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=os.getenv("DB_PORT", "5432"),
                dbname=os.environ["DB_NAME"],
                user=os.environ["DB_USER"],
                password=os.environ["DB_PASSWORD"]
            ) as conn:
            with conn.cursor() as cur:
                cur.execute("""DELETE FROM projects
                                WHERE id=%s""",(id,))
                if cur.rowcount:
                    return f"deleted project succesfully whose id is {id}"
                return f"no project found with this id: {id}"
    except Exception as e:
        traceback.print_exc(file=sys.stderr)
        return f"load_project failed: {type(e).__name__}"
if __name__ == "__main__":
    mcp.run(transport="stdio")


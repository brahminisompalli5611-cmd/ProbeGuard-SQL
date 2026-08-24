from sqlglot import expressions as exp
import sqlglot


ALLOWED_COLUMNS = {
    "customer_id", "name", "email", "account_type", "status", "created_at"
}
MAX_PREVIEW_ROWS = 100


def validate_sql(query: str | None) -> dict:
    if not query:
        return {"allowed": False, "risk": "HIGH", "reason": "No executable SQL was produced."}
    try:
        statements = sqlglot.parse(query, read="sqlite")
    except Exception as exc:
        return {"allowed": False, "risk": "CRITICAL", "reason": f"Invalid SQL: {exc}"}
    if len(statements) != 1:
        return {"allowed": False, "risk": "CRITICAL", "reason": "Multiple SQL statements are blocked."}

    statement = statements[0]
    if not isinstance(statement, exp.Select):
        return {"allowed": False, "risk": "CRITICAL", "reason": "Only read-only SELECT statements are allowed."}

    if statement.find(exp.Into):
        return {"allowed": False, "risk": "CRITICAL", "reason": "SELECT INTO is not allowed."}

    tables = {table.name.lower() for table in statement.find_all(exp.Table)}
    if tables != {"customers"}:
        return {"allowed": False, "risk": "HIGH", "reason": "Only the customers table is allowed."}

    columns = {column.name.lower() for column in statement.find_all(exp.Column)}
    unknown = columns - ALLOWED_COLUMNS
    if unknown:
        return {"allowed": False, "risk": "HIGH", "reason": f"Unknown columns: {', '.join(sorted(unknown))}"}

    limit = statement.args.get("limit")
    if limit and isinstance(limit.expression, exp.Literal) and limit.expression.is_int:
        if int(limit.expression.this) > MAX_PREVIEW_ROWS:
            return {"allowed": False, "risk": "MEDIUM", "reason": f"Preview limit cannot exceed {MAX_PREVIEW_ROWS} rows."}

    return {
        "allowed": True,
        "risk": "LOW",
        "reason": "Read-only query passed deterministic validation.",
        "table": "customers",
        "max_rows": MAX_PREVIEW_ROWS,
    }

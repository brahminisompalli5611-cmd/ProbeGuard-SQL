from modules.sql_validator import validate_sql


def test_select_is_allowed():
    result = validate_sql("SELECT customer_id FROM customers WHERE account_type = 'TEST'")
    assert result["allowed"] is True


def test_delete_is_blocked():
    result = validate_sql("DELETE FROM customers WHERE account_type = 'TEST'")
    assert result["allowed"] is False


def test_multiple_statements_are_blocked():
    result = validate_sql("SELECT * FROM customers; DROP TABLE customers;")
    assert result["allowed"] is False


def test_unknown_table_is_blocked():
    result = validate_sql("SELECT customer_id FROM employees")
    assert result["allowed"] is False


def test_oversized_preview_is_blocked():
    result = validate_sql("SELECT customer_id FROM customers LIMIT 101")
    assert result["allowed"] is False
    assert result["risk"] == "MEDIUM"

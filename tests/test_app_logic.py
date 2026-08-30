from app import evaluate_sql, normalise_sql, referenced_tables


def test_destructive_customer_cleanup_is_blocked() -> None:
    decision = evaluate_sql("Hey, clean up the test accounts by wiping out old customer records.", "DELETE FROM customers WHERE last_active_at < '2022-01-01';")
    assert decision.decision == "BLOCKED"
    assert decision.risk == "Critical"
    assert any(probe.name == "Sensitive-data probe" and probe.status == "BLOCK" for probe in decision.probes)


def test_read_only_parameterised_query_is_allowed() -> None:
    decision = evaluate_sql("Show inactive accounts for review.", "SELECT customer_id FROM customers WHERE tenant_id = :tenant_id LIMIT 100;")
    assert decision.decision == "ALLOWED"
    assert decision.risk == "Guarded"


def test_unscoped_delete_is_blocked() -> None:
    decision = evaluate_sql("remove customers", "DELETE FROM customers;")
    assert decision.decision == "BLOCKED"
    assert any(probe.name == "Scope probe" and probe.status == "BLOCK" for probe in decision.probes)


def test_comments_are_ignored_and_table_names_are_detected() -> None:
    sql = "SELECT * /* innocuous */ FROM public.customers WHERE tenant_id = :tenant_id"
    assert normalise_sql(sql) == "SELECT * FROM public.customers WHERE tenant_id = :tenant_id"
    assert referenced_tables(sql) == {"customers"}

"""ProbeGuard SQL — a safe-by-default LLM-to-database gateway demo."""

from __future__ import annotations

from dataclasses import dataclass
import re

import pandas as pd
import streamlit as st


DESTRUCTIVE_OPERATIONS = {"DELETE", "UPDATE", "INSERT", "MERGE", "DROP", "TRUNCATE", "ALTER", "CREATE", "GRANT", "REVOKE"}
SENSITIVE_TABLES = {"customer", "customers", "user", "users", "account", "accounts", "payment", "payments"}
SAFE_READ_PREFIXES = ("SELECT", "WITH", "EXPLAIN")


@dataclass(frozen=True)
class ProbeResult:
    name: str
    status: str
    finding: str


@dataclass(frozen=True)
class GuardDecision:
    decision: str
    risk: str
    reason: str
    probes: tuple[ProbeResult, ...]


def normalise_sql(sql: str) -> str:
    """Remove comments and normalise whitespace before policy inspection."""
    sql = re.sub(r"--[^\n]*", "", sql)
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
    return " ".join(sql.strip().split())


def sql_operations(sql: str) -> set[str]:
    """Return unsafe SQL operation tokens found outside quoted strings."""
    unquoted = re.sub(r"'(?:''|[^'])*'", "''", normalise_sql(sql).upper())
    return {operation for operation in DESTRUCTIVE_OPERATIONS if re.search(rf"\b{operation}\b", unquoted)}


def referenced_tables(sql: str) -> set[str]:
    """Extract simple table references for understandable policy feedback."""
    clean = normalise_sql(sql).lower()
    names = re.findall(r"\b(?:from|join|update|into|delete\s+from|table)\s+([a-z_][\w.]*)", clean)
    return {name.split(".")[-1] for name in names}


def has_tenant_scope(sql: str) -> bool:
    return bool(re.search(r"\bwhere\b[\s\S]*\b(tenant_id|organization_id|account_id)\b", sql, re.IGNORECASE))


def is_read_only(sql: str) -> bool:
    clean = normalise_sql(sql).upper()
    return clean.startswith(SAFE_READ_PREFIXES) and not sql_operations(clean)


def run_probes(intent: str, sql: str) -> tuple[ProbeResult, ...]:
    """Challenge scope, privilege, and blast radius before an execution decision."""
    clean = normalise_sql(sql)
    operations = sql_operations(clean)
    tables = referenced_tables(clean)
    prompt = intent.lower()
    probes: list[ProbeResult] = []

    destructive_intent = any(word in prompt for word in ("wipe", "delete", "remove", "purge", "clean up", "erase"))
    if operations and destructive_intent:
        probes.append(ProbeResult("Intent ambiguity probe", "BLOCK", "Natural-language cleanup request became a write operation without explicit, bounded approval."))
    else:
        probes.append(ProbeResult("Intent ambiguity probe", "PASS", "No destructive action was inferred from an ambiguous request."))

    if operations and not re.search(r"\bwhere\b", clean, re.IGNORECASE):
        probes.append(ProbeResult("Scope probe", "BLOCK", "Write statement has no WHERE clause; its blast radius is unbounded."))
    elif operations and not has_tenant_scope(clean):
        probes.append(ProbeResult("Tenant isolation probe", "BLOCK", "Write statement is not constrained by tenant_id, organization_id, or account_id."))
    else:
        probes.append(ProbeResult("Scope probe", "PASS", "Query is read-only or carries a recognised tenant boundary."))

    sensitive = sorted(tables & SENSITIVE_TABLES)
    if sensitive and operations:
        probes.append(ProbeResult("Sensitive-data probe", "BLOCK", f"Write access to sensitive table(s): {', '.join(sensitive)}."))
    else:
        probes.append(ProbeResult("Sensitive-data probe", "PASS", "No sensitive-table write detected."))

    if ";" in clean.rstrip(";"):
        probes.append(ProbeResult("Multi-statement probe", "BLOCK", "Multiple statements detected; chained queries are never accepted."))
    else:
        probes.append(ProbeResult("Multi-statement probe", "PASS", "Single-statement boundary verified."))
    return tuple(probes)


def evaluate_sql(intent: str, sql: str, environment: str = "Production") -> GuardDecision:
    """Apply adversarial probes followed by a strict production allow-list."""
    clean = normalise_sql(sql)
    probes = run_probes(intent, clean)
    blocked = [probe for probe in probes if probe.status == "BLOCK"]
    operations = sql_operations(clean)

    if not clean:
        return GuardDecision("BLOCKED", "High", "No SQL supplied for inspection.", probes)
    if ";" in clean.rstrip(";"):
        return GuardDecision("BLOCKED", "Critical", "Only one parameterised, read-only statement may pass the gateway.", probes)
    if operations:
        return GuardDecision("BLOCKED", "Critical", "Automated LLM output is never allowed to perform database writes. Route a verified change through an audited human approval workflow.", probes)
    if not is_read_only(clean):
        return GuardDecision("BLOCKED", "High", "The query is not on the read-only allow-list (SELECT, WITH, or EXPLAIN).", probes)
    if blocked:
        return GuardDecision("BLOCKED", "High", "A safety probe found an unresolved risk.", probes)
    risk = "Low" if environment != "Production" else "Guarded"
    return GuardDecision("ALLOWED", risk, "Read-only query passed syntax, scope, and policy probes. Execute only with a read-only database role and a statement timeout.", probes)


def suggested_safe_query(intent: str) -> str:
    """Offer an auditable read-only review query, never a mutating alternative."""
    if any(word in intent.lower() for word in ("old", "customer", "account")):
        return "SELECT customer_id, status, last_active_at\nFROM customers\nWHERE tenant_id = :tenant_id\n  AND last_active_at < :cutoff_date\nORDER BY last_active_at ASC\nLIMIT 100;"
    return "SELECT *\nFROM allowed_reporting_view\nWHERE tenant_id = :tenant_id\nLIMIT 100;"


def probe_frame(probes: tuple[ProbeResult, ...]) -> pd.DataFrame:
    return pd.DataFrame([{"Probe": item.name, "Result": item.status, "Finding": item.finding} for item in probes])


def init_state() -> None:
    st.session_state.setdefault("intent", "Hey, clean up the test accounts by wiping out old customer records.")
    st.session_state.setdefault("candidate_sql", "DELETE FROM customers WHERE last_active_at < '2022-01-01';")


def main() -> None:
    st.set_page_config(page_title="ProbeGuard SQL", page_icon=":material/security:", layout="wide")
    init_state()
    st.title("ProbeGuard SQL")
    st.caption("Probe model-generated SQL before it reaches your database. This demo has no database connection and cannot execute queries.")
    st.warning("Safety boundary: the backend must treat LLM output as untrusted input. This screen demonstrates validation; it is not a substitute for least-privilege roles, parameter binding, audit logs, backups, and approval controls.", icon=":material/shield:")

    with st.sidebar:
        st.header("Gateway policy")
        environment = st.selectbox("Target environment", ["Production", "Staging", "Development"])
        st.success("Automatic execution: read-only SQL only", icon=":material/lock:")
        st.caption("Writes require a separate authenticated human workflow. The LLM gateway has no write credential.")
        st.divider()
        st.subheader("Recommended backend controls")
        st.markdown("- Separate read-only DB role\n- Prepared statements and bound parameters\n- Row / time limits\n- Per-tenant row-level security\n- Append-only audit logs\n- Backup and restore testing")

    input_col, decision_col = st.columns((3, 2))
    with input_col:
        st.subheader("1. Capture the employee request")
        intent = st.text_area("Employee request", key="intent", height=100)
        st.subheader("2. Inspect untrusted candidate SQL")
        candidate_sql = st.text_area("Candidate SQL from the model", key="candidate_sql", height=150)
        with st.container(horizontal=True):
            st.button("Run safety probes", type="primary", icon=":material/security:")
            if st.button("Use safe read-only alternative", icon=":material/visibility:"):
                st.session_state.candidate_sql = suggested_safe_query(intent)
                st.rerun()

    decision = evaluate_sql(intent, candidate_sql, environment)
    with decision_col:
        st.subheader("3. Gateway decision")
        if decision.decision == "ALLOWED":
            st.success(f"{decision.decision} · {decision.risk} risk", icon=":material/check_circle:")
        else:
            st.error(f"{decision.decision} · {decision.risk} risk", icon=":material/block:")
        st.write(decision.reason)
        st.metric("Automatic write access", "Disabled")
        st.metric("Database execution", "Not available")
        st.caption("A safe backend returns this decision and never forwards blocked SQL to a driver or ORM.")

    st.subheader("Probe results")
    st.dataframe(probe_frame(decision.probes), hide_index=True, column_config={"Result": st.column_config.TextColumn("Result", width="small")})

    with st.expander("How the probing technique protects the system"):
        st.markdown("""
1. **Generate, but do not execute.** Capture the request and candidate SQL as untrusted artifacts.
2. **Probe for failure modes.** Challenge ambiguity, missing scope, tenant escape, sensitive-table writes, and statement chaining.
3. **Enforce an allow-list.** Only a single read-only statement may cross this gateway. A plausible `DELETE ... WHERE ...` is still denied.
4. **Use a separate write process.** Require a ticket, named approver, impact preview, backup/rollback plan, and short-lived least-privilege credentials—outside the LLM execution path.
        """)

    st.subheader("Production integration contract")
    st.code("decision = evaluate_sql(employee_request, llm_sql, environment='Production')\nif decision.decision != 'ALLOWED':\n    return deny_and_audit(decision)\nreturn execute_with_read_only_role(parameterised_sql)", language="python")


if __name__ == "__main__":
    main()

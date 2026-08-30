# ProbeGuard SQL

ProbeGuard SQL is a Streamlit demonstration of a safe LLM-to-database gateway. It prevents a natural-language request such as "wipe out old customer records" from becoming automatically executed `DELETE` SQL.

## Probing approach

The app treats model output as untrusted and challenges it with adversarial probes for intent ambiguity, missing scope, tenant escape, sensitive-table writes, and statement chaining. The execution policy is an allow-list: only one read-only `SELECT`, `WITH`, or `EXPLAIN` statement can pass.

Every write operation is blocked. Production systems should run this gateway with a separate read-only database role and route legitimate mutations to a named, audited human approval workflow with impact preview and rollback planning.

This application is deliberately a simulation: it has **no database credentials, connection, or execute function**.

## Run locally

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
pytest -q
```

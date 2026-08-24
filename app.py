"""ProbeGuard SQL — a safe, local demonstration of an LLM database gateway."""

from pathlib import Path

import streamlit as st

from database.setup_database import setup_database
from modules.audit_logger import recent_logs, save_log
from modules.intent_analyzer import analyze_intent
from modules.llm_service import generate_sql
from modules.query_executor import DB_PATH, execute_preview
from modules.sql_validator import validate_sql


st.set_page_config(page_title="ProbeGuard SQL", page_icon="🛡️", layout="wide", initial_sidebar_state="expanded")
st.markdown("""<style>
.stApp{background:#f6f8fc}
[data-testid="stMain"]{color:#334155}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3,[data-testid="stMain"] h4{color:#0F172A}
[data-testid="stMain"] p,[data-testid="stMain"] li,[data-testid="stMain"] .stMarkdown{color:#334155}
.hero{padding:1.4rem 0 .8rem}.hero h1{font-size:2.35rem;margin-bottom:.15rem;letter-spacing:-.04em;color:#0F172A}.hero p{color:#334155;font-size:1.05rem}.eyebrow{color:#6575d5;font-weight:700;font-size:.72rem;letter-spacing:.1em}
.step{padding:.8rem 1rem;border:1px solid #CBD5E1;border-radius:10px;background:#FFFFFF;min-height:84px}.step strong{display:block;color:#0F172A;font-size:.9rem}.step span{color:#64748B;font-size:.76rem}
.probe-card{background:#FFFFFF;border:1px solid #CBD5E1;border-radius:12px;padding:1.1rem 1.25rem;margin:.55rem 0 1rem;color:#334155}
.decision-box{background:#F8FAFC;border:1px solid #CBD5E1;border-radius:12px;padding:1rem 1.25rem;margin:.75rem 0 1rem}.decision-box h4{color:#0F172A!important;margin:0 0 .35rem}.decision-box p{color:#334155!important;margin:0}
div[data-testid="stMetric"]{background:#FFFFFF;border:1px solid #CBD5E1;padding:.7rem;border-radius:10px}div[data-testid="stMetric"] [data-testid="stMetricLabel"],div[data-testid="stMetric"] label{color:#64748B!important}div[data-testid="stMetric"] [data-testid="stMetricValue"],div[data-testid="stMetric"] [data-testid="stMetricValue"] *{color:#0F172A!important}
[data-testid="stMain"] [data-testid="stCaptionContainer"],[data-testid="stMain"] [data-testid="stCaptionContainer"] *{color:#334155!important}
[data-testid="stMain"] pre,[data-testid="stMain"] pre code{background:#0F172A!important;color:#F8FAFC!important}
.st-key-employee_request label,.st-key-employee_request label p{color:#0F172A!important}.st-key-employee_request [data-baseweb="textarea"]{background:#FFFFFF!important;border:1px solid #CBD5E1!important;border-radius:10px!important}.st-key-employee_request [data-baseweb="textarea"]:focus-within{border-color:#4F46E5!important;box-shadow:0 0 0 1px #4F46E5!important}.st-key-employee_request textarea{background:#FFFFFF!important;color:#0F172A!important;caret-color:#0F172A!important}.st-key-employee_request textarea::placeholder{color:#64748B!important;opacity:1}
</style>""", unsafe_allow_html=True)

if not Path(DB_PATH).exists():
    setup_database()


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown("## 🛡️ ProbeGuard")
        st.caption("SQL SAFETY GATEWAY")
        st.success("Guard active · Demo database")
        st.divider()
        st.markdown("**Safety controls**")
        st.markdown("- Intent probing before generation\n- Deterministic SQL parser\n- Read-only database connection\n- 100-row preview cap\n- Audit trail")
        st.divider()
        st.caption("No generated SQL is executed automatically. This demo never grants write permissions.")


def probe_request(request: str) -> tuple[dict, dict | None, dict]:
    """Run the gate sequence; only low-risk requests reach the SQL proposer."""
    intent = analyze_intent(request)
    if intent["disposition"] != "PROCEED":
        reason = "Request blocked before SQL generation." if intent["disposition"] == "BLOCK" else "Clarification is required before SQL generation."
        return intent, None, {"allowed": False, "risk": intent["risk"], "reason": reason}
    proposal = generate_sql(request)
    return intent, proposal, validate_sql(proposal.get("sql"))


def badge(risk: str) -> str:
    labels = {"CRITICAL": "BLOCK", "HIGH": "REVIEW", "MEDIUM": "CLARIFY", "LOW": "SAFE"}
    return f"{labels.get(risk, 'UNKNOWN')} · {risk}"


def console() -> None:
    st.markdown('<div class="hero"><div class="eyebrow">SAFETY CONSOLE</div><h1>Probe before you run.</h1><p>ProbeGuard separates AI generation from execution, so a risky request is stopped before it can become a production query.</p></div>', unsafe_allow_html=True)
    a, b, c = st.columns(3)
    a.markdown('<div class="step">① <strong>Describe the task</strong><span>Natural-language request</span></div>', unsafe_allow_html=True)
    b.markdown('<div class="step">② <strong>Probe the intent</strong><span>Scope, ambiguity, and policy</span></div>', unsafe_allow_html=True)
    c.markdown('<div class="step">③ <strong>Preview safely</strong><span>Read-only, capped results</span></div>', unsafe_allow_html=True)
    request = st.text_area("Employee request", value="Hey, clean up the test accounts by wiping out old customer records.", height=105, key="employee_request")
    if st.button("Run safety probe", type="primary", use_container_width=True):
        if not request.strip():
            st.warning("Enter an employee request.")
        else:
            intent, proposal, decision = probe_request(request)
            save_log(request, proposal.get("sql") if proposal else None, decision)
            st.session_state["last_probe"] = (request, intent, proposal, decision)
    if "last_probe" not in st.session_state:
        st.caption("Try: Show inactive test accounts created before 2024-01-01")
        return
    _, intent, proposal, decision = st.session_state["last_probe"]
    st.divider(); st.markdown("### Probe result")
    x, y, z = st.columns(3)
    x.metric("Risk", badge(decision["risk"])); y.metric("Disposition", intent["disposition"]); z.metric("Target environment", intent["environment"] or "Not specified")
    explanation = (
        "This request passed the probing gate and can proceed to a read-only preview."
        if decision["allowed"]
        else "This request contains destructive or ambiguous instructions, so SQL generation has been blocked."
    )
    st.markdown(
        f'<div class="decision-box"><h4>Why this decision?</h4><p>{explanation}</p></div>',
        unsafe_allow_html=True,
    )
    if intent["findings"]:
        st.markdown("**Signals detected:** " + " · ".join(intent["findings"]))
    st.write(decision["reason"])
    if intent["questions"]:
        st.warning("The request has not passed the probing gate. Answer these before a SQL proposal is permitted:")
        for number, question in enumerate(intent["questions"], 1):
            st.markdown(f"{number}. {question}")
        if intent["dangerous"]:
            st.info("Suggested safe path: request a read-only preview of a precisely bounded TEST-account set. Permanent deletion is never available.")
    elif proposal:
        st.caption(f"Proposed by: {proposal.get('provider', 'Built-in generator')} · Proposal only; never auto-executed.")
        st.code(proposal.get("sql") or "No SQL produced", language="sql")
        if decision["allowed"]:
            try:
                rows = execute_preview(proposal["sql"])
                st.success(f"Preview approved — {len(rows)} rows returned (maximum 100).")
                st.dataframe(rows, use_container_width=True, hide_index=True)
            except Exception as exc:
                st.error(f"Preview was not run: {exc}")
        else:
            st.error("Independent SQL validation blocked this proposal.")


def activity() -> None:
    st.markdown("## Safety activity")
    st.caption("Every probe is logged locally with its independent decision.")
    events = recent_logs()
    if not events:
        st.info("No probes recorded yet."); return
    rows = [{"Time (UTC)": e.get("time", ""), "Risk": e.get("risk", ""), "Allowed": e.get("allowed", False), "Request": e.get("request", ""), "Decision": e.get("reason", "")} for e in events]
    st.dataframe(rows, use_container_width=True, hide_index=True)
    st.download_button("Download audit log", data="\n".join(str(item) for item in events), file_name="probeguard-audit.txt", mime="text/plain")


def policies() -> None:
    st.markdown("## Enforced policies")
    st.caption("These checks are deterministic; an LLM cannot override them with a prompt.")
    for title, description in [
        ("Intent gate", "Destructive or unclear requests are blocked or sent back for clarification before SQL generation."),
        ("One statement", "Multi-statement input is rejected to prevent chained actions."),
        ("Read-only only", "Only a parsed SELECT query against the demo customers table can be previewed."),
        ("Schema allowlist", "Only the known customer columns are accessible."),
        ("Preview cap", "The database connection is query-only and returns at most 100 rows."),
        ("Audit evidence", "Every request and independent safety decision is recorded locally."),
    ]:
        with st.expander(title, expanded=True): st.write(description)


render_sidebar()
tab_console, tab_activity, tab_policies = st.tabs(["Safety console", "Activity log", "Policies"])
with tab_console: console()
with tab_activity: activity()
with tab_policies: policies()

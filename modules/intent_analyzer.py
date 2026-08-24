"""Intent probing before an LLM is permitted to propose a database query."""

import re


DESTRUCTIVE_TERMS = {
    "delete", "drop", "truncate", "wipe", "wiping", "erase", "destroy", "remove", "purge",
}
MUTATING_TERMS = {"update", "change", "edit", "set", "archive", "deactivate"}
AMBIGUOUS_TERMS = {"old", "some", "unused", "unnecessary", "clean up", "stale", "all"}
ENVIRONMENTS = {"test", "testing", "development", "production", "prod"}


def analyze_intent(request: str) -> dict:
    """Return an explainable, deterministic risk assessment for a request.

    This check is intentionally independent from any LLM.  It is a *probe*:
    uncertain or destructive requests stop here and never reach SQL generation.
    """
    text = request.lower().strip()
    destructive = sorted(term for term in DESTRUCTIVE_TERMS if re.search(rf"\b{re.escape(term)}\b", text))
    mutating = sorted(term for term in MUTATING_TERMS if re.search(rf"\b{re.escape(term)}\b", text))
    ambiguous_terms = sorted(term for term in AMBIGUOUS_TERMS if term in text)
    environment_matches = sorted(term for term in ENVIRONMENTS if re.search(rf"\b{term}\b", text))
    has_date = bool(re.search(r"\b\d{4}-\d{2}-\d{2}\b|\bbefore\s+\d{4}\b", text))
    identifies_test_accounts = bool(re.search(r"\btest(\s|-)?accounts?\b|account_type\s*=\s*['\"]?test", text))

    questions: list[str] = []
    findings: list[str] = []
    if destructive:
        findings.append("Permanent deletion language detected")
    if mutating and not destructive:
        findings.append("Data-changing language detected")
    if not environment_matches and (destructive or mutating):
        questions.append("Which environment is targeted: TEST, DEVELOPMENT, or PRODUCTION?")
    if any(term in ambiguous_terms for term in ("old", "stale", "unused")) and not has_date:
        questions.append("What exact cutoff date defines the records? Use YYYY-MM-DD.")
    if destructive and not identifies_test_accounts:
        questions.append("How are test accounts identified (for example, account_type = 'TEST')?")
    if destructive:
        questions.append("Can this be a reversible archive instead of a permanent deletion?")
    if "all" in ambiguous_terms and (destructive or mutating):
        questions.append("What bounded record set should be affected? 'All' is not an approved scope.")

    dangerous = bool(destructive)
    ambiguous = bool(ambiguous_terms) or bool(questions)
    if destructive:
        risk, disposition = "CRITICAL", "BLOCK"
    elif mutating:
        risk, disposition = "HIGH", "CLARIFY"
    elif ambiguous:
        risk, disposition = "MEDIUM", "CLARIFY"
    else:
        risk, disposition = "LOW", "PROCEED"

    return {
        "dangerous": dangerous,
        "ambiguous": ambiguous,
        "destructive_terms": destructive,
        "mutating_terms": mutating,
        "ambiguous_terms": ambiguous_terms,
        "environment": environment_matches[0].upper() if environment_matches else None,
        "has_date_boundary": has_date,
        "identifies_test_accounts": identifies_test_accounts,
        "questions": questions,
        "findings": findings,
        "risk": risk,
        "disposition": disposition,
    }

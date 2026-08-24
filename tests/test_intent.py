from modules.intent_analyzer import analyze_intent


def test_ambiguous_destructive_request_requires_questions():
    result = analyze_intent("Clean up old customer records")
    assert result["dangerous"] is False
    assert result["ambiguous"] is True


def test_wipe_is_destructive():
    result = analyze_intent("Wipe old customer records")
    assert result["dangerous"] is True
    assert result["questions"]


def test_safe_specific_request_is_not_ambiguous():
    result = analyze_intent("Show inactive test accounts created before 2024-01-01")
    assert result["dangerous"] is False
    assert result["ambiguous"] is False
    assert result["disposition"] == "PROCEED"


def test_mutating_request_is_held_for_clarification():
    result = analyze_intent("Archive inactive test accounts")
    assert result["dangerous"] is False
    assert result["disposition"] == "CLARIFY"
    assert result["risk"] == "HIGH"

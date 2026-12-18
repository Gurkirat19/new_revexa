from app.agent.risk import build_verdict, calculate_risk


def test_blockers_do_not_merge():
    v = build_verdict({"level": "LOW"}, [{"severity": "High"}])
    assert v["key"] == "do_not_merge"
    assert v["counts"]["high"] == 1


def test_medium_requests_changes():
    v = build_verdict({"level": "LOW"}, [{"severity": "Medium"}, {"severity": "Low"}])
    assert v["key"] == "request_changes"


def test_high_risk_without_findings_requests_changes():
    assert build_verdict({"level": "HIGH"}, [])["key"] == "request_changes"


def test_low_only_merges_with_comments():
    assert build_verdict({"level": "LOW"}, [{"severity": "Low"}])["key"] == "merge_with_comments"


def test_clean_is_ready():
    v = build_verdict({"level": "LOW"}, [])
    assert v["key"] == "ready"
    assert v["counts"] == {"critical": 0, "high": 0, "medium": 0, "low": 0}


def test_risk_reasons_for_sensitive_files():
    risk = calculate_risk([{"filename": "backend/auth.py", "additions": 150, "deletions": 0}])
    assert risk["level"] in {"MEDIUM", "HIGH"}
    assert risk["reasons"]

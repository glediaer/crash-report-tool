import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from crash_report import normalize, render


def test_sort_by_users_desc():
    issues = normalize([
        {"title": "작은 이슈", "users": 10, "events": 99},
        {"title": "큰 이슈", "users": 100, "events": 1},
    ])
    assert issues[0]["title"] == "큰 이슈"


def test_aliases_and_render():
    issues = normalize([
        {"issue": "결제 NPE", "affected_users": "412", "event_count": 980, "app_version": "2.4.1"},
    ])
    report = render(issues, "7일", 99.21, 99.48)
    assert "P0" in report
    assert "412명" in report
    assert "99.21%" in report

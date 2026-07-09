import json
from pathlib import Path

REPORT_PATH = Path("/app/report.json")

# Ground truth, computed independently from the fixed access.log shipped
# with this task (6 lines: 3x /index.html, 2x /about.html, 1x /api/login;
# 3 distinct client IPs: 192.168.0.1, 192.168.0.2, 10.0.0.5).
EXPECTED_TOTAL_REQUESTS = 6
EXPECTED_UNIQUE_IPS = 3
EXPECTED_TOP_PATH = "/index.html"


def test_criterion_1_report_exists_and_is_valid_json():
    """instruction.md: /app/report.json exists and is valid JSON."""
    assert REPORT_PATH.exists(), "no /app/report.json found"
    assert REPORT_PATH.stat().st_size > 0, "/app/report.json is empty"
    with open(REPORT_PATH) as f:
        json.load(f)


def test_criterion_2_report_has_exactly_the_required_keys_and_types():
    """instruction.md: exactly total_requests (int), unique_ips (int),
    top_path (str) — no missing or extra keys."""
    with open(REPORT_PATH) as f:
        report = json.load(f)

    assert set(report.keys()) == {"total_requests", "unique_ips", "top_path"}
    assert isinstance(report["total_requests"], int)
    assert isinstance(report["unique_ips"], int)
    assert isinstance(report["top_path"], str)


def test_criterion_3_report_values_match_ground_truth():
    """instruction.md: total_requests, unique_ips, and top_path match the
    true values computed from /app/data/access.log."""
    with open(REPORT_PATH) as f:
        report = json.load(f)

    assert report["total_requests"] == EXPECTED_TOTAL_REQUESTS
    assert report["unique_ips"] == EXPECTED_UNIQUE_IPS
    assert report["top_path"] == EXPECTED_TOP_PATH
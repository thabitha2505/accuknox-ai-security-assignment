import sys
from pathlib import Path

import pytest

Q2_DIR = Path(__file__).resolve().parents[1] / "q2_student_scores"
sys.path.insert(0, str(Q2_DIR))

import mock_api
import scores

GOOD = {
    "students": [
        {"id": 1, "name": "Asha", "score": 90},
        {"id": 2, "name": "Rahul", "score": 70},
        {"id": 3, "name": "Priya", "score": 80},
    ]
}


def test_parse_valid_records():
    students, skipped = scores.parse_students(GOOD)
    assert len(students) == 3
    assert skipped == 0


def test_parse_skips_bad_and_duplicate_records():
    payload = {
        "students": [
            *GOOD["students"],
            {"id": 4, "name": "Too High", "score": 150},  
            {"id": 5, "name": "Negative", "score": -5},  
            {"id": 6, "name": "   ", "score": 50},  
            {"id": 7, "name": "No Score"},  
            {"id": 1, "name": "Asha again", "score": 60},  
        ]
    }
    students, skipped = scores.parse_students(payload)
    assert len(students) == 3
    assert skipped == 5


def test_parse_rejects_wrong_shape():
    with pytest.raises(TypeError):
        scores.parse_students({"data": []})


def test_summary_average_high_low():
    students, _ = scores.parse_students(GOOD)
    summary = scores.summarise(students)
    assert summary.average == 80
    assert summary.highest.name == "Asha"
    assert summary.lowest.name == "Rahul"


def test_summary_empty_raises():
    with pytest.raises(ValueError):
        scores.summarise([])


def test_chart_is_written(tmp_path):
    students, _ = scores.parse_students(GOOD)
    out = scores.plot_scores(students, scores.summarise(students), tmp_path / "c.png")
    assert out.exists()
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_mock_api_serves_scores():
    client = mock_api.app.test_client()
    resp = client.get("/api/scores")
    assert resp.status_code == 200
    students, skipped = scores.parse_students(resp.get_json())
    assert len(students) == 10
    assert skipped == 0


def test_cli_with_file(tmp_path, capsys):
    out = tmp_path / "chart.png"
    code = scores.main(["--file", str(Q2_DIR / "sample_scores.json"), "--out", str(out)])
    assert code == 0
    assert out.exists()
    assert "Average score     : 77.6" in capsys.readouterr().out
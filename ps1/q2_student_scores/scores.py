from __future__ import annotations

import argparse
import json
import logging
import statistics
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  
import matplotlib.pyplot as plt
import requests
from pydantic import BaseModel, Field, ValidationError, field_validator

DEFAULT_URL = "http://127.0.0.1:5000/api/scores"
DEFAULT_CHART = Path(__file__).with_name("scores_chart.png")
REQUEST_TIMEOUT = 10  

log = logging.getLogger("scores")

class Student(BaseModel):
    id: int
    name: str
    score: float = Field(ge=0, le=100)  

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name is empty")
        return v[:50]


@dataclass
class Summary:
    count: int
    average: float
    highest: Student
    lowest: Student


def fetch_from_api(url: str, session: requests.Session | None = None) -> dict:
    session = session or requests.Session()
    resp = session.get(url, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def load_from_file(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_students(payload: dict) -> tuple[list[Student], int]:
    """Validate every record. Invalid or duplicate records are skipped and logged."""
    records = payload.get("students") if isinstance(payload, dict) else None
    if not isinstance(records, list):
        raise TypeError("unexpected response: 'students' list missing")

    students: list[Student] = []
    seen_ids: set[int] = set()
    skipped = 0
    for rec in records:
        try:
            student = Student.model_validate(rec)
        except ValidationError as exc:
            skipped += 1
            log.warning("skipping invalid record %r: %s", rec, exc.errors()[0]["msg"])
            continue
        if student.id in seen_ids:
            skipped += 1
            log.warning("skipping duplicate id %s", student.id)
            continue
        seen_ids.add(student.id)
        students.append(student)
    return students, skipped

def summarise(students: list[Student]) -> Summary:
    if not students:
        raise ValueError("no valid student records to analyse")
    return Summary(
        count=len(students),
        average=round(statistics.mean(s.score for s in students), 2),
        highest=max(students, key=lambda s: s.score),
        lowest=min(students, key=lambda s: s.score),
    )


BAR_COLOR = "#257de0"
TEXT = "#191919"
TEXT_MUTED = "#666666"
GRID = "#e5e5e5"


def plot_scores(students: list[Student], summary: Summary, out: Path) -> Path:
    ordered = sorted(students, key=lambda s: s.score, reverse=True)
    names = [s.name for s in ordered]
    scores = [s.score for s in ordered]

    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=150)
    bars = ax.bar(names, scores, color=BAR_COLOR, width=0.6, zorder=2)

    labels = ax.bar_label(
        bars, labels=[f"{v:g}" for v in scores], padding=3, fontsize=9, color=TEXT
    )
    for label in labels:  
        label.set_bbox({"facecolor": "white", "edgecolor": "none", "pad": 3})
        label.set_zorder(4)

    ax.axhline(summary.average, color=TEXT, linestyle="--", linewidth=1.2, zorder=3)
    ax.text(
        len(names) - 0.5,
        summary.average + 1.5,
        f"Class average: {summary.average:g}",
        ha="right",
        va="bottom",
        fontsize=10,
        color=TEXT,
        fontweight="bold",
    )

    ax.set_title(
        "Student test scores",
        loc="left",
        fontsize=14,
        color=TEXT,
        fontweight="bold",
        pad=14,
    )
    ax.set_ylabel("Score (out of 100)", color=TEXT_MUTED)
    ax.set_ylim(0, 105)
    ax.tick_params(colors=TEXT_MUTED)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)

    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyse and chart student scores.")
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--url", default=DEFAULT_URL, help="API endpoint")
    src.add_argument("--file", type=Path, help="read a local JSON file instead of the API")
    parser.add_argument("--out", type=Path, default=DEFAULT_CHART, help="chart PNG path")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    try:
        payload = load_from_file(args.file) if args.file else fetch_from_api(args.url)
        students, skipped = parse_students(payload)
        summary = summarise(students)
    except requests.ConnectionError:
        log.error("API not reachable at %s - start mock_api.py or use --file", args.url)
        return 1
    except (requests.RequestException, OSError, ValueError, TypeError) as exc:
        log.error("could not load scores: %s", exc)
        return 1

    print(f"Students analysed : {summary.count} (skipped {skipped})")
    print(f"Average score     : {summary.average}")
    print(f"Highest           : {summary.highest.name} ({summary.highest.score:g})")
    print(f"Lowest            : {summary.lowest.name} ({summary.lowest.score:g})")

    chart = plot_scores(students, summary, args.out)
    print(f"Chart saved to    : {chart}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
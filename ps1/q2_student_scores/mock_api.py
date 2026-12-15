import json
from pathlib import Path

from flask import Flask, jsonify

DATA_FILE = Path(__file__).with_name("sample_scores.json")

app = Flask(__name__)


@app.get("/api/scores")
def get_scores():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return jsonify(data)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
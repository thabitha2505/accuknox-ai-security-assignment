# AccuKnox – AI Security Engineer Trainee Assignment

**Candidate:** Thabitha P
**Resume:** [link](https://drive.google.com/file/d/1HdO-9zPT89qX4yT0VXU_3gdy4xBZlhTr/view?usp=sharing)

| Part | What | Where |
|---|---|---|
| PS1 Q1 | Books API → SQLite → display | [`ps1/q1_books_api`](ps1/q1_books_api) |
| PS1 Q2 | Student scores API → average → bar chart | [`ps1/q2_student_scores`](ps1/q2_student_scores) |
| PS1 Q3 | CSV → SQLite import | [`ps1/q3_csv_import`](ps1/q3_csv_import) |
| PS1 Q4 | Most complex Python code | [SmartTransit AI](https://github.com/thabitha2505/AI-Driven-Public-Transport-Optimization-System) |
| PS1 Q5 | Most complex database code | [`ps1/q5_database_sample`](ps1/q5_database_sample) |
| PS2 | LLM chatbot architecture and vector databases | [`ps2`](ps2) |
| PS3 | Project I'm proud of | [CodeGuard](https://github.com/thabitha2505/Codeguard_Security_Pipeline/tree/main) – see [`ps3`](ps3) |

---

## Setup

Requires **Python 3.10+**.

```bash
git clone https://github.com/thabitha2505/<REPO_NAME>.git
cd <REPO_NAME>
python -m venv venv
venv\Scripts\activate            # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```

Run every command below from the repo root.

---

## PS1 Q1 – Books API → SQLite

```bash
python ps1/q1_books_api/books.py --query "python programming" --limit 20
python ps1/q1_books_api/books.py --show-only
```

Fetches books from the [Open Library Search API](https://openlibrary.org/dev/docs/api/search),
stores title, author and publication year in `books.db`, and prints them as a table.

- Requests have a 10 s timeout and retry 3 times with backoff on 429/5xx errors.
- Each record is validated (pydantic) before it is saved; bad records are skipped and logged.
- `UNIQUE(title, author)` + `INSERT OR IGNORE` make re-runs safe – no duplicates.

<img width="857" height="382" alt="fetched_data" src="https://github.com/user-attachments/assets/971fbfa0-e3ed-41d0-b8b2-77c6b4d53f1b" />


## PS1 Q2 – Student scores → average → bar chart

```bash
python ps1/q2_student_scores/mock_api.py      # terminal 1: starts the API
python ps1/q2_student_scores/scores.py        # terminal 2: fetch, analyse, plot

python ps1/q2_student_scores/scores.py --file ps1/q2_student_scores/sample_scores.json   # no server needed
```

Prints the count, average, highest and lowest score, and saves the chart:

![Student scores chart](ps1/q2_student_scores/scores_chart.png)

- Scores must be 0–100; blank names, missing scores and duplicate IDs are skipped.
- The mock API binds to `127.0.0.1` with debug mode off.

## PS1 Q3 – CSV → SQLite

```bash
python ps1/q3_csv_import/import_users.py ps1/q3_csv_import/users.csv
python ps1/q3_csv_import/import_users.py ps1/q3_csv_import/users.csv --dry-run
```

Imports `name, email` rows into `users.db` and prints a report with the line number
and reason for every skipped row. The sample CSV has bad rows on purpose
(invalid email, blank name, duplicate email in different case, a formula cell).

- Emails are trimmed, lower-cased, format-checked and `UNIQUE`.
- All inserts run in one transaction.
- Handles Excel's BOM, header case differences, and quoted commas.

<img width="859" height="185" alt="student_validation" src="https://github.com/user-attachments/assets/7d48080f-bc49-4c5e-b4a4-c626885c2781" />


## PS1 Q4 – Most complex Python code

**[SmartTransit AI](https://github.com/thabitha2505/AI-Driven-Public-Transport-Optimization-System)** –
an LSTM forecasts hourly passenger demand per route, and a Deep Q-Network agent
uses that forecast to decide bus frequency. Served through a Streamlit app.

## PS1 Q5 – Most complex database code

```bash
python ps1/q5_database_sample/run_demo.py
```

An online-store schema with constraints, indexes, a view, 7 reporting queries and a
transactional order flow. Details in [its README](ps1/q5_database_sample/README.md).
My production database work (PostgreSQL + TypeORM) is client code under NDA, so this
sample shows the same patterns with fake data.

<img width="913" height="689" alt="database_output" src="https://github.com/user-attachments/assets/db70e521-4156-4b14-aab4-d595172f440a" />

---

## Tests and checks

```bash
pytest -q ps1/tests                 # 44 tests, no network needed
ruff check .                        # lint, including security rules (S)
bandit -r ps1 -x ps1/tests          # security scan
```

---

## Security choices

The role is AI Security, so I treated every input as untrusted:

| Risk | Where | How it's handled |
|---|---|---|
| SQL injection | Q1, Q3, Q5 | Parameterized `?` queries everywhere; tests store `'); DROP TABLE ...` as plain text |
| CSV / formula injection | Q3 | Names starting with `= + - @` are rejected, so the data is safe to open in Excel later |
| Bad or malicious API data | Q1, Q2 | Every record is validated against a schema before use |
| Hanging or failing APIs | Q1, Q2 | Timeouts, retries with backoff, clean error messages instead of crashes |
| Oversized input | Q1, Q3 | Query length and fetch limit capped; CSV files over 10 MB refused |
| Exposed dev server | Q2 | Flask bound to localhost, debug console off |
| Partial writes | Q1, Q3, Q5 | Inserts run in a single transaction |

---

## Assumptions

- **Q1:** No API was given, so I used Open Library (public, no key). Author and year come
  from `author_name` and `first_publish_year`; up to 3 authors are joined.
- **Q2:** No API was given, so I built a small Flask mock API. Each student has one score;
  "average" means the class average across all students.
- **Q3:** The CSV has a header row with `name` and `email`. Email is the unique key;
  existing users are skipped, not updated.
- **Q5:** SQLite is used so it runs with no setup; the SQL is standard and moves to PostgreSQL easily.

## What I left out, and why

- **Web UI / Docker** – the tasks ask for scripts; a command line keeps them simple to run and review.
- **Pagination and async fetching (Q1)** – one request of up to 100 books is enough here.
- **Per-subject breakdown and interactive charts (Q2)** – the task asks for one average and one bar chart.
- **Updating existing users and full RFC 5322 email validation (Q3)** – a practical format check
  and "skip duplicates" fit a first import; updates would be the next step.

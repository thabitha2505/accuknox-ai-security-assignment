# PS3 – Project I'm proud of

## CodeGuard – AI-assisted security scanning pipeline

**Link:** https://github.com/thabitha2505/Codeguard_Security_Pipeline/tree/main

CodeGuard scans a codebase with five security tools, merges their findings into one
report, and uses an LLM to explain and prioritise the real vulnerabilities.

### Why it's hard

1. It runs five security scanners (Semgrep, CodeQL, Gitleaks, Bearer, OSV), each with a different output format, and merges their results into one consistent report.
2. Raw scanner output was too large and noisy to send to an LLM, so I built preprocessing that de-duplicates and filters findings, cutting LLM input by 96%.
3. The LLM had to explain and prioritise real vulnerabilities without hallucinating fixes, so I designed prompts that keep its answers grounded in the scanner evidence.
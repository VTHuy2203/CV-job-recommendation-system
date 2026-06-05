# API Specification - Job Match AI

## Runtime

```text
GET /api/health
GET /api/ollama/status
```

Returns system readiness, dataset path, database path, job count, TF-IDF status,
Knowledge Graph status, and Tesseract OCR availability.

## Auth

```text
POST /api/register
POST /api/login
POST /api/logout
POST /api/forgot-password
POST /api/reset-password
GET  /api/auth-status
```

Current status: SQLite-backed demo auth using Werkzeug password hashing.
Production hardening still needed: reset-token expiry, email delivery, rate
limit, CSRF policy.

## CV And Matching

```text
POST /upload
GET  /api/cv-full
GET  /results?top_k=10
GET  /job/<job_id>
GET  /job-detail/<job_id>
GET  /user-skills
GET  /statistics
```

`/results` returns:

```json
{
  "rank": 1,
  "id": "job::...",
  "job_id": "2002962",
  "score": 0.81,
  "components": {
    "skill": 0.7,
    "text": 0.6,
    "location": 1.0,
    "role": 0.5,
    "experience": 1.0,
    "salary": 1.0
  },
  "matched_count": 5,
  "missing_count": 3
}
```

## Roadmap

```text
GET /api/roadmap/job/<job_id>
```

Returns missing skills and a basic weekly learning roadmap generated from the
job's missing skill list. This is currently rule/template based and does not use
Ollama.

## Natural Language Explanation

```text
GET /api/explain/job/<job_id>
POST /api/explain/job/<job_id>
```

Uses local Ollama if available. Falls back to a deterministic explanation if the
daemon/model is unavailable. The prompt is constrained to backend facts and must
not invent scores, skills, jobs, or companies.

## Graph

```text
GET /graph
```

Requires uploaded CV because the user-specific graph is held in session memory.
If the server restarts, upload the CV again to rebuild graph context.

## Dashboard/Search

```text
GET    /api/dashboard
POST   /api/kanban/update
POST   /api/kanban/add
DELETE /api/kanban/delete/<col>/<item_id>
GET    /api/search
GET    /api/featured-jobs
POST   /api/salary-estimate
```

## Interview

```text
POST /interview/chat
POST /interview/summary
```

Current status: rule-based/mock interview assistant. Future phase: Ollama +
question bank + rubrics + fallback.

# Ollama Integration

Ollama is integrated as an optional AI assistant layer. It does not replace the
main matching score.

## Current Features

- `GET /api/ollama/status`: checks local Ollama and selected model.
- `GET /api/explain/job/<job_id>`: generates a Vietnamese explanation from real
  backend facts:
  - final score
  - score breakdown
  - matched skills
  - missing skills
  - roadmap suggestions

If Ollama is unavailable, the API returns a safe fallback explanation and the app
does not crash.

## Configure Your Local Model

PowerShell:

```powershell
$env:OLLAMA_BASE_URL="http://localhost:11434"
$env:OLLAMA_MODEL="your-local-3.7b-model-name"
python main.py
```

Check installed model names:

```powershell
ollama list
```

Check app status:

```text
http://127.0.0.1:5000/api/ollama/status
```

## Recommended Use In The Report

Position Ollama as:

- Natural-language explanation generator.
- Interview assistant in a future/next phase.
- Career coaching assistant.

Do not present Ollama as the component that decides the ranking score. The score
still comes from the measurable matching engine, which is easier to defend.

## Next Ollama Phase

- Add question bank JSON.
- Add interview rubrics.
- Add `/api/interview/start` and `/api/interview/answer`.
- Use Ollama to generate feedback from rubric facts.
- Keep rule-based fallback.

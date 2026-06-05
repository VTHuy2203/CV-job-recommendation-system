# Next Phase Plan

## Current Completed Baseline

- App starts from `main.py`.
- Health check exists at `/api/health`.
- Top 10 recommendations are shown.
- Job detail includes score breakdown.
- Missing-skill roadmap exists.
- Data preparation pipeline exists.
- Offline evaluation metrics scaffold exists.

## Recommended Next Work

### Phase 1 - Finish Data And Evaluation

- Review `data/processed/data_health.json`.
- Manually inspect jobs without skills.
- Create 5-10 CV test cases.
- Fill expected roles in `evaluation/expected_results.sample.json`.
- Run `python evaluation\offline_eval.py`.

### Phase 2 - Semantic Similarity

Add optional semantic embedding score without removing the current score:

```text
FinalScore = existing_score * 0.75 + semantic_score * 0.25
```

Keep it configurable so the team can compare:

- Current hybrid score.
- Semantic hybrid score.

### Phase 3 - Ollama Interview

- Add `services/ollama_client.py`.
- Add question bank and rubrics.
- Keep fallback rule-based interview.
- Do not use Ollama for final job scoring.

### Phase 4 - RAG

- Add chunks for jobs, skill ontology, rubrics, question bank.
- Use ChromaDB or FAISS only after Ollama interview is stable.

### Phase 5 - Graph UX

- Add missing skill nodes.
- Add matched/missing color distinction.
- Add filter/search/export controls.

# Report Outline And Defense Notes

## Chapter 1 - Introduction

- Problem: CV-job matching is time-consuming and hard to explain.
- Goal: build a web system that extracts CV skills, matches jobs, explains
  results, visualizes a Knowledge Graph, and suggests missing-skill roadmaps.
- Scope: Flask web app, Excel job database, PDF CV processing, ML-style
  similarity, Knowledge Graph, XAI, dashboard, interview practice.

## Chapter 2 - Theory

- TF-IDF and cosine similarity.
- Rule-based NLP for skill/role/location/experience parsing.
- Knowledge Graph for User-Skill-Job-Company-Location relations.
- Explainable AI via score breakdown and matched/missing skills.
- Evaluation metrics: Precision@K, Recall@K, NDCG@K, MRR.
- Future extension: semantic embeddings and Ollama/RAG.

## Chapter 3 - System Analysis

- Actors: candidate/user, admin/demo evaluator.
- Functional requirements: upload CV, extract skills, recommend jobs, explain
  match, graph, search, dashboard, interview, salary estimate, roadmap.
- Non-functional requirements: stability, interpretability, local demo, clear
  error messages, maintainable data pipeline.

## Chapter 4 - Design And Implementation

- Backend: Flask routes and APIs.
- Data: `db_job_tuan.xlsx`, SQLite, `data/processed/*.json`.
- CV pipeline: PDF text extraction, OCR fallback, text normalization.
- Matching: skill score, TF-IDF score, location score, role score, experience
  score, salary score.
- Knowledge Graph: NetworkX/RDF nodes and edges.
- XAI: score breakdown, matched skills, missing skills.
- Roadmap: missing-skill learning tasks and project suggestions.

## Chapter 5 - Experiment And Evaluation

- Prepare 5-10 sample CVs and expected roles.
- Compare ranking variants:
  - Skill-only baseline.
  - TF-IDF baseline.
  - Current hybrid score.
  - Future semantic hybrid score if implemented.
- Report Precision@3, Precision@5, NDCG@5, MRR.
- Discuss errors: missing skills, noisy job descriptions, OCR limitations.

## Chapter 6 - Conclusion

- Completed: working web demo, job matching, XAI, KG visualization, dashboard,
  stable data artifacts, roadmap, evaluation scaffold.
- Limitations: no full semantic embedding yet, no full RAG/Ollama production
  integration, in-memory graph context.
- Future work: semantic embeddings, Ollama interview with rubrics, vector
  store RAG, richer KG with Course/ProjectIdea nodes.

## Defense Highlights

1. The system has a measurable scoring formula, not an uncontrolled LLM ranker.
2. Knowledge Graph represents relationships between users, jobs, skills,
   company, role, location, salary, and experience.
3. XAI explains why a job matches and what skills are missing.
4. The new data pipeline creates clean JSON artifacts for inspection.
5. The evaluation scaffold supports Precision@K/NDCG/MRR reporting.
6. Ollama/RAG is correctly positioned as a future assistant layer, not the core
   scoring engine.

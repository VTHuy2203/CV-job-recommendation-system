# DEV Checklist

## Must Pass Before Demo

- [ ] Run `python main.py` from project root.
- [ ] `GET /api/health` returns `ready: true`.
- [ ] `db_job_tuan.xlsx` exists in project root.
- [ ] Upload a normal text PDF CV successfully.
- [ ] Results page shows top 10 jobs.
- [ ] Job detail page opens from results.
- [ ] Job detail shows score breakdown.
- [ ] Job detail shows matched and missing skills.
- [ ] Job detail shows missing-skill roadmap.
- [ ] Search page returns jobs.
- [ ] Dashboard kanban can save a job.
- [ ] Graph page works after CV upload.
- [ ] Statistics page does not crash before CV upload.
- [ ] README run commands are correct.

## Data Quality

- [ ] Run `python data_pipeline\prepare_jobs.py`.
- [ ] `data/processed/jobs_clean.json` is generated.
- [ ] `data/processed/data_health.json` reports `total_jobs`.
- [ ] Duplicate job IDs are reviewed.
- [ ] Jobs without extracted skills are reviewed.
- [ ] Top roles and locations are reasonable.

## Evaluation

- [ ] Create 5-10 CV samples.
- [ ] Fill `evaluation/expected_results.sample.json` with expected roles.
- [ ] Run `python evaluation\offline_eval.py`.
- [ ] Include Precision@3, NDCG@5, and MRR in report.

## Production Risks To Mention

- [ ] OCR needs Tesseract binary in PATH.
- [ ] CDN assets need internet unless vendored locally.
- [ ] User graph state is partly in memory.
- [ ] Forgot-password flow is demo only until email/expiry/rate-limit are added.
- [ ] Ollama/RAG is not implemented yet unless future phase is completed.

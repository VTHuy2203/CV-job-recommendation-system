# Data Pipeline

This folder contains offline preparation scripts. They do not replace the live
matching code. Their purpose is to create clean artifacts for analysis,
debugging, evaluation, and project defense.

Run:

```powershell
python data_pipeline\prepare_jobs.py
```

Outputs:

```text
data/processed/jobs_clean.json
data/processed/job_skills.json
data/processed/role_taxonomy.json
data/processed/salary_buckets.json
data/processed/data_health.json
```

Use `data_health.json` to quickly report dataset quality in slides or the final
report.

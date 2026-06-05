"""Prepare and standardize the Excel job database for analysis/demo.

This script does not change the live matching algorithm. It creates clean JSON
artifacts that make the project easier to inspect, evaluate, and defend.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scoring.skill_variants import extract_skills_probabilistic
from utils.data_loader import load_job_database
from utils.text_processing import (
    exp_bucket,
    infer_role_canonical,
    norm_text,
    parse_location_city_detail,
    parse_salary,
    parse_year_range,
)


def stable_job_id(raw_id: str, title: str, company: str) -> str:
    raw_id = str(raw_id or "").strip()
    if raw_id and raw_id.lower() not in {"nan", "none", "unknown"}:
        return raw_id

    role = infer_role_canonical(title)
    slug = norm_text(role or title).replace(" ", "_")[:18] or "job"
    digest = hashlib.md5(f"{title}|{company}".encode("utf-8")).hexdigest()[:8]
    return f"JOB_{slug}_{digest}".upper()


def split_keywords(text: str, limit: int = 12) -> list[str]:
    tokens = [
        t
        for t in norm_text(text).split()
        if len(t) >= 3 and not t.isdigit()
    ]
    ignore = {
        "the", "and", "with", "for", "you", "your", "job", "work", "can",
        "cac", "voi", "cho", "viec", "lam", "kinh", "nghiem", "ung", "vien",
    }
    counts = Counter(t for t in tokens if t not in ignore)
    return [k for k, _ in counts.most_common(limit)]


def clean_job(row: dict) -> dict:
    title = str(row.get("job_title", "")).strip()
    company = str(row.get("company", "")).strip()
    requirements = str(row.get("requirements", "")).strip()
    description = str(row.get("job_desc", "")).strip()
    benefits = str(row.get("benefit", "")).strip()
    full_text = f"{title}\n{requirements}\n{description}\n{benefits}"

    skills_prob, _ = extract_skills_probabilistic(full_text)
    required_skills = [
        {"name": name, "confidence": prob}
        for name, prob in sorted(skills_prob.items(), key=lambda item: item[1], reverse=True)
    ]

    salary_min, salary_max, currency, negotiable = parse_salary(row.get("salary", ""))
    exp_min, exp_max, _ = parse_year_range(row.get("experience", ""))
    city, detail = parse_location_city_detail(
        f"{row.get('location', '')} {row.get('location_detail', '')}"
    )

    return {
        "job_id": stable_job_id(row.get("job_id"), title, company),
        "source_job_id": str(row.get("job_id", "")).strip(),
        "title": title,
        "role_canonical": infer_role_canonical(title),
        "company": company,
        "location": city,
        "location_detail": detail,
        "experience_bucket": exp_bucket(exp_min, exp_max),
        "salary_min": salary_min,
        "salary_max": salary_max,
        "currency": currency,
        "salary_negotiable": bool(negotiable),
        "job_type": str(row.get("job_type", "")).strip(),
        "description": description,
        "requirements": requirements,
        "benefits": benefits,
        "required_skills": required_skills,
        "keywords": split_keywords(full_text),
        "url": str(row.get("job_url", "")).strip(),
    }


def build_artifacts(excel_paths: list[Path] | None, output_dir: Path) -> dict:
    data_sources, df, source_health = load_job_database(
        ROOT,
        file_paths=[str(path) for path in excel_paths] if excel_paths else None,
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    jobs = [clean_job(row) for row in df.to_dict(orient="records")]

    job_skills = {
        job["job_id"]: job["required_skills"]
        for job in jobs
    }

    role_taxonomy = defaultdict(lambda: {"count": 0, "skills": Counter(), "examples": []})
    salary_buckets = Counter()
    locations = Counter()

    duplicate_ids = []
    seen_ids = set()
    for job in jobs:
        jid = job["job_id"]
        if jid in seen_ids:
            duplicate_ids.append(jid)
        seen_ids.add(jid)

        role = job["role_canonical"]
        role_taxonomy[role]["count"] += 1
        if len(role_taxonomy[role]["examples"]) < 5:
            role_taxonomy[role]["examples"].append(job["title"])
        for skill in job["required_skills"][:10]:
            role_taxonomy[role]["skills"][skill["name"]] += 1
        salary_key = (
            "negotiable" if job["salary_negotiable"]
            else f"{job['currency']}:{job['salary_min']}:{job['salary_max']}"
        )
        salary_buckets[salary_key] += 1
        locations[job["location"]] += 1

    role_taxonomy_json = {
        role: {
            "count": payload["count"],
            "top_skills": [name for name, _ in payload["skills"].most_common(12)],
            "examples": payload["examples"],
        }
        for role, payload in sorted(role_taxonomy.items(), key=lambda item: item[0])
    }

    health = {
        "total_jobs": len(jobs),
        "source_files": data_sources,
        "source_rows": source_health.get("source_rows", {}),
        "rows_before_url_dedupe": source_health.get("rows_before_url_dedupe"),
        "rows_after_url_dedupe": source_health.get("rows_after_url_dedupe"),
        "unique_job_ids": len(seen_ids),
        "duplicate_job_ids": duplicate_ids[:50],
        "roles": len(role_taxonomy_json),
        "top_roles": dict(Counter(job["role_canonical"] for job in jobs).most_common(10)),
        "top_locations": dict(locations.most_common(10)),
        "jobs_without_skills": sum(1 for job in jobs if not job["required_skills"]),
    }

    write_json(output_dir / "jobs_clean.json", jobs)
    write_json(output_dir / "job_skills.json", job_skills)
    write_json(output_dir / "role_taxonomy.json", role_taxonomy_json)
    write_json(output_dir / "salary_buckets.json", dict(salary_buckets.most_common()))
    write_json(output_dir / "data_health.json", health)
    return health


def write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare clean job JSON artifacts.")
    parser.add_argument(
        "--excel",
        nargs="*",
        default=None,
        help="Optional Excel file(s). If omitted, uses configured JOB_DATA_FILES.",
    )
    parser.add_argument("--out", default=str(ROOT / "data" / "processed"))
    args = parser.parse_args()

    excel_paths = [Path(path) for path in args.excel] if args.excel else None
    health = build_artifacts(excel_paths, Path(args.out))
    print(json.dumps(health, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

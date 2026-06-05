# -*- coding: utf-8 -*-
"""Prompt/context builders for RAG-assisted Ollama features."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROMPT_DIR = ROOT / "prompts"


def build_candidate_profile(user_state: dict) -> dict:
    skills = user_state.get("user_prob") or {}
    sorted_skills = sorted(skills.items(), key=lambda item: item[1], reverse=True)
    return {
        "role": user_state.get("user_role_can") or "Unknown",
        "location": user_state.get("user_city") or "Unknown",
        "experience_bucket": user_state.get("user_exp_bucket") or "Exp_Unknown",
        "top_skills": [{"skill": name, "confidence": prob} for name, prob in sorted_skills[:15]],
        "cv_excerpt": (user_state.get("cv_text") or "")[:2500],
    }


def build_rag_explanation_messages(detail: dict, user_state: dict, retrieved_payload: dict) -> list[dict]:
    template = _load_prompt("rag_jd_explanation.txt")
    facts = {
        "candidate": build_candidate_profile(user_state),
        "selected_jd": {
            "job_id": detail.get("job_id"),
            "title": detail.get("title"),
            "company": detail.get("company"),
            "location": detail.get("city"),
            "description": detail.get("description"),
            "requirements": detail.get("requirements"),
            "score_percent": round(float(detail.get("score") or 0) * 100, 1),
            "score_breakdown": detail.get("components") or {},
            "matched_skills": detail.get("matched_skills") or [],
            "missing_skills": detail.get("missing_skills") or [],
            "roadmap": detail.get("roadmap") or {},
        },
        "retrieved_jd_context": (retrieved_payload or {}).get("retrieved_jobs") or [],
        "retriever_source": (retrieved_payload or {}).get("source"),
        "retriever_error": (retrieved_payload or {}).get("error"),
    }
    return _messages_from_template(template, facts)


def build_rag_interview_messages(user_msg: str, history: list[dict], user_state: dict, retrieved_payload: dict) -> list[dict]:
    template = _load_prompt("rag_mock_interview.txt")
    recent_history = [
        {"role": item.get("role"), "content": (item.get("content") or "")[:800]}
        for item in (history or [])[-8:]
        if item.get("content")
    ]
    facts = {
        "candidate": build_candidate_profile(user_state),
        "user_question": user_msg,
        "recent_history": recent_history,
        "retrieved_jd_context": (retrieved_payload or {}).get("retrieved_jobs") or [],
        "retriever_source": (retrieved_payload or {}).get("source"),
        "retriever_error": (retrieved_payload or {}).get("error"),
    }
    return _messages_from_template(template, facts)


def _messages_from_template(template: str, facts: dict) -> list[dict]:
    return [
        {
            "role": "system",
            "content": template,
        },
        {
            "role": "user",
            "content": "DỮ LIỆU RAG JSON:\n" + json.dumps(facts, ensure_ascii=False, indent=2),
        },
    ]


def _load_prompt(file_name: str) -> str:
    path = PROMPT_DIR / file_name
    if path.exists():
        return path.read_text(encoding="utf-8")
    return (
        "Bạn là trợ lý hướng nghiệp tiếng Việt. Chỉ sử dụng dữ liệu được cung cấp, "
        "không bịa thêm thông tin, và nếu thiếu dữ liệu thì nói rõ."
    )


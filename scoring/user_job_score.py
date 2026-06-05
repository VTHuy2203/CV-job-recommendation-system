import re

from utils.text_processing import norm_text, role_sim, exp_sim, location_match_score
from scoring.xai import explain_user_job
from scoring.skill_variants import detect_domain


IT_ROLES = {
    "AI Engineer", "Data Scientist", "Data Analyst", "Data Engineer",
    "Business Analyst", "Backend Developer", "Frontend Developer",
    "Full Stack Developer", "DevOps Engineer", "Mobile Developer",
    "Software Engineer", "Data",
}

IT_SKILLS = {
    "Python", "Java", "JavaScript", "TypeScript", "React", "NodeJS", "SQL",
    "NoSQL", "Docker", "AWS", "Git", "C++", "Go", "PHP", "Data Science",
    "Big Data", "Artificial Intelligence", "Deep Learning", "NLP",
    "Computer Vision", "LLM", "RAG", "PyTorch", "TensorFlow", "FastAPI",
    "Flask", "Django", "REST API", "MLOps", "Data Analysis",
    "Data Engineering", "Power BI", "Tableau", "Backend", "Frontend",
    "DevOps",
}

IT_TITLE_TERMS = [
    "ai engineer", "machine learning", "ml engineer", "data scientist",
    "data analyst", "data engineer", "business analyst", "software engineer",
    "developer", "backend", "frontend", "full stack", "fullstack", "devops",
    "mlops", "it security", "system engineer", "application architect",
    "computer vision", "nlp", "python", "java", "react", "nodejs", "cntt",
    "cong nghe thong tin", "lap trinh", "phan mem", "software",
]

IT_BODY_TERMS = IT_TITLE_TERMS + [
    "sql", "database", "api", "rest api", "cloud", "aws", "docker",
    "kubernetes", "tensorflow", "pytorch", "scikit-learn", "pandas",
    "numpy", "llm", "rag", "etl", "data pipeline",
]

NON_IT_TITLE_TERMS = [
    "tai xe", "lai xe", "driver", "giao hang", "shipper",
    "call center", "tong dai", "telesales", "cskh", "cham soc khach hang",
    "nhan vien kinh doanh", "sales", "seller", "ban hang", "tu van",
    "bao hiem", "bat dong san", "ke toan", "thu ngan", "hanh chinh",
    "nhan su", "marketing", "content", "giao vien tieng anh", "ielts",
    "toeic", "teacher", "lecturer", "tutor",
]

IT_ADJACENT_TERMS = [
    "presale", "pre-sale", "tu van giai phap", "kinh doanh phan mem",
    "sales phan mem", "it solution", "giai phap cong nghe", "product owner",
    "product executive", "project manager", "it project", "trien khai phan mem",
]


def _has_term(text_norm, term):
    term_norm = norm_text(term)
    if not term_norm:
        return False
    return re.search(rf"(?<!\w){re.escape(term_norm)}(?!\w)", text_norm) is not None


def _has_any(text_norm, terms):
    return any(_has_term(text_norm, term) for term in terms)


def _is_it_profile(cv_domain, user_role_can, user_prob):
    if cv_domain == "it_software" or user_role_can in IT_ROLES:
        return True
    it_skill_hits = sum(1 for sk, prob in (user_prob or {}).items() if sk in IT_SKILLS and float(prob) >= 0.25)
    return it_skill_hits >= 2


def _classify_it_job(job, job_domain):
    title = norm_text(job.get("title", ""))
    body = norm_text(f"{job.get('description', '')} {job.get('requirements', '')}")
    full = f"{title} {body}"

    title_it = _has_any(title, IT_TITLE_TERMS)
    body_it = _has_any(body, IT_BODY_TERMS)
    title_non_it = _has_any(title, NON_IT_TITLE_TERMS)
    adjacent = _has_any(full, IT_ADJACENT_TERMS)

    if title_it:
        return "aligned"
    if adjacent and (body_it or job_domain == "it_software"):
        return "adjacent"
    if job_domain == "it_software" and body_it and not title_non_it:
        return "weak_aligned"
    if title_non_it:
        return "excluded"
    if job_domain != "it_software":
        return "unrelated"
    return "weak_aligned"


def _job_role_domain_penalty(cv_domain, user_role_can, job):
    """Apply practical cross-domain penalties for real recommendations.

    This keeps the original weighted score formula, but prevents generic skill
    overlap from pushing unrelated teaching/English jobs above IT/AI jobs.
    """
    title = norm_text(job.get("title", ""))
    text = norm_text(f"{job.get('title', '')} {job.get('description', '')} {job.get('requirements', '')}")
    user_role = norm_text(user_role_can)

    def has_phrase(phrase):
        phrase_n = norm_text(phrase)
        return re.search(rf"(?<!\w){re.escape(phrase_n)}(?!\w)", text) is not None

    is_it_cv = cv_domain == "it_software" or any(k in user_role for k in ["software", "data", "engineer"])
    if not is_it_cv:
        return 1.0, None

    english_teacher_terms = [
        "giao vien tieng anh", "teacher", "english teacher", "ielts", "toeic", "hoc vien anh ngu"
    ]
    if any(has_phrase(term) for term in english_teacher_terms):
        return 0.05, "it_cv_vs_english_teaching_job"

    teaching_terms = ["giao vien", "giang vien", "lecturer", "tutor", "teaching"]
    it_terms = [
        "cntt", "cong nghe thong tin", "information technology", "software", "data",
        "ai", "machine learning", "python", "developer", "lap trinh"
    ]
    if any(has_phrase(term) for term in teaching_terms):
        # IT lecturer can remain visible, but should not outrank applied IT jobs.
        if any(has_phrase(term) for term in it_terms):
            return 0.45, "it_cv_vs_it_teaching_job"
        return 0.12, "it_cv_vs_non_it_teaching_job"

    return 1.0, None


def _domain_ranking_adjustment(score, cv_domain, user_role_can, user_prob, job, job_domain, s_skill, s_role):
    """Keep top recommendations inside the candidate's professional domain.

    Location, salary and generic communication words should never be enough to
    rank driver/sales/call-center roles above IT/AI jobs for an IT/AI CV.
    """
    if not _is_it_profile(cv_domain, user_role_can, user_prob):
        return score, 1.0, None, "not_it_profile"

    job_class = _classify_it_job(job, job_domain)
    reason = f"it_profile_job_{job_class}"

    if job_class == "aligned":
        adjusted = score * 1.12
        if s_role >= 0.5 or s_skill >= 0.25:
            adjusted += 0.04
        return min(adjusted, 1.0), 1.12, reason, job_class

    if job_class == "weak_aligned":
        adjusted = score * 0.92
        if s_skill < 0.12 and s_role == 0:
            adjusted *= 0.65
        return adjusted, 0.92, reason, job_class

    if job_class == "adjacent":
        adjusted = score * 0.55
        if s_skill < 0.15:
            adjusted *= 0.55
        return adjusted, 0.55, reason, job_class

    # Hard demotion for unrelated non-IT roles. A cap is more reliable than a
    # pure multiplier because location/salary/experience can otherwise lift
    # unrelated jobs into top-k.
    cap = 0.08 if job_class == "excluded" else 0.12
    return min(score * 0.08, cap), 0.08, reason, job_class

def user_job_score(user_prob, user_city, user_detail, job_node, job_info, 
                   IDX, X, cv_vec, tfidf, user_role_can, user_exp_bucket,
                   pseudo_text="", user_raw2can_best=None, user_raw2can_map=None,
                   cv_domain="general"):
    """Calculate user-job match score"""
    if job_node not in job_info:
        return 0.0, {"error": "job_not_in_job_info"}

    job = job_info[job_node]

    if user_raw2can_best:
        user_prob_max_raw = {
            canon: float(p)
            for canon, (_, p) in user_raw2can_best.items()
            if isinstance(p, (int, float))
        }
    else:
        user_prob_max_raw = user_prob

    xai = explain_user_job(user_prob_max_raw, job["prob_skills"], 
                          user_raw2can=user_raw2can_map, job_raw2can=job.get('raw2can'))
    s_skill = xai["components"]["skill_coverage"]
    ex_skill = xai["evidence"]

    i = IDX[job_node]
    if pseudo_text:
        from sklearn.preprocessing import normalize
        pseudo_vec = normalize(tfidf.transform([norm_text(pseudo_text)]))
        s_text = float((pseudo_vec @ X[i].T).sum())
    else:
        s_text = float((cv_vec @ X[i].T).sum())

    s_loc, ex_loc = location_match_score(
        user_city, user_detail,
        job["city"], job["detail"]
    )

    s_role = role_sim(user_role_can, job["role_can"])
    s_exp = exp_sim(user_exp_bucket, job["exp_bucket"])
    
    try:
        s_sal = 1.0 if job["sal_bucket"] != "Salary_Unknown" else 0.0
    except:
        s_sal = 0.0

    W = {
        'skill': 0.45,
        'text': 0.22,
        'location': 0.06,
        'role': 0.17,
        'exp': 0.07,
        'sal': 0.03,
    }

    score = (
        W['skill'] * s_skill +
        W['text'] * s_text +
        W['location'] * s_loc +
        W['role'] * s_role +
        W['exp'] * s_exp +
        W['sal'] * s_sal
    )

    # Domain Filtering logic
    job_text = f"{job['title']} {job.get('description', '')} {job.get('requirements', '')}"
    job_domain = detect_domain(job_text)
    
    domain_mismatch_penalty = 1.0
    if cv_domain != "general" and job_domain != "general":
        # Check for cross-domain mismatch
        if cv_domain != job_domain:
            # Heavy penalty for cross-domain noise
            domain_mismatch_penalty = 0.15
            score *= domain_mismatch_penalty

    role_domain_penalty, role_domain_reason = _job_role_domain_penalty(cv_domain, user_role_can, job)
    score *= role_domain_penalty

    score, domain_gate_factor, domain_gate_reason, job_domain_class = _domain_ranking_adjustment(
        score, cv_domain, user_role_can, user_prob_max_raw, job, job_domain, s_skill, s_role
    )

    explain = {
        "components": {
            "skill": round(s_skill, 3),
            "text": round(s_text, 3),
            "location": round(s_loc, 3),
            "role": round(s_role, 3),
            "experience": round(s_exp, 3),
            "salary": round(s_sal, 3),
        },
        "evidence": {
            "skill": ex_skill,
            "location": ex_loc,
        },
        "meta": {
            "user_city": user_city,
            "job_city": job["city"],
            "job_role": job["role_can"],
            "exp_bucket": job["exp_bucket"],
            "sal_bucket": job["sal_bucket"],
            "cv_domain": cv_domain,
            "job_domain": job_domain,
            "cross_domain_penalty": round(domain_mismatch_penalty, 3),
            "role_domain_penalty": round(role_domain_penalty, 3),
            "role_domain_penalty_reason": role_domain_reason,
            "domain_gate_factor": round(domain_gate_factor, 3),
            "domain_gate_reason": domain_gate_reason,
            "job_domain_class": job_domain_class,
        }
    }

    return float(round(score, 3)), explain

def compute_user_job_scores(job_nodes, job_info, user_prob, user_city, user_detail,
                            IDX, X, cv_vec, tfidf, user_role_can, user_exp_bucket,
                            user_raw2can_best=None, user_raw2can_map=None,
                            cv_text=""):
    """Compute scores for all jobs"""
    scores = []
    valid_job_nodes = [j for j in job_nodes if j in job_info]
    
    cv_domain = detect_domain(cv_text) if cv_text else "general"

    for j in valid_job_nodes:
        sc, ex = user_job_score(
            user_prob, user_city, user_detail, j, job_info,
            IDX, X, cv_vec, tfidf, user_role_can, user_exp_bucket,
            user_raw2can_best=user_raw2can_best,
            user_raw2can_map=user_raw2can_map,
            cv_domain=cv_domain
        )
        scores.append((j, sc, ex))

    scores.sort(key=lambda x: x[1], reverse=True)
    return scores

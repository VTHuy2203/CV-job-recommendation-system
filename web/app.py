# -*- coding: utf-8 -*-
"""Flask web application for NCKH job matching system"""

from flask import Flask, render_template, request, jsonify, send_file, session
import os
import re
import json
import html
from time import perf_counter
from werkzeug.utils import secure_filename
import pandas as pd
import numpy as np
import uuid
from werkzeug.security import generate_password_hash, check_password_hash
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from config import (
    TOPK_USER_JOB, CORE_SKILLS_CANON, SIM_THRESHOLD, 
    CANDIDATES_TOP, TOPK_SIMILAR, MIN_KEEP_PROB,
    SKILL_LEXICON, SECTION_WEIGHT, DOMAIN_SKILL_LEXICON, DOMAIN_KEYWORDS,
    JOB_DATA_FILES
)
from utils.data_loader import load_pdf_file, extract_all_text_from_pdf, load_job_database
from utils.text_processing import (
    norm_text, infer_role_canonical, parse_year_range, exp_bucket, 
    parse_location_city_detail, short_label
)
from scoring.skill_variants import extract_skills_probabilistic
from visualization.graph_visualization import clean_focus_layout
from kg.graph_init import init_rdf_graph
from kg.job_builder import build_job_nodes
from kg.user_builder import build_user_node, build_strict_user_job_graph
from scoring.user_job_score import compute_user_job_scores
from scoring.xai import explain_user_job
from kg.similarity import build_job_job_similar_edges
import networkx as nx
from networkx.readwrite import json_graph
import time
import secrets
from services.ollama_client import get_ollama_client
from services.rag_retriever import (
    configure_rag,
    retrieve_jobs_for_question,
    retrieve_related_jobs_for_selected_jd,
)
from services.rag_context_builder import (
    build_rag_explanation_messages,
    build_rag_interview_messages,
)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'job-match-ai-dev-secret')
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24))

JOB_TRANSLATION_CACHE = {}

import sqlite3
import time

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'app.db')

def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

from web.migrations import run_migrations

def init_db():
    # Always run migrations to ensure schema is up-to-date
    # Migrations should use 'IF NOT EXISTS'
    run_migrations(DB_PATH)


def ensure_default_user():
    default_email = "huy123@gmail.com"
    default_name = "huy123"
    default_hash = generate_password_hash("huy123")
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE email = ?", (default_email,))
        existing = c.fetchone()
        if existing:
            c.execute(
                "UPDATE users SET name = ?, password_hash = ? WHERE email = ?",
                (default_name, default_hash, default_email),
            )
        else:
            c.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                (default_name, default_email, default_hash),
            )
        c.execute("SELECT id FROM users WHERE email = ?", ("demo@example.com",))
        demo = c.fetchone()
        if demo:
            c.execute("DELETE FROM users WHERE email = ?", ("demo@example.com",))
        conn.commit()
    finally:
        conn.close()


# Initialize DB on startup
init_db() 
ensure_default_user()

# Session-scoped state (user-specific)
# Defined below in the app_state section to keep related data together

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    name = data.get('name', 'User')

    if not email or not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        return jsonify({'error': 'Invalid email format.'}), 400
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters.'}), 400

    conn = get_db()
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)", 
                  (name, email, generate_password_hash(password)))
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Email already registered.'}), 400
    finally:
        conn.close()

    session['user_email'] = email
    return jsonify({'success': True})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = c.fetchone()
    conn.close()

    if not user or not check_password_hash(user['password_hash'], password):
        return jsonify({'error': 'Invalid credentials.'}), 401
        
    session['user_email'] = email
    return jsonify({'success': True})

@app.route('/api/logout', methods=['POST'])
def logout():
    _session_store.pop(session.get('session_id'), None)
    session.pop('user_email', None)
    return jsonify({'success': True})


@app.route('/api/forgot-password', methods=['POST'])
def forgot_password():
    data = request.json or {}
    email = data.get('email', '').strip().lower()
    if not email:
        return jsonify({'error': 'Email is required.'}), 400

    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id FROM users WHERE email = ?", (email,))
    user = c.fetchone()
    if not user:
        conn.close()
        return jsonify({'error': 'Email not found.'}), 404

    reset_token = secrets.token_urlsafe(24)
    c.execute(
        "INSERT INTO password_resets (email, reset_token, used) VALUES (?, ?, 0)",
        (email, reset_token)
    )
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'reset_token': reset_token})


@app.route('/api/reset-password', methods=['POST'])
def reset_password():
    data = request.json or {}
    token = data.get('token', '').strip()
    new_password = data.get('new_password', '')
    if not token or len(new_password) < 6:
        return jsonify({'error': 'Token and password (>= 6 chars) are required.'}), 400

    conn = get_db()
    c = conn.cursor()
    c.execute(
        "SELECT id, email FROM password_resets WHERE reset_token = ? AND used = 0 ORDER BY id DESC LIMIT 1",
        (token,)
    )
    row = c.fetchone()
    if not row:
        conn.close()
        return jsonify({'error': 'Invalid or used reset token.'}), 400

    c.execute(
        "UPDATE users SET password_hash = ? WHERE email = ?",
        (generate_password_hash(new_password), row['email'])
    )
    c.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (row['id'],))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/auth-status')
def auth_status():
    email = session.get('user_email')
    if not email: return jsonify({'logged_in': False})
    
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT name FROM users WHERE email = ?", (email,))
    user = c.fetchone()
    conn.close()
    
    if not user:
        return jsonify({'logged_in': False})
        
    return jsonify({'logged_in': True, 'user': {'email': email, 'name': user['name']}})


@app.route('/api/health')
def health_check():
    """Return runtime readiness and environment checks for demo/debug."""
    import shutil
    project_root = os.path.dirname(os.path.dirname(__file__))
    configured_paths = [os.path.join(project_root, name) for name in JOB_DATA_FILES]
    return jsonify({
        'success': True,
        'ready': bool(app_state.get('is_ready')),
        'checks': {
            'job_excel_exists': any(os.path.exists(path) for path in configured_paths),
            'database_exists': os.path.exists(DB_PATH),
            'tesseract_available': shutil.which('tesseract') is not None,
            'job_graph_loaded': app_state.get('G') is not None,
            'tfidf_loaded': app_state.get('tfidf') is not None,
        },
        'paths': {
            'job_excels': configured_paths,
            'database': DB_PATH,
        },
        'stats': {
            'jobs': len(app_state.get('job_nodes') or []),
            'data_sources': app_state.get('data_sources') or [],
            'data_health': app_state.get('data_health') or {},
            'sessions_in_memory': len(_session_store),
        }
    })


@app.route('/api/ollama/status')
def ollama_status():
    """Check optional local Ollama model availability."""
    client = get_ollama_client()
    ok, message = client.is_available()
    return jsonify({
        'available': ok,
        'message': message,
        'base_url': client.base_url,
        'model': client.model_name,
    }), 200 if ok else 503


# Global immutable state (shared across sessions)
app_state = {
    'df': None,
    'job_nodes': None,
    'job_info': None,
    'G': None,          # Base job graph
    'tfidf': None,
    'X': None,
    'IDX': None,
    'valid_job_nodes': None,
    'data_sources': None,
    'data_health': None,
    'is_ready': False,  # Tracking initialization
}

# Session-scoped state (user-specific)
SESSION_TTL_SECONDS = int(os.environ.get('SESSION_TTL_SECONDS', '3600'))
_session_store = {}
_last_cleanup_at = 0.0
SESSION_USER_DEFAULTS = {
    'cv_text': None,
    'cv_filename': None,
    'USER_ID': None,
    'scores': None,
    'user_prob': None,
    'user_city': None,
    'user_detail': None,
    'user_role_can': None,
    'user_exp_bucket': None,
    'user_raw2can_best': None,
    'user_raw2can_map': None,
    'current_G': None,  # Working graph (User + Jobs)
    'cv_vec': None,
}

PERSISTED_SESSION_FIELDS = (
    'cv_filename',
    'cv_text',
    'user_prob',
    'scores',
)


def _to_json_safe(value):
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_json_safe(v) for v in value]
    if hasattr(value, 'item'):
        try:
            return value.item()
        except Exception:
            pass
    return str(value)


def _load_persisted_user_state(session_id):
    conn = get_db()
    c = conn.cursor()
    c.execute(
        "SELECT session_id, cv_filename, cv_text, user_prob, scores, updated_at FROM user_sessions WHERE session_id = ?",
        (session_id,)
    )
    row = c.fetchone()
    conn.close()
    if not row:
        return None

    data = dict(SESSION_USER_DEFAULTS)
    data['cv_filename'] = row['cv_filename']
    data['cv_text'] = row['cv_text']
    data['user_prob'] = json.loads(row['user_prob']) if row['user_prob'] else None
    data['scores'] = json.loads(row['scores']) if row['scores'] else None
    return data


def persist_user_state(user_state):
    session_id = _get_session_id()
    payload = {k: _to_json_safe(user_state.get(k)) for k in PERSISTED_SESSION_FIELDS}

    conn = get_db()
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO user_sessions (session_id, cv_filename, cv_text, user_prob, scores, updated_at)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(session_id) DO UPDATE SET
            cv_filename=excluded.cv_filename,
            cv_text=excluded.cv_text,
            user_prob=excluded.user_prob,
            scores=excluded.scores,
            updated_at=CURRENT_TIMESTAMP
        """,
        (
            session_id,
            payload['cv_filename'],
            payload['cv_text'],
            json.dumps(payload['user_prob'], ensure_ascii=False) if payload['user_prob'] is not None else None,
            json.dumps(payload['scores'], ensure_ascii=False) if payload['scores'] is not None else None,
        )
    )
    conn.commit()
    conn.close()


def _cleanup_expired_sessions(force=False):
    global _last_cleanup_at
    now = time.time()
    if not force and now - _last_cleanup_at < 60:
        return
    _last_cleanup_at = now
    expired = [sid for sid, payload in _session_store.items() if payload.get('expires_at', 0) <= now]
    for sid in expired:
        _session_store.pop(sid, None)


def _get_session_id():
    session_id = session.get('session_id')
    if not session_id:
        session_id = secrets.token_urlsafe(24)
        session['session_id'] = session_id
    return session_id


def get_user_state(create=True):
    _cleanup_expired_sessions()
    session_id = _get_session_id()
    payload = _session_store.get(session_id)
    now = time.time()

    if payload is None:
        if not create:
            return None
        restored_state = _load_persisted_user_state(session_id)
        payload = {
            'data': restored_state if restored_state is not None else dict(SESSION_USER_DEFAULTS),
            'expires_at': now + SESSION_TTL_SECONDS,
        }
        _session_store[session_id] = payload
    else:
        payload['expires_at'] = now + SESSION_TTL_SECONDS

    return payload['data']


@app.before_request
def _session_ttl_housekeeping():
    _cleanup_expired_sessions()


def _interview_owner_filter():
    email = session.get('user_email')
    if email:
        return "user_email = ?", (email,)
    return None, None


@app.route('/interview/sessions', methods=['GET'])
def interview_sessions():
    where_sql, params = _interview_owner_filter()
    if not where_sql:
        return jsonify({"sessions": [], "requires_login": True})
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute(
            f"""
            SELECT id, title, question_count, detected_skills, created_at, updated_at
            FROM interview_sessions
            WHERE {where_sql}
            ORDER BY updated_at DESC
            LIMIT 20
            """,
            params,
        )
        rows = c.fetchall()
        sessions_payload = []
        for row in rows:
            sessions_payload.append({
                "id": row["id"],
                "title": row["title"] or "Mock Interview",
                "question_count": row["question_count"] or 0,
                "detected_skills": json.loads(row["detected_skills"] or "[]"),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            })
        return jsonify({"sessions": sessions_payload})
    finally:
        conn.close()


@app.route('/interview/session/latest', methods=['GET'])
def latest_interview_session():
    where_sql, params = _interview_owner_filter()
    if not where_sql:
        return jsonify({"session": None, "requires_login": True})
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute(
            f"""
            SELECT id, title, history, question_count, detected_skills, created_at, updated_at
            FROM interview_sessions
            WHERE {where_sql}
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            params,
        )
        row = c.fetchone()
        if not row:
            return jsonify({"session": None})
        return jsonify({"session": {
            "id": row["id"],
            "title": row["title"] or "Mock Interview",
            "history": json.loads(row["history"] or "[]"),
            "question_count": row["question_count"] or 0,
            "detected_skills": json.loads(row["detected_skills"] or "[]"),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }})
    finally:
        conn.close()


@app.route('/interview/session/<int:session_row_id>', methods=['GET'])
def get_interview_session(session_row_id):
    where_sql, params = _interview_owner_filter()
    if not where_sql:
        return jsonify({"error": "Login required"}), 401
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute(
            f"""
            SELECT id, title, history, question_count, detected_skills, created_at, updated_at
            FROM interview_sessions
            WHERE id = ? AND {where_sql}
            """,
            (session_row_id, *params),
        )
        row = c.fetchone()
        if not row:
            return jsonify({"error": "Session not found"}), 404
        return jsonify({"session": {
            "id": row["id"],
            "title": row["title"] or "Mock Interview",
            "history": json.loads(row["history"] or "[]"),
            "question_count": row["question_count"] or 0,
            "detected_skills": json.loads(row["detected_skills"] or "[]"),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }})
    finally:
        conn.close()


@app.route('/interview/session', methods=['POST'])
def save_interview_session():
    owner_email = session.get('user_email')
    if not owner_email:
        return jsonify({"success": False, "requires_login": True, "message": "Login required to save interview history."}), 401

    data = request.json or {}
    history = data.get("history") or []
    if not isinstance(history, list):
        return jsonify({"error": "Invalid history"}), 400

    row_id = data.get("id")
    title = (data.get("title") or "Mock Interview").strip()[:120]
    question_count = int(data.get("question_count") or 0)
    detected_skills = data.get("detected_skills") or []
    session_id = _get_session_id()
    conn = get_db()
    try:
        c = conn.cursor()
        if row_id:
            where_sql, params = _interview_owner_filter()
            c.execute(
                f"""
                UPDATE interview_sessions
                SET title = ?, history = ?, question_count = ?, detected_skills = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND {where_sql}
                """,
                (
                    title,
                    json.dumps(_to_json_safe(history), ensure_ascii=False),
                    question_count,
                    json.dumps(_to_json_safe(detected_skills), ensure_ascii=False),
                    row_id,
                    *params,
                ),
            )
            if c.rowcount:
                conn.commit()
                return jsonify({"success": True, "id": row_id})

        c.execute(
            """
            INSERT INTO interview_sessions (user_email, session_id, title, history, question_count, detected_skills, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (
                owner_email,
                session_id,
                title,
                json.dumps(_to_json_safe(history), ensure_ascii=False),
                question_count,
                json.dumps(_to_json_safe(detected_skills), ensure_ascii=False),
            ),
        )
        conn.commit()
        return jsonify({"success": True, "id": c.lastrowid})
    finally:
        conn.close()


@app.route('/interview/sessions', methods=['DELETE'])
def delete_interview_sessions():
    where_sql, params = _interview_owner_filter()
    if not where_sql:
        return jsonify({"success": True, "deleted": 0, "requires_login": True})
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute(f"DELETE FROM interview_sessions WHERE {where_sql}", params)
        deleted = c.rowcount
        conn.commit()
        return jsonify({"success": True, "deleted": deleted})
    finally:
        conn.close()


@app.route('/interview/session/<int:session_row_id>', methods=['DELETE'])
def delete_interview_session(session_row_id):
    where_sql, params = _interview_owner_filter()
    if not where_sql:
        return jsonify({"error": "Login required"}), 401
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute(f"DELETE FROM interview_sessions WHERE id = ? AND {where_sql}", (session_row_id, *params))
        deleted = c.rowcount
        conn.commit()
        return jsonify({"success": True, "deleted": deleted})
    finally:
        conn.close()

DASHBOARD_DATA_FILE = os.path.join(os.path.dirname(__file__), 'data', 'dashboard_data.json')

def load_dashboard_data():
    email = session.get('user_email')
    if not email:
        # Support guests via session storage
        guest_data = session.get('guest_dashboard')
        if guest_data:
            return guest_data
        return {
            "kanban": {"saved": [], "applied": [], "interview": [], "offer": []},
            "activity": [],
            "stats": {"scans": 0, "matches": 0}
        }
    
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("""
            SELECT d.* FROM user_dashboards d
            JOIN users u ON d.user_id = u.id
            WHERE u.email = ?
        """, (email,))
        row = c.fetchone()
        if row:
            return {
                "kanban": json.loads(row['kanban_data'] or '{"saved": [], "applied": [], "interview": [], "offer": []}'),
                "activity": json.loads(row['activity_data'] or "[]"),
                "stats": json.loads(row['stats_data'] or '{"scans": 0, "matches": 0}')
            }
        else:
            return {
                "kanban": {"saved": [], "applied": [], "interview": [], "offer": []},
                "activity": [],
                "stats": {"scans": 0, "matches": 0}
            }
    finally:
        conn.close()

def save_dashboard_data(data):
    email = session.get('user_email')
    if not email:
        # Persist guest data in session
        session['guest_dashboard'] = data
        session.modified = True
        return
    
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE email = ?", (email,))
        user = c.fetchone()
        if not user: return
        user_id = user['id']
        
        c.execute("""
            INSERT INTO user_dashboards (user_id, kanban_data, activity_data, stats_data, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                kanban_data=excluded.kanban_data,
                activity_data=excluded.activity_data,
                stats_data=excluded.stats_data,
                updated_at=CURRENT_TIMESTAMP
        """, (
            user_id, 
            json.dumps(data['kanban'], ensure_ascii=False),
            json.dumps(data['activity'], ensure_ascii=False),
            json.dumps(data['stats'], ensure_ascii=False)
        ))
        conn.commit()
    finally:
        conn.close()

def log_activity(atype, title, subtitle):
    data = load_dashboard_data()
    icons = {
        'scan': 'bi-file-earmark-pdf',
        'move': 'bi-arrow-right-circle',
        'interview': 'bi-calendar-check',
        'builder': 'bi-pencil-square',
        'match': 'bi-lightning-charge'
    }
    colors = {
        'scan': 'info',
        'move': 'primary',
        'interview': 'warning',
        'builder': 'success',
        'match': 'danger'
    }
    
    from datetime import datetime
    new_act = {
        "type": atype,
        "title": title,
        "subtitle": subtitle,
        "time": datetime.now().strftime("%I:%M %p, %b %d"),
        "icon": icons.get(atype, 'bi-info-circle'),
        "color": colors.get(atype, 'primary')
    }
    data['activity'].insert(0, new_act)
    data['activity'] = data['activity'][:15] # Keep last 15
    save_dashboard_data(data)

@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')

@app.route('/upload_page')
def upload_page():
    user_state = get_user_state()
    return render_template('pages/upload.html', cv_filename=user_state.get('cv_filename'))

@app.route('/dashboard')
def dashboard():
    return render_template('pages/dashboard.html')

@app.route('/search')
def search_page():
    return render_template('pages/search.html')

@app.route('/cv-builder')
def cv_builder():
    return render_template('pages/cv_builder.html')

@app.route('/results-page')
def results_page():
    return render_template('pages/results.html')

@app.route('/graph-page')
def graph_page():
    return render_template('pages/graph.html')

@app.route('/skills_page')
def skills_page():
    return render_template('pages/skills.html')

@app.route('/stats-page')
def stats_page():
    return render_template('pages/stats.html')

@app.route('/interview-page')
def interview_page():
    return render_template('pages/interview.html')

@app.route('/salary-page')
def salary_page():
    return render_template('pages/salary.html')

# --- Dashboard API ---

@app.route('/api/dashboard')
def get_dashboard_data():
    data = load_dashboard_data()
    # Update stats based on session if needed, or just return persistent ones
    return jsonify(data)

@app.route('/api/kanban/update', methods=['POST'])
def update_kanban_state():
    new_kanban = request.json
    data = load_dashboard_data()
    data['kanban'] = new_kanban
    save_dashboard_data(data)
    return jsonify({'success': True})

@app.route('/api/kanban/add', methods=['POST'])
def add_kanban_item():
    item = request.json # {title, company, loc, status}
    data = load_dashboard_data()
    status = item.get('status', 'saved')
    
    from datetime import datetime
    new_card = {
        "id": "kb_" + datetime.now().strftime("%Y%m%d%H%M%S%f"),
        "title": item.get('title'),
        "company": item.get('company'),
        "loc": item.get('loc', 'Unknown'),
        "date": datetime.now().strftime("%b %d, %Y"),
        "job_id": item.get('job_id'),
        "url": item.get('url')
    }
    
    if status in data['kanban']:
        data['kanban'][status].append(new_card)
        log_activity('move', 'New Application', f"Added {new_card['title']} at {new_card['company']}")
        save_dashboard_data(data)
        return jsonify({'success': True, 'item': new_card})
    else:
        # Fallback if column name doesn't match
        data['kanban']['saved'].append(new_card)
        save_dashboard_data(data)
        return jsonify({'success': True, 'item': new_card})

@app.route('/api/kanban/delete/<col>/<item_id>', methods=['DELETE'])
def delete_kanban_item(col, item_id):
    data = load_dashboard_data()
    if col in data['kanban']:
        original_len = len(data['kanban'][col])
        data['kanban'][col] = [i for i in data['kanban'][col] if i['id'] != item_id]
        if len(data['kanban'][col]) < original_len:
            save_dashboard_data(data)
            return jsonify({'success': True})
    return jsonify({'error': 'Item not found'}), 404

@app.route('/upload', methods=['POST'])
def upload_files():
    user_state = get_user_state()
    """Handle file uploads"""
    user_prob = {}
    try:
        if not app_state.get('is_ready'):
            return jsonify({'error': 'System is still initializing. Please wait a few moments...'}), 503
            
        pdf_file = request.files.get('pdf_file')

        # Check if PDF file is provided
        if not pdf_file:
            return jsonify({'error': 'PDF file required'}), 400
        if not pdf_file.filename.lower().endswith('.pdf'):
            return jsonify({'error': 'Only PDF files are allowed.'}), 400

        # Save PDF temporarily
        pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(pdf_file.filename))
        pdf_file.save(pdf_path)

        try:
            # 1. Load CV text
            cv_text = extract_all_text_from_pdf(pdf_path, verbose=False)
            user_state['cv_text'] = cv_text
            user_state['cv_filename'] = pdf_file.filename

            # 2. Get pre-computed immutable app data
            job_info = app_state['job_info']
            job_nodes = app_state['job_nodes']
            valid_job_nodes = app_state['valid_job_nodes']
            tfidf = app_state['tfidf']
            X = app_state['X']
            IDX = app_state['IDX']
            
            # 3. Create a clean working graph
            G = app_state['G'].copy()
            user_state['current_G'] = G

            # 4. Build user node and extract skills
            USER_ID, user_prob, user_city, user_detail, user_raw2can_map, user_raw2can_best = \
                build_user_node(G, cv_text)

            user_state['USER_ID'] = USER_ID
            user_state['user_prob'] = user_prob
            user_state['user_city'] = user_city
            user_state['user_detail'] = user_detail
            user_state['user_raw2can_map'] = user_raw2can_map
            user_state['user_raw2can_best'] = user_raw2can_best
            user_state['user_role_can'] = infer_role_canonical(cv_text)
            user_exp_min, user_exp_max, _ = parse_year_range(cv_text)
            user_state['user_exp_bucket'] = exp_bucket(user_exp_min, user_exp_max) if user_exp_min is not None else "Exp_Unknown"

            # 5. Transform CV text to TF-IDF
            cv_vec = normalize(tfidf.transform([norm_text(cv_text)]))
            user_state['cv_vec'] = cv_vec

            # 6. Compute user-job match scores
            scores = compute_user_job_scores(
                job_nodes, job_info, user_prob, user_city, user_detail,
                IDX, X, cv_vec, tfidf, user_state['user_role_can'], 
                user_state['user_exp_bucket'], user_raw2can_best, user_raw2can_map,
                cv_text
            )
            user_state['scores'] = scores
            persist_user_state(user_state)

            # 7. Add MATCHES_JOB edges
            for job_node, score, explain in scores:
                G.add_edge(USER_ID, job_node, rel="MATCHES_JOB", score=round(score, 3))

            return jsonify({
                'success': True,
                'jobs_count': len(job_nodes),
                'skills_detected': len(user_prob),
                'user_city': user_city,
                'user_role': user_state['user_role_can'],
                'cv_filename': pdf_file.filename
            })
        finally:
            # Log activity and update stats
            log_activity('scan', 'CV Analyzed', f"Extracted {len(user_prob)} skills from {pdf_file.filename}")
            db_data = load_dashboard_data()
            db_data['stats']['scans'] += 1
            save_dashboard_data(db_data)
            
            if os.path.exists(pdf_path):
                os.remove(pdf_path)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/results')
def results():
    user_state = get_user_state()
    """Display matching results"""
    if user_state.get('scores') is None:
        return jsonify([])

    try:
        top_k = int(request.args.get('top_k', TOPK_USER_JOB))
    except (TypeError, ValueError):
        top_k = TOPK_USER_JOB
    top_k = max(1, min(top_k, 50))

    results_data = []
    for rank, (j, sc, ex) in enumerate(user_state['scores'][:top_k], start=1):
        info = app_state['job_info'][j]
        job_title = short_label(app_state['job_info'][j]['title'], 90)
        components = ex.get('components', {}) if isinstance(ex, dict) else {}
        evidence = ex.get('evidence', {}) if isinstance(ex, dict) else {}
        results_data.append({
            'rank': rank,
            'id': j,
            'job_id': info.get('job_id', j),
            'score': sc,
            'title': job_title,
            'full_title': info['title'],
            'city': info['city'],
            'company': info.get('company', 'N/A'),
            'url': info['url'],
            'source': info.get('source_file', ''),
            'components': components,
            'matched_count': len(evidence.get('skill', {}).get('matched_skills', [])) if isinstance(evidence.get('skill'), dict) else 0,
            'missing_count': len(evidence.get('skill', {}).get('missing_skills', [])) if isinstance(evidence.get('skill'), dict) else 0,
        })

    return jsonify(results_data)

@app.route('/api/cv-full')
def cv_full():
    user_state = get_user_state()
    """Return full extracted CV text and structured info"""
    if not app_state.get('is_ready'):
        return jsonify({'active': False, 'initializing': True})

    if user_state.get('cv_text') is None:
        return jsonify({'active': False})
    
    cv_text = user_state['cv_text']
    
    # Extract structured info
    email_match = re.search(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', cv_text)
    phone_match = re.search(r'(?:\+84|0)\s*\d[\d\s.\-]{7,12}', cv_text)
    
    user_prob = user_state.get('user_prob', {})
    skills_list = []
    for s, p in user_prob.items():
        skills_list.append({
            'name': s,
            'prob': round(p * 100, 1),
            'is_core': s in CORE_SKILLS_CANON
        })
    
    # Sort skills by probability
    skills_list.sort(key=lambda x: x['prob'], reverse=True)

    return jsonify({
        'active': True,
        'cv_text': cv_text,
        'char_count': len(cv_text),
        'line_count': len(cv_text.split('\n')),
        'role': user_state.get('user_role_can', 'Unknown'),
        'city': user_state.get('user_city', 'Unknown'),
        'email': email_match.group(0) if email_match else '',
        'phone': re.sub(r'\s+', '', phone_match.group(0)) if phone_match else '',
        'skills': [s['name'] for s in skills_list[:20]], # for backward compatibility
        'detailed_skills': skills_list,
        'skills_count': len(skills_list),
        'core_skills_count': sum(1 for s in skills_list if s['is_core']),
        'filename': user_state.get('cv_filename', ''),
    })


SKILL_ROADMAP_LIBRARY = {
    "Power BI": {
        "category": "Data Visualization",
        "why": "Power BI is commonly required for analyst roles because it turns raw data into dashboards and KPIs.",
        "tasks": ["Import and clean a CSV dataset", "Create bar/line/KPI visuals", "Learn basic DAX measures"],
        "project": "Build a sales performance dashboard with revenue, growth, and top products.",
    },
    "Tableau": {
        "category": "Data Visualization",
        "why": "Tableau helps present business insights visually and is often requested in BI/Data Analyst jobs.",
        "tasks": ["Connect to a sample dataset", "Create interactive filters", "Publish a dashboard story"],
        "project": "Create a customer segmentation dashboard.",
    },
    "SQL": {
        "category": "Database",
        "why": "SQL is a core skill for querying, joining, and aggregating business data.",
        "tasks": ["Practice SELECT/JOIN/GROUP BY", "Solve 20 query exercises", "Write analysis queries for a mini dataset"],
        "project": "Analyze orders and customers with joins and aggregate reports.",
    },
    "Python": {
        "category": "Programming",
        "why": "Python is useful for automation, data processing, scripting, and machine learning workflows.",
        "tasks": ["Review core syntax", "Practice pandas data cleaning", "Create charts from a CSV dataset"],
        "project": "Clean and analyze job salary data with pandas.",
    },
    "Excel": {
        "category": "Productivity/Data",
        "why": "Excel remains a core business analysis tool for reporting, pivots, and quick data validation.",
        "tasks": ["Practice PivotTable", "Use XLOOKUP/VLOOKUP", "Build a KPI summary sheet"],
        "project": "Create a monthly business report workbook.",
    },
    "Docker": {
        "category": "DevOps",
        "why": "Docker shows that you can package and run applications consistently across environments.",
        "tasks": ["Write a Dockerfile", "Build and run a local image", "Use docker compose for app + database"],
        "project": "Containerize this Flask job matching app.",
    },
    "AWS": {
        "category": "Cloud",
        "why": "Cloud knowledge helps candidates deploy and operate production applications.",
        "tasks": ["Learn EC2/S3 basics", "Deploy a small web app", "Document deployment steps"],
        "project": "Deploy a Flask demo app to a cloud VM.",
    },
    "React": {
        "category": "Frontend",
        "why": "React is a common frontend requirement for modern web application roles.",
        "tasks": ["Build components", "Manage state", "Call backend APIs and render results"],
        "project": "Build a job result dashboard consuming the Flask APIs.",
    },
    "Communication": {
        "category": "Soft Skill",
        "why": "Communication improves interviews and teamwork, especially when explaining technical decisions.",
        "tasks": ["Practice STAR answers", "Summarize one project in 90 seconds", "Prepare questions for interviewers"],
        "project": "Record a short project walkthrough and improve clarity.",
    },
}


def _default_roadmap_for_skill(skill_name):
    return {
        "category": "Professional Skill",
        "why": f"{skill_name} appears in this job's requirements and can improve your match score.",
        "tasks": [
            f"Learn the fundamentals of {skill_name}",
            f"Complete one hands-on exercise using {skill_name}",
            f"Add a measurable {skill_name} project or bullet point to your CV",
        ],
        "project": f"Build a small portfolio task that demonstrates {skill_name}.",
    }


def _build_skill_roadmap(missing_skills, current_skills=None, current_score=0.0, limit=5):
    current_skills = set(current_skills or [])
    roadmap = []
    for idx, item in enumerate((missing_skills or [])[:limit], start=1):
        skill_name = item.get('name') if isinstance(item, dict) else str(item)
        if not skill_name or skill_name in current_skills:
            continue
        template = SKILL_ROADMAP_LIBRARY.get(skill_name, _default_roadmap_for_skill(skill_name))
        roadmap.append({
            "week": idx,
            "skill": skill_name,
            "category": template["category"],
            "why": template["why"],
            "tasks": template["tasks"],
            "project_output": template["project"],
            "cv_update": f"Add {skill_name} to Skills and describe the related project with measurable results.",
            "search_url": f"https://www.google.com/search?q=learn+{skill_name.replace(' ', '+')}+project",
        })

    expected = min(0.98, float(current_score or 0.0) + 0.04 * len(roadmap))
    return {
        "current_match_score": round(float(current_score or 0.0), 3),
        "expected_score_after_learning": round(expected, 3),
        "roadmap": roadmap,
    }


def _get_job_detail_data(job_id):
    user_state = get_user_state()
    """Helper to get detailed job information for both API and template"""
    try:
        j = None
        sc = 0.0
        ex = {'components': {}}
        
        # 1. Try treating as index in scores
        scores = user_state.get('scores') or []
        try:
            idx = int(job_id)
            if idx < len(scores):
                j, sc, ex = scores[idx]
        except (ValueError, TypeError):
            pass

        # 2. Try searching by job node ID in the scores list
        if j is None and scores:
            for sj, ssc, sex in scores:
                if str(sj) == str(job_id):
                    j, sc, ex = sj, ssc, sex
                    break

        # 3. Try treating as actual job ID from app_state
        if j is None:
            if job_id in app_state.get('job_info', {}):
                j = job_id
            else:
                # Search by job_id attribute in job_info
                for node_id, info in app_state.get('job_info', {}).items():
                    if str(info.get('job_id')) == str(job_id):
                        j = node_id
                        break
        
        if j is None:
            return None, "Job not found"

        job_info = app_state['job_info'][j]
        job_prob = job_info.get("prob_skills", {})

        # Compute match score if not already provided (e.g. from search)
        if sc == 0.0 and user_state.get('user_prob') and app_state.get('is_ready'):
            try:
                from scoring.user_job_score import user_job_score
                
                cv_vec = user_state.get('cv_vec')
                if cv_vec is None and user_state.get('cv_text'):
                    # Reconstruct vector if session was restored from DB
                    cv_vec = normalize(app_state['tfidf'].transform([norm_text(user_state['cv_text'])]))
                
                if cv_vec is not None:
                    sc, ex = user_job_score(
                        user_state.get('user_prob'),
                        user_state.get('user_city'),
                        user_state.get('user_detail'),
                        j,
                        app_state['job_info'],
                        app_state['IDX'],
                        app_state['X'],
                        cv_vec,
                        app_state['tfidf'],
                        user_state.get('user_role_can', 'general'),
                        user_state.get('user_exp_bucket', 'Exp_Unknown'),
                        user_raw2can_best=user_state.get('user_raw2can_best'),
                        user_raw2can_map=user_state.get('user_raw2can_map'),
                        cv_domain="general"
                    )
            except Exception as e_score:
                print(f"[ERROR] Recalculating score failed: {e_score}")
                pass

        if user_state.get('user_raw2can_best'):
            user_prob_max_raw = {
                canon: float(p)
                for canon, (_, p) in user_state['user_raw2can_best'].items()
                if isinstance(p, (int, float))
            }
        else:
            user_prob_max_raw = user_state.get('user_prob') or {}

        xai = explain_user_job(user_prob_max_raw, job_prob, 
                              user_raw2can=user_state.get('user_raw2can_map'), 
                              job_raw2can=job_info.get('raw2can'))

        detail = {
            'id': job_info.get('job_id', job_id),
            'node_id': j,
            'job_id': job_info.get('job_id', job_id),
            'source': job_info.get('source_file', ''),
            'title': job_info['title'],
            'company': job_info.get('company', 'N/A'),
            'city': job_info['city'],
            'url': job_info['url'],
            'description': _clean_job_text(job_info.get('description', '')),
            'requirements': _clean_job_text(job_info.get('requirements', '')),
            'benefits': _clean_job_text(job_info.get('benefits', '')),
            'score': sc,
            'components': ex.get('components', {}),
            'skill_coverage': f"{xai['components']['skill_coverage']*100:.1f}%",
            'matched_skills': xai['evidence']['matched_skills'][:15],
            'missing_skills': [
                {
                    'name': s['skill'],
                    'tip': f"Focus on {s['skill']} to improve your profile.",
                    'url': f"https://www.google.com/search?q=learn+{s['skill']}+online+course"
                } for s in xai['evidence']['missing_skills'][:10]
            ],
            'ai_insight': _generate_ai_insight(sc, xai['evidence']['matched_skills'])
        }
        detail['roadmap'] = _build_skill_roadmap(
            detail['missing_skills'],
            current_skills=(user_state.get('user_prob') or {}).keys(),
            current_score=sc,
            limit=5
        )
        return detail, None

    except Exception as e:
        import traceback
        traceback.print_exc()
        return None, str(e)

def _generate_ai_insight(score, matched_skills):
    """Generate dynamic AI insight based on match score and skills"""
    if score >= 0.85:
        base = "Bạn là ứng viên rất phù hợp với vị trí này."
    elif score >= 0.65:
        base = "Bạn là ứng viên tiềm năng cho vị trí này."
    elif score >= 0.45:
        base = "Bạn có nền tảng phù hợp cho vị trí này, nhưng vẫn còn một số khoảng trống cần cải thiện."
    else:
        base = "Vị trí này có thể hơi thách thức, nhưng các kỹ năng cốt lõi của bạn vẫn có liên quan."
    
    skill_part = ""
    if matched_skills:
        top_skill = matched_skills[0]
        skill_name = top_skill.get('skill', top_skill) if isinstance(top_skill, dict) else top_skill
        skill_part = f" Kinh nghiệm với {skill_name} là lợi thế quan trọng."
        
    return f"{base}{skill_part} Hãy nhấn mạnh khả năng thích nghi và tinh thần học thêm các yêu cầu còn thiếu."


def _clean_job_text(value):
    """Decode HTML entities and normalize noisy whitespace from job-board text."""
    text = html.unescape(str(value or ""))
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _translation_cache_key(job_id, field, text):
    return f"{job_id}:{field}:{hash(text)}"


def _translate_job_text_to_vi(job_id, field, text):
    cleaned = _clean_job_text(text)
    if not cleaned:
        return ""

    cache_key = _translation_cache_key(job_id, field, cleaned)
    if cache_key in JOB_TRANSLATION_CACHE:
        return JOB_TRANSLATION_CACHE[cache_key]

    client = get_ollama_client()
    ok, message = client.is_available(timeout=2)
    if not ok:
        raise RuntimeError(message or "Ollama is not available")

    messages = [
        {
            "role": "system",
            "content": (
                "Bạn là biên dịch viên tuyển dụng. Dịch nội dung tin tuyển dụng sang tiếng Việt tự nhiên, dễ hiểu cho ứng viên Việt Nam. "
                "Giữ nguyên tên công nghệ, kỹ năng, framework, tên công ty, địa danh, số liệu, mức lương và thuật ngữ viết tắt như Java, Python, SQL, API, R&D, RESTful. "
                "Không thêm nhận xét, không tóm tắt, không bịa thêm thông tin. Chỉ trả về bản dịch."
            ),
        },
        {
            "role": "user",
            "content": cleaned[:6000],
        },
    ]
    translated = client.chat(messages, timeout=90, temperature=0.1).strip()
    if not translated:
        raise RuntimeError("Empty translation from Ollama")

    JOB_TRANSLATION_CACHE[cache_key] = translated
    return translated


def _fallback_natural_explanation(detail):
    matched = [
        s.get('skill') if isinstance(s, dict) else str(s)
        for s in detail.get('matched_skills', [])[:5]
    ]
    missing = [
        s.get('name') if isinstance(s, dict) else str(s)
        for s in detail.get('missing_skills', [])[:5]
    ]
    score = round(float(detail.get('score') or 0.0) * 100)
    parts = [
        f"Công việc {detail.get('title')} tại {detail.get('company')} có mức độ phù hợp khoảng {score}%.",
    ]
    if matched:
        parts.append(f"Điểm mạnh chính của CV là các kỹ năng: {', '.join(matched)}.")
    if missing:
        parts.append(f"Để tăng điểm phù hợp, ứng viên nên bổ sung: {', '.join(missing)}.")
    parts.append("Nên ưu tiên đưa các dự án có kết quả đo lường được vào CV và luyện trả lời phỏng vấn theo STAR.")
    return " ".join(parts)


def _build_explanation_prompt(detail):
    components = detail.get('components') or {}
    matched = [
        {
            "ky_nang": s.get("skill"),
            "do_tin_cay_trong_cv": s.get("user_prob"),
            "muc_do_quan_trong_trong_job": s.get("job_prob"),
        }
        for s in detail.get('matched_skills', [])[:8]
        if isinstance(s, dict)
    ]
    missing = [
        s.get("name") if isinstance(s, dict) else str(s)
        for s in detail.get('missing_skills', [])[:8]
    ]
    roadmap = detail.get('roadmap', {}).get('roadmap', [])[:3]
    component_labels = {
        "skill": "ky_nang",
        "text": "noi_dung",
        "location": "dia_diem",
        "role": "vai_tro",
        "experience": "kinh_nghiem",
        "salary": "luong",
    }
    facts = {
        "chuc_danh": detail.get("title"),
        "cong_ty": detail.get("company"),
        "dia_diem": detail.get("city"),
        "diem_phu_hop_phan_tram": round(float(detail.get("score") or 0.0) * 100, 1),
        "diem_thanh_phan": {
            component_labels.get(k, k): v
            for k, v in components.items()
        },
        "ky_nang_phu_hop": matched,
        "ky_nang_con_thieu": missing,
        "lo_trinh_goi_y": roadmap,
    }
    return [
        {
            "role": "system",
            "content": (
                "Bạn là trợ lý hướng nghiệp viết bằng tiếng Việt. Chỉ được dựa trên FACTS được cung cấp. "
                "Không bịa thêm điểm số, kỹ năng, công ty hoặc yêu cầu mới. "
                "Không dùng nhãn tiếng Anh như Job Title, Company, Location, Skill Gap. "
                "Viết ngắn gọn, rõ ràng, phù hợp cho ứng viên đọc trên web."
            ),
        },
        {
            "role": "user",
            "content": (
                "Hãy giải thích vì sao việc làm này phù hợp/chưa phù hợp và đưa ra lời khuyên cải thiện CV.\n"
                "Trình bày bằng tiếng Việt có dấu với 4 phần: Tổng quan, Điểm mạnh, Khoảng trống kỹ năng, Việc nên làm tiếp theo.\n"
                "Khi nhắc đến dữ liệu, hãy diễn giải tự nhiên bằng tiếng Việt, không chép lại tên khóa JSON tiếng Anh.\n"
                f"DỮ LIỆU:\n{json.dumps(facts, ensure_ascii=False, indent=2)}"
            ),
        },
    ]

@app.route('/job/<job_id>')
def job_detail_api(job_id):
    """API endpoint for job details (JSON)"""
    detail, error = _get_job_detail_data(job_id)
    if error:
        status_code = 404 if "not found" in error.lower() else 400
        return jsonify({'error': error}), status_code
    return jsonify(detail)

@app.route('/job-detail/<job_id>')
def job_detail_page(job_id):
    """Render a dedicated job detail page"""
    detail, error = _get_job_detail_data(job_id)
    if error:
        # Check if error is job not found
        if "not found" in str(error).lower():
            return render_template('pages/job_detail.html', error="Job Not Found", job=None), 404
        return render_template('index.html', error=error)
    return render_template('pages/job_detail.html', job=detail)


@app.route('/api/roadmap/job/<path:job_id>')
def job_roadmap(job_id):
    """Return a practical missing-skill roadmap for one job."""
    detail, error = _get_job_detail_data(job_id)
    if error:
        status_code = 404 if "not found" in str(error).lower() else 400
        return jsonify({'success': False, 'error': error}), status_code
    return jsonify({
        'success': True,
        'job_id': detail.get('job_id'),
        'title': detail.get('title'),
        'company': detail.get('company'),
        'matched_skills': detail.get('matched_skills', []),
        'missing_skills': detail.get('missing_skills', []),
        'roadmap': detail.get('roadmap', {}),
    })


@app.route('/api/translate/job/<path:job_id>', methods=['POST'])
def translate_job_detail(job_id):
    """Translate the raw job posting fields to Vietnamese using local Ollama."""
    detail, error = _get_job_detail_data(job_id)
    if error:
        status_code = 404 if "not found" in str(error).lower() else 400
        return jsonify({'success': False, 'error': error}), status_code

    requested_fields = (request.get_json(silent=True) or {}).get('fields')
    allowed_fields = ['description', 'requirements', 'benefits']
    fields = [f for f in (requested_fields or allowed_fields) if f in allowed_fields]

    try:
        translated = {
            field: _translate_job_text_to_vi(detail.get('job_id') or job_id, field, detail.get(field, ''))
            for field in fields
            if detail.get(field)
        }
        return jsonify({
            'success': True,
            'source': 'ollama',
            'model': get_ollama_client().model_name,
            'translations': translated,
        })
    except Exception as exc:
        return jsonify({
            'success': False,
            'source': 'original',
            'error': str(exc),
        }), 503


@app.route('/api/explain/job/<path:job_id>', methods=['GET', 'POST'])
def explain_job_with_ollama(job_id):
    """Generate a natural-language explanation using Ollama with safe fallback."""
    detail, error = _get_job_detail_data(job_id)
    if error:
        status_code = 404 if "not found" in str(error).lower() else 400
        return jsonify({'success': False, 'error': error}), status_code

    user_state = get_user_state()
    fallback = _fallback_natural_explanation(detail)
    retrieved_payload = {"retrieved_jobs": [], "source": "not_attempted", "error": None}
    try:
        retrieved_payload = retrieve_related_jobs_for_selected_jd(
            detail.get('node_id') or detail.get('job_id') or job_id,
            user_state.get('cv_text') or "",
            top_k=5,
        )
        app.logger.info(
            "[rag_explain] job_id=%s source=%s retrieved=%s error=%s",
            detail.get('job_id') or job_id,
            retrieved_payload.get('source'),
            len(retrieved_payload.get('retrieved_jobs') or []),
            retrieved_payload.get('error'),
        )
    except Exception as exc:
        app.logger.warning("[rag_explain] retrieval failed: %s", exc)
        retrieved_payload = {"retrieved_jobs": [], "source": "error", "error": str(exc)}

    client = get_ollama_client()
    ok, message = client.is_available(timeout=2)
    if not ok:
        return jsonify({
            'success': True,
            'source': 'fallback',
            'ollama_available': False,
            'ollama_message': message,
            'explanation': fallback,
            'rag': {
                'source': retrieved_payload.get('source'),
                'retrieved_count': len(retrieved_payload.get('retrieved_jobs') or []),
                'error': retrieved_payload.get('error'),
            },
        })

    try:
        messages = build_rag_explanation_messages(detail, user_state, retrieved_payload)
        explanation = client.chat(messages, timeout=90, temperature=0.15)
        if not explanation:
            explanation = fallback
            source = 'fallback_empty_ollama'
        else:
            source = 'rag_ollama'
        return jsonify({
            'success': True,
            'source': source,
            'model': client.model_name,
            'explanation': explanation,
            'rag': {
                'source': retrieved_payload.get('source'),
                'retrieved_count': len(retrieved_payload.get('retrieved_jobs') or []),
                'error': retrieved_payload.get('error'),
            },
        })
    except Exception as exc:
        app.logger.warning("[rag_explain] ollama failed, using fallback: %s", exc)
        return jsonify({
            'success': True,
            'source': 'fallback_error',
            'ollama_available': True,
            'ollama_message': str(exc),
            'explanation': fallback,
            'rag': {
                'source': retrieved_payload.get('source'),
                'retrieved_count': len(retrieved_payload.get('retrieved_jobs') or []),
                'error': retrieved_payload.get('error'),
            },
        })

@app.route('/user-skills')
def user_skills():
    user_state = get_user_state()
    """Get detected user skills"""
    skills = []
    if user_state.get('user_prob') is None:
        return jsonify([])
    for k, v in sorted(user_state['user_prob'].items(), key=lambda x: x[1], reverse=True):
        core_tag = "CORE" if k in CORE_SKILLS_CANON else ""
        skills.append({
            'name': k,
            'probability': float(v),
            'is_core': k in CORE_SKILLS_CANON,
            'tag': "CORE" if k in CORE_SKILLS_CANON else ""
        })

    return jsonify(skills)


@app.route('/statistics')
def statistics():
    user_state = get_user_state()
    """Get dataset statistics"""
    if not app_state.get('is_ready') or not app_state.get('job_nodes') or not app_state.get('job_info'):
        return jsonify({
            'initializing': True,
            'total_jobs': 0,
            'user_skills': len(user_state.get('user_prob') or {}),
            'avg_job_skills': 0,
            'median_job_skills': 0,
            'min_job_skills': 0,
            'max_job_skills': 0,
            'message': 'Job database is not ready. Check configured Excel job files and startup logs.'
        }), 503

    job_nodes = app_state['job_nodes']
    job_info = app_state['job_info']

    # Calculate stats
    Cj_sizes = [len(job_info[j]["prob_skills"]) for j in job_nodes if j in job_info]
    Cj_sizes = np.array(Cj_sizes)
    if Cj_sizes.size == 0:
        return jsonify({
            'total_jobs': len(job_nodes),
            'user_skills': len(user_state.get('user_prob') or {}),
            'avg_job_skills': 0,
            'median_job_skills': 0,
            'min_job_skills': 0,
            'max_job_skills': 0,
        })

    stats = {
        'total_jobs': len(job_nodes),
        'user_skills': len(user_state.get('user_prob') or {}),
        'avg_job_skills': round(Cj_sizes.mean(), 3),
        'median_job_skills': round(np.median(Cj_sizes), 3),
        'min_job_skills': int(Cj_sizes.min()),
        'max_job_skills': int(Cj_sizes.max()),
    }

    return jsonify(stats)

# @app.route('/graph')
# def graph_data():
    # user_state = get_user_state()
    # user_state = get_user_state()
    # user_state = get_user_state()
#     """Get graph visualization data"""
#     # Ensure the graph is available and the CV has been processed
#     if state['G'] is None or user_state['cv_text'] is None:
#         return jsonify({'error': 'No graph available. Please upload a CV first.'}), 400

#     try:
#         # Use H from state
#         H = state['G']
        
#         # Limit graph size for visualization (top nodes)
#         if len(H.nodes()) > 200:
#             # Get user node and top job nodes
#             user_nodes = [n for n in H.nodes() if H.nodes[n].get('ntype') == 'User']
#             job_nodes = [n for n in H.nodes() if H.nodes[n].get('ntype') == 'JobPosting']
#             skill_nodes = [n for n in H.nodes() if H.nodes[n].get('ntype') in ['Skill', 'SkillRaw']]
            
#             # Take sample
#             selected_jobs = job_nodes[:30]  # Top 30 jobs
#             selected_skills = skill_nodes[:50]  # Top 50 skills
#             selected_nodes = user_nodes + selected_jobs + selected_skills
            
#             # Create subgraph
#             H_sub = H.subgraph(selected_nodes).copy()
#         else:
#             H_sub = H
        
#         # Convert to JSON format for visualization
#         data = json_graph.node_link_data(H_sub)
        
#         # Add additional info
#         graph_info = {
#             'nodes': len(H_sub.nodes()),
#             'edges': len(H_sub.edges()),
#             'total_nodes': len(H.nodes()),
#             'total_edges': len(H.edges()),
#             'data': data
#         }
        
#         return jsonify(graph_info)
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500
@app.route('/graph')
def graph_data():
    user_state = get_user_state()
    """Get focused knowledge graph data for visualization.
    Requires CV upload first to populate user node + MATCHES_JOB edges.
    Returns nodes/links with pre-computed positions.
    """
    # More specific state checks
    if user_state.get('cv_text') is None:
        return jsonify({'error': 'No CV uploaded yet. Please upload your CV first to generate the knowledge graph.'}), 400
    if user_state.get('USER_ID') is None:
        return jsonify({'error': 'User node not created. CV processing incomplete.'}), 400
    if user_state.get('current_G') is None:
        return jsonify({'error': 'Graph state is not available after restart. Please re-upload your CV to regenerate graph context.'}), 400

    try:
        import logging
        logging.basicConfig(level=logging.INFO)
        logger = logging.getLogger(__name__)
        
        G = user_state['current_G']
        USER_ID = user_state['USER_ID']  # Safe now due to prior checks

        if USER_ID not in G:
            return jsonify({'error': 'User node missing in graph context. Please re-upload your CV.'}), 400

        logger.info(f"Generating graph for USER_ID={USER_ID}, G.nodes={len(G.nodes())}")
        
        # Center on user node
        center_node = USER_ID

        # --- build focus subgraph (logic chuẩn của bạn)
        H = build_strict_user_job_graph(
            G,
            user_node=USER_ID,
            topk=TOPK_USER_JOB
        )

        # --- layout
        from visualization.graph_visualization import clean_focus_layout
        pos = clean_focus_layout(H, center_node)

        # --- serialize nodes
        nodes = []
        for n in H.nodes():
            x, y = pos.get(n, (0.0, 0.0))
            nodes.append({
                "id": n,
                "label": H.nodes[n].get("label", ""),
                "ntype": H.nodes[n].get("ntype", "Other"),
                "x": float(x),
                "y": float(y)
            })

        # --- serialize edges
        links = []
        for u, v, d in H.edges(data=True):
            links.append({
                "source": u,
                "target": v,
                "rel": d.get("rel"),
                "score": d.get("score"),
                "prob": d.get("prob")
            })

        return jsonify({
            "nodes": nodes,
            "links": links,
            "nodes_count": len(nodes),
            "links_count": len(links),
            "total_nodes": len(G.nodes()),
            "total_edges": len(G.edges())
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

def process_graph(H, center_node, max_nodes=200):
    """Process the graph and generate layout positions"""
    try:
        # Validate center_node
        if center_node not in H:
            raise ValueError("Invalid center node")

        # Focus on the neighborhood of the center node
        neighborhood = set(H.neighbors(center_node))
        neighborhood.add(center_node)

        # Limit the number of nodes for visualization
        if len(neighborhood) > max_nodes:
            neighborhood = set(list(neighborhood)[:max_nodes])

        # Create a subgraph for the neighborhood
        H_sub = H.subgraph(neighborhood).copy()

        # Generate layout
        pos = nx.spring_layout(H_sub, k=0.15, iterations=20)

        return pos
    except Exception as e:
        raise RuntimeError(f"Error processing graph: {e}")

def _analyze_response(user_msg, cv_skills):
    """
    Smart NLP analysis of user's interview response.
    Returns dict with: mentioned_skills, mentioned_tools, sentiment_keywords,
    word_count, has_example, has_numbers, depth_score
    """
    import re
    msg_lower = user_msg.lower()
    words = msg_lower.split()
    word_count = len(words)

    # 1. Detect skills mentioned (match against CV skill list + common tech)
    common_tech = [
        'python', 'java', 'javascript', 'typescript', 'react', 'angular', 'vue',
        'node', 'django', 'flask', 'fastapi', 'spring', 'docker', 'kubernetes',
        'aws', 'azure', 'gcp', 'sql', 'nosql', 'mongodb', 'postgresql', 'mysql',
        'redis', 'kafka', 'tensorflow', 'pytorch', 'scikit-learn', 'pandas',
        'numpy', 'spark', 'hadoop', 'airflow', 'git', 'ci/cd', 'jenkins',
        'linux', 'api', 'rest', 'graphql', 'microservices', 'agile', 'scrum',
        'machine learning', 'deep learning', 'nlp', 'computer vision', 'ai',
        'data science', 'data engineering', 'devops', 'cloud', 'html', 'css',
        'c++', 'c#', 'go', 'rust', 'kotlin', 'swift', 'r', 'matlab',
        'tableau', 'power bi', 'excel', 'figma', 'jira', 'confluence'
    ]
    all_skills = set(s.lower() for s in cv_skills) | set(common_tech)
    
    mentioned_skills = []
    for skill in all_skills:
        if skill in msg_lower:
            mentioned_skills.append(skill)
    
    # 2. Detect action/result keywords (STAR method indicators)
    action_words = ['built', 'created', 'developed', 'designed', 'implemented',
                    'led', 'managed', 'optimized', 'improved', 'reduced', 'increased',
                    'automated', 'deployed', 'launched', 'migrated', 'refactored',
                    'solved', 'fixed', 'analyzed', 'trained', 'mentored',
                    'xây dựng', 'phát triển', 'thiết kế', 'tối ưu', 'cải thiện',
                    'triển khai', 'quản lý', 'dẫn dắt', 'giải quyết', 'tạo']
    found_actions = [w for w in action_words if w in msg_lower]
    
    # 3. Detect if they gave a concrete example
    example_markers = ['for example', 'for instance', 'such as', 'specifically',
                       'in one project', 'at my', 'when i', 'i once', 'last year',
                       'ví dụ', 'cụ thể', 'trong dự án', 'tại công ty', 'khi tôi']
    has_example = any(m in msg_lower for m in example_markers)
    
    # 4. Detect numbers/metrics (shows quantitative thinking)
    has_numbers = bool(re.search(r'\d+', user_msg))
    number_context = re.findall(r'(\d+\s*(?:%|percent|users|customers|months|years|team|people|projects|hours|days|times|x|gb|tb|ms|seconds|năm|tháng|người|dự án))', msg_lower)
    
    # 5. Detect STAR Method components
    star_analysis = {
        'S': bool(re.search(r'\b(at|in|when|during|tại|khi|trong khi|ở)\b.*\b(project|company|company|team|time|dự án|công ty|đội)\b', msg_lower)),
        'T': bool(re.search(r'\b(task|goal|objective|aim|responsibility|nhiệm vụ|mục tiêu|trách nhiệm)\b', msg_lower)),
        'A': len(found_actions) >= 2,
        'R': bool(re.search(r'\b(result|outcome|achieved|success|delivered|kết quả|đạt được|thành công)\b', msg_lower)) or has_numbers
    }
    
    # 6. Sentiment / confidence keywords
    positive_words = ['passionate', 'love', 'enjoy', 'excited', 'proud', 'achieved',
                      'successful', 'thích', 'đam mê', 'tự hào', 'thành công']
    negative_words = ['struggle', 'difficult', 'challenge', 'hard', 'failed', 'issue', 'problem',
                      'khó', 'thử thách', 'thất bại', 'vấn đề', 'trở ngại']
    has_positive = any(w in msg_lower for w in positive_words)
    has_challenge = any(w in msg_lower for w in negative_words)
    
    # 7. Calculate scores
    depth = 0
    depth += min(word_count / 2, 25)           # Max 25 pts for length
    depth += len(mentioned_skills) * 10         # 10 pts per skill
    depth += len(found_actions) * 5             # 5 pts per action
    depth += 15 if has_example else 0           # 15 pts for example
    depth += 10 if has_numbers else 0           # 10 pts for numbers
    
    # STAR bonus
    star_score = sum(star_analysis.values()) * 10 # Max 40 pts
    depth += star_score
    depth = min(int(depth), 100)
    
    return {
        'mentioned_skills': mentioned_skills[:5],
        'found_actions': found_actions[:4],
        'word_count': word_count,
        'has_example': has_example,
        'has_numbers': has_numbers,
        'number_context': number_context[:3],
        'has_positive': has_positive,
        'has_challenge': has_challenge,
        'depth_score': depth,
        'star_analysis': star_analysis
    }


def _build_acknowledgment(analysis, user_msg):
    """
    Build a contextual acknowledgment sentence based on response analysis.
    Returns (english, vietnamese) tuple.
    """
    import random
    skills = analysis['mentioned_skills']
    actions = analysis['found_actions']
    depth = analysis['depth_score']
    word_count = analysis['word_count']
    
    en_parts = []
    vi_parts = []
    
    # --- Depth-based opening ---
    if word_count < 10:
        en_parts.append(random.choice([
            "I'd love to hear more detail.",
            "Could you expand on that a bit?",
            "That's a start — can you elaborate further?"
        ]))
        vi_parts.append("Tôi muốn nghe thêm chi tiết.")
    elif depth >= 70:
        en_parts.append(random.choice([
            "That's an excellent, detailed response!",
            "Very thorough answer — I'm impressed!",
            "Outstanding level of detail!"
        ]))
        vi_parts.append("Câu trả lời rất chi tiết và xuất sắc!")
    elif depth >= 40:
        en_parts.append(random.choice([
            "That's a solid answer.",
            "Good explanation!",
            "Thank you for sharing that."
        ]))
        vi_parts.append("Câu trả lời tốt!")
    else:
        en_parts.append(random.choice([
            "Thank you for your response.",
            "I appreciate you sharing that.",
            "Interesting perspective."
        ]))
        vi_parts.append("Cảm ơn câu trả lời của bạn.")
    
    # --- Skill acknowledgment ---
    if skills:
        if len(skills) >= 3:
            skill_str = ', '.join(f"**{s}**" for s in skills[:3])
            en_parts.append(f"I notice you're well-versed in {skill_str} — that's a strong combination.")
            vi_parts.append(f"Tôi nhận thấy bạn thành thạo {skill_str} — đó là sự kết hợp mạnh mẽ.")
        elif len(skills) >= 1:
            en_parts.append(f"Your experience with **{skills[0]}** is clearly relevant here.")
            vi_parts.append(f"Kinh nghiệm của bạn với **{skills[0]}** rõ ràng rất phù hợp.")
    
    # --- Action verb acknowledgment ---
    if actions and len(actions) >= 2:
        en_parts.append("I can see you've taken real ownership in your work.")
        vi_parts.append("Tôi thấy bạn đã thực sự chủ động trong công việc.")
    
    # --- Example/numbers acknowledgment ---
    if analysis['has_example'] and analysis['has_numbers']:
        en_parts.append("The concrete example with metrics really strengthens your answer.")
        vi_parts.append("Ví dụ cụ thể với số liệu thực sự làm câu trả lời thuyết phục hơn.")
    elif analysis['has_example']:
        en_parts.append("Great use of a specific example to illustrate your point.")
        vi_parts.append("Sử dụng ví dụ cụ thể rất tốt để minh họa.")
    elif analysis['has_numbers']:
        en_parts.append("I like that you quantified your impact — that shows strong analytical thinking.")
        vi_parts.append("Tôi thích việc bạn đưa ra con số — điều đó thể hiện tư duy phân tích tốt.")
    
    # --- STAR Method coaching ---
    star = analysis.get('star_analysis', {})
    if not all(star.values()) and word_count > 20:
        missing = [k for k, v in star.items() if not v]
        labels = {'S': 'Situation', 'T': 'Task', 'A': 'Action', 'R': 'Result'}
        missing_labels = [labels[m] for m in missing]
        
        if 'R' in missing:
            en_parts.append("💡 **Tip**: Don't forget to mention the **Result** or impact of your actions.")
            vi_parts.append("💡 **Mẹo**: Đừng quên nhắc đến **Kết quả** hoặc tác động từ hành động của bạn.")
        elif 'A' in missing:
            en_parts.append("💡 **Tip**: I'd love to hear more about the specific **Actions** you personally took.")
            vi_parts.append("💡 **Mẹo**: Tôi muốn nghe thêm về những **Hành động** cụ thể mà bạn đã trực tiếp thực hiện.")
    
    en = ' '.join(en_parts)
    vi = ' '.join(vi_parts)
    return en, vi


# ── Question bank organized by category ──
INTERVIEW_QUESTIONS = {
    'intro': {
        'en': "To start, could you please introduce yourself and highlight how your experience fits this position?",
        'vi': "Để bắt đầu, bạn vui lòng giới thiệu bản thân và nêu bật kinh nghiệm phù hợp với vị trí này?",
    },
    'skill_deep_1': {
        'en': "Can you describe a specific project where you applied **{skill}** to solve a complex problem? What was the outcome?",
        'vi': "Bạn có thể mô tả một dự án cụ thể mà bạn đã áp dụng **{skill}** để giải quyết vấn đề phức tạp không? Kết quả như thế nào?",
    },
    'skill_deep_2': {
        'en': "How do you typically combine **{skill_1}** and **{skill_2}** in your workflow? Can you give a concrete example?",
        'vi': "Bạn thường kết hợp **{skill_1}** và **{skill_2}** trong quy trình làm việc như thế nào? Bạn có thể cho ví dụ cụ thể không?",
    },
    'behavioral_star': {
        'en': "Tell me about a time you faced a significant technical challenge. What was the **Situation**, your **Task**, the **Action** you took, and the **Result**?",
        'vi': "Hãy kể về một lần bạn đối mặt thử thách kỹ thuật lớn. **Tình huống** là gì, **Nhiệm vụ** của bạn, **Hành động** bạn đã thực hiện, và **Kết quả** ra sao?",
    },
    'technical_design': {
        'en': "For this role, imagine you need to design a system from scratch using **{skill}**. Walk me through your approach.",
        'vi': "Với vị trí này, hãy tưởng tượng bạn cần thiết kế hệ thống từ đầu sử dụng **{skill}**. Hãy trình bày cách tiếp cận của bạn.",
    },
    'teamwork': {
        'en': "How do you handle tight deadlines or shifting priorities? Have you had a disagreement with a colleague? How did you resolve it?",
        'vi': "Bạn xử lý thế nào khi gặp deadline gấp? Bạn đã bao giờ bất đồng với đồng nghiệp chưa? Giải quyết ra sao?",
    },
    'growth': {
        'en': "What do you consider your biggest area for growth? What skill are you currently developing?",
        'vi': "Bạn coi đâu là lĩnh vực cần phát triển nhất? Kỹ năng nào bạn đang phát triển?",
    },
    'motivation': {
        'en': "What motivates you in your career? Why are you interested in this role, and what work environment suits you best?",
        'vi': "Điều gì thúc đẩy bạn trong sự nghiệp? Tại sao bạn quan tâm vị trí này? Môi trường làm việc nào phù hợp nhất?",
    },
    'leadership': {
        'en': "Have you ever led a project or initiative? Tell me about a time you went above and beyond what was expected.",
        'vi': "Bạn đã bao giờ dẫn dắt dự án nào chưa? Hãy kể về lần bạn vượt xa kỳ vọng.",
    },
    'wrapup': {
        'en': "We're nearing the end. Do you have any questions for me about the role, team, or company culture?",
        'vi': "Chúng ta sắp kết thúc. Bạn có câu hỏi nào về vị trí, đội ngũ, hoặc văn hóa công ty không?",
    },
}

QUESTION_ORDER = [
    'intro', 'skill_deep_1', 'skill_deep_2', 'behavioral_star',
    'technical_design', 'teamwork', 'growth', 'motivation', 'leadership', 'wrapup'
]

def _build_interview_context(user_state, target_job, user_role, user_skills, analysis, turn_count):
    top_skills = ", ".join(user_skills[:8]) if user_skills else "not detected"
    missing_skills = []
    match_score = 0
    if user_state.get('scores'):
        best_job, match_score, explain = user_state['scores'][0]
        evidence = explain.get('evidence', {}) if isinstance(explain, dict) else {}
        skill_evidence = evidence.get('skill', {}) if isinstance(evidence, dict) else {}
        missing = skill_evidence.get('missing_skills', []) if isinstance(skill_evidence, dict) else []
        for item in missing[:5]:
            if isinstance(item, dict):
                missing_skills.append(str(item.get('skill') or item.get('name') or item))
            else:
                missing_skills.append(str(item))

    return {
        "candidate_role": user_role,
        "target_job": target_job,
        "match_score_percent": round(float(match_score) * 100, 1) if match_score else 0,
        "candidate_skills": top_skills,
        "missing_skills": ", ".join(missing_skills) if missing_skills else "not available",
        "turn_count": turn_count,
        "answer_analysis": analysis or {},
    }


def _interview_user_intent(user_msg):
    """Route chat messages that are asking for CV/job advice instead of interview practice."""
    text = norm_text(user_msg or "")
    if not text or text == "init_interview":
        return "interview"

    out_of_scope_terms = [
        "thoi tiet", "du bao thoi tiet", "nhiet do", "mua khong", "nang khong",
        "hom nay an gi", "an gi", "mon gi", "nau gi", "quan an", "di dau choi",
        "bong da", "ti so", "ty so", "xem phim", "nghe nhac", "tin tuc",
        "gia vang", "bitcoin", "crypto", "chung khoan", "xem boi", "tu vi",
    ]
    in_scope_terms = [
        "cv", "job", "viec", "cong viec", "ung tuyen", "phong van", "interview",
        "skill", "ky nang", "ki nang", "hoc", "lo trinh", "roadmap", "du an",
        "project", "backend", "frontend", "full stack", "fullstack", "java",
        "python", "react", "node", "spring", "sql", "ai", "data", "career",
        "nghe nghiep", "luong", "jd", "ho so", "profile", "marketing",
        "truyen thong", "quang cao", "seo", "content", "digital marketing",
        "sale", "sales", "ban hang", "kinh doanh", "bat dong san", "bds",
        "real estate", "moi gioi", "tu van",
        "nganh", "linh vuc", "giao vien", "giang vien", "day hoc", "tieng anh",
        "ielts", "toeic", "teacher", "english teacher", "education",
        "cham soc khach hang", "cskh", "customer service", "call center",
        "tong dai", "tai xe", "lai xe", "driver", "shipper", "giao hang",
        "ke toan", "kiem toan", "nhan su", "hanh chinh", "van hanh",
    ]
    salary_terms = [
        "luong", "muc luong", "thu nhap", "range luong", "salary",
        "offer", "bao nhieu tien", "duoc bao nhieu",
    ]
    skill_gap_terms = [
        "thieu skill", "thieu ky nang", "can hoc gi", "bo sung gi",
        "skill nao", "ky nang nao", "ki nang nao", "ky nao", "ki nao",
        "can cai thien", "cai thien gi", "hoc them gi", "nen hoc gi",
        "gap", "missing skill", "can nhung gi", "can gi nua", "can gi",
        "yeu cau gi", "phai co gi",
    ]
    job_fit_terms = [
        "phu hop voi cong viec gi", "hop voi cong viec gi", "cong viec nao",
        "viec nao phu hop", "job nao", "vi tri nao", "phu hop vi tri nao",
        "vi tri cong viec gi", "de xuat vi tri", "de xuat cho toi vi tri",
        "de xuat cong viec", "cong viec gi cho phu hop", "phu hop voi cv",
        "nen ung tuyen", "recommend", "goi y cong viec",
        "tim cong viec", "tim viec", "muon tim cong viec", "muon tim viec",
    ]
    cv_advice_terms = [
        "cv cua toi", "sua cv", "cai thien cv", "tu van cv",
        "nen viet gi", "profile cua toi", "ho so cua toi",
        "doc qua cv", "xem qua cv", "xem cv", "phan tich cv",
        "nhan xet cv", "review cv", "danh gia cv",
    ]
    career_terms = [
        "toi muon theo", "muon theo huong", "muon lam", "dinh huong",
        "toi muon ung tuyen", "ung tuyen vi tri", "ung tuyen vao vi tri",
        "muon ung tuyen", "muon lam vi tri", "lam vi tri",
        "lo trinh", "roadmap", "hoc gi de", "can hoc", "chuyen huong",
        "chuyen qua", "chuyen sang", "doi sang", "qua mang", "theo mang",
        "tim hieu ve nganh", "tim hieu nganh", "tim hieu ve", "nganh",
        "linh vuc", "nganh nghe",
        "full stack", "fullstack", "frontend", "backend", "java",
        "web", "website", "developer", "marketing", "truyen thong",
        "quang cao", "seo", "content", "digital marketing",
        "sale", "sales", "ban hang", "kinh doanh", "bat dong san", "bds",
        "real estate", "moi gioi", "giao vien", "giang vien", "day hoc",
        "tieng anh", "ielts", "toeic", "teacher", "english teacher",
        "cham soc khach hang", "cskh", "customer service", "call center",
        "tong dai", "tai xe", "lai xe", "driver", "shipper", "giao hang",
    ]
    ai_terms = [
        "tri tue nhan tao", "artificial intelligence",
        "machine learning", "ml", "deep learning", "llm", "rag",
        "computer vision", "nlp",
    ]

    has_out_of_scope = any(term in text for term in out_of_scope_terms)
    has_in_scope = any(term in text for term in in_scope_terms)
    if has_out_of_scope and not has_in_scope:
        return "out_of_scope"

    wants_salary = any(term in text for term in salary_terms)
    if wants_salary:
        return "salary_advice"

    wants_ai = _has_ai_target(text)
    wants_advice = any(term in text for term in skill_gap_terms + cv_advice_terms + job_fit_terms)
    if wants_ai and wants_advice:
        return "ai_advice"
    if text.strip() in {"ai", "ml", "llm", "rag"}:
        return "ai_advice"
    if ("phu hop" in text and ("cv" in text or "cong viec" in text or "vi tri" in text)):
        return "job_fit"
    if _extract_target_phrase(user_msg):
        return "career_advice"
    if any(term in text for term in career_terms):
        return "career_advice"
    if any(term in text for term in job_fit_terms):
        return "job_fit"
    if any(term in text for term in skill_gap_terms):
        return "skill_gap"
    if any(term in text for term in cv_advice_terms):
        return "cv_advice"
    return "interview"


def _skill_names(items, limit=5):
    names = []
    for item in items or []:
        if isinstance(item, dict):
            name = item.get("skill") or item.get("name")
        else:
            name = str(item)
        if name and name not in names:
            names.append(name)
        if len(names) >= limit:
            break
    return names


def _top_match_snapshots(user_state, limit=3):
    snapshots = []
    for rank, (job_node, score, explain) in enumerate((user_state.get("scores") or [])[:limit], start=1):
        info = app_state.get("job_info", {}).get(job_node, {})
        evidence = explain.get("evidence", {}) if isinstance(explain, dict) else {}
        skill_evidence = evidence.get("skill", {}) if isinstance(evidence, dict) else {}
        snapshots.append({
            "rank": rank,
            "title": info.get("title", "Unknown"),
            "company": info.get("company", "N/A"),
            "city": info.get("city", "Unknown"),
            "url": info.get("url") or "#",
            "score": round(float(score or 0) * 100, 1),
            "matched": _skill_names(skill_evidence.get("matched_skills"), 5),
            "missing": _skill_names(skill_evidence.get("missing_skills"), 5),
            "requirements": _skill_names(skill_evidence.get("missing_skills"), 5) + _skill_names(skill_evidence.get("matched_skills"), 5),
        })
    return snapshots


def _markdown_job_link(title, url):
    title = str(title or "JD liên quan").strip()
    url = str(url or "").strip()
    if url and url != "#":
        return f"[**{title}**]({url})"
    return f"**{title}**"


def _infer_target_label(user_msg, intent):
    text = norm_text(user_msg or "")
    target_phrase = _extract_target_phrase(user_msg)
    if any(term in text for term in ["marketing", "digital marketing", "quang cao", "truyen thong", "content", "seo"]):
        return "Marketing/Digital Marketing"
    if _has_ai_target(text):
        return "AI Engineer/AI"
    if any(term in text for term in ["giao vien tieng anh", "english teacher", "ielts", "toeic"]):
        return "Giáo viên tiếng Anh"
    if any(term in text for term in ["giao vien", "giang vien", "day hoc", "teacher", "education"]):
        return "Giáo dục/Giảng dạy"
    if any(term in text for term in ["cham soc khach hang", "cskh", "customer service", "call center", "tong dai"]):
        return "Chăm sóc khách hàng"
    if any(term in text for term in ["tai xe", "lai xe", "driver", "shipper", "giao hang"]):
        return "Tài xế/Lái xe"
    if any(term in text for term in ["bat dong san", "bds", "real estate"]):
        return "Sales bất động sản"
    if any(term in text for term in ["sale", "sales", "ban hang", "kinh doanh", "moi gioi"]):
        return "Sales/Kinh doanh"
    if "full stack" in text or "fullstack" in text:
        return "Full-stack Developer"
    if "frontend" in text:
        return "Frontend Developer"
    if "backend" in text or "java" in text:
        return "Backend Java Developer"
    if intent == "job_fit":
        return "các vị trí phù hợp với CV hiện tại"
    if target_phrase:
        return _display_target_phrase(target_phrase)
    return "ngành/vị trí bạn đang hỏi"


NOISY_ADVISORY_SKILLS = {
    "vat", "payroll", "construction", "electrical engineering", "mechanical engineering",
    "health insurance", "life insurance", "policy", "operations", "training",
    "office management", "manufacturing",
}

TARGET_PROFILES = {
    "customer_service": {
        "terms": [
            "cham soc khach hang", "cskh", "customer service", "customer success",
            "call center", "tong dai", "ho tro khach hang", "tu van khach hang",
            "giai dap thac mac", "xu ly khieu nai", "crm",
        ],
        "jd_skills": [
            "Customer Service", "Communication", "CRM", "Problem Solving",
            "Call Center", "Customer Support", "Complaint Handling",
        ],
        "cv_improvements": [
            "Bổ sung kinh nghiệm giao tiếp với khách hàng, tư vấn, hỗ trợ và xử lý khiếu nại bằng ví dụ cụ thể",
            "Làm rõ kỹ năng lắng nghe, giải thích thông tin, ghi nhận yêu cầu và theo dõi phản hồi khách hàng",
            "Nếu chưa có kinh nghiệm CSKH, hãy thêm hoạt động từng làm việc nhóm, hỗ trợ người dùng hoặc chăm sóc khách hàng trong dự án/sự kiện",
            "Ghi kết quả đo được nếu có: số khách hỗ trợ mỗi ngày, tỷ lệ xử lý thành công, thời gian phản hồi hoặc mức hài lòng",
        ],
        "learning": [
            "Kỹ năng giao tiếp", "Lắng nghe chủ động", "Xử lý khiếu nại",
            "CRM", "Call Center basics", "Email/Chat support", "Problem Solving",
        ],
    },
    "driver_logistics": {
        "terms": [
            "tai xe", "lai xe", "driver", "shipper", "giao hang", "van tai",
            "logistics", "giao nhan", "bang lai", "hang hoa", "duong pho",
        ],
        "jd_skills": [
            "Bằng lái phù hợp", "An toàn giao thông", "Giao nhận hàng",
            "Quản lý lộ trình", "Chăm sóc khách hàng", "Sức khỏe tốt",
            "Trách nhiệm và đúng giờ",
        ],
        "cv_improvements": [
            "Ghi rõ hạng bằng lái, số năm lái xe, loại xe từng vận hành và khu vực tuyến đường quen thuộc",
            "Bổ sung kinh nghiệm giao nhận, kiểm tra hàng hóa, xử lý chứng từ hoặc làm việc với khách hàng",
            "Làm rõ tính kỷ luật, đúng giờ, an toàn, sức khỏe và khả năng làm việc theo ca/di chuyển",
            "Nếu chưa có kinh nghiệm, hãy chuẩn bị bằng lái phù hợp, hồ sơ cá nhân, sức khỏe và kiến thức an toàn giao thông",
        ],
        "learning": [
            "Bằng lái phù hợp", "An toàn giao thông", "Quy trình giao nhận",
            "Quản lý lộ trình", "Dịch vụ khách hàng", "Sơ cứu/cẩn trọng khi vận chuyển",
        ],
    },
    "education_english": {
        "terms": [
            "giao vien", "giang vien", "day hoc", "teacher", "english teacher",
            "tieng anh", "ielts", "toeic", "tesol", "tefl", "education",
            "teaching", "tutor", "hoc vien anh ngu", "dao tao tieng anh",
        ],
        "jd_skills": [
            "English Communication", "Teaching", "Lesson Planning", "Classroom Management",
            "IELTS/TOEIC", "Student Assessment", "Presentation", "Communication",
        ],
        "cv_improvements": [
            "Thêm chứng chỉ hoặc bằng cấp liên quan tiếng Anh/giảng dạy như IELTS, TOEIC, TESOL/TEFL nếu có",
            "Bổ sung kinh nghiệm dạy kèm, trợ giảng, thiết kế giáo án hoặc hướng dẫn học viên bằng ví dụ cụ thể",
            "Làm rõ khả năng giao tiếp tiếng Anh, trình bày, quản lý lớp và đánh giá tiến bộ học viên",
            "Nếu chuyển ngành từ IT/Data, hãy nêu cách tận dụng kỹ năng công nghệ để tạo tài liệu học, bài kiểm tra hoặc dashboard theo dõi học viên",
        ],
        "learning": [
            "Tiếng Anh giao tiếp và phát âm", "IELTS/TOEIC", "TESOL/TEFL",
            "Lesson Planning", "Classroom Management", "Phương pháp giảng dạy",
            "Student Assessment",
        ],
    },
    "sales_real_estate": {
        "terms": [
            "sales", "sale", "ban hang", "kinh doanh", "business development",
            "tu van", "telesales", "customer service", "cham soc khach hang",
            "bat dong san", "bds", "real estate", "moi gioi", "du an",
            "khach hang", "dam phan", "thuong luong", "hop dong",
        ],
        "jd_skills": [
            "Sales", "Business Development", "Lead Generation", "Customer Service",
            "Communication", "Negotiation", "Market Research", "CRM",
            "Contract Negotiation", "Real Estate Consulting",
        ],
        "cv_improvements": [
            "Thêm kinh nghiệm hoặc case study tìm kiếm khách hàng, tư vấn, chốt lịch hẹn hoặc chốt hợp đồng",
            "Làm rõ kỹ năng giao tiếp, đàm phán, chăm sóc khách hàng và xử lý từ chối bằng ví dụ cụ thể",
            "Bổ sung hiểu biết cơ bản về thị trường bất động sản, pháp lý giao dịch, sản phẩm/dự án và quy trình bán hàng",
            "Ghi kết quả đo được nếu có: số khách hàng liên hệ, tỷ lệ chuyển đổi, doanh số, số cuộc hẹn hoặc hợp đồng",
        ],
        "learning": [
            "Kỹ năng tư vấn bán hàng", "Đàm phán", "Chăm sóc khách hàng",
            "CRM", "Lead Generation", "Kiến thức thị trường bất động sản",
            "Pháp lý giao dịch bất động sản", "Contract Negotiation",
        ],
    },
    "marketing": {
        "terms": ["marketing", "digital marketing", "quang cao", "ads", "content", "seo", "sem", "social", "media", "truyen thong", "brand", "performance", "campaign", "pr"],
        "jd_skills": ["Content Marketing", "Digital Marketing", "SEO", "Facebook Ads/Meta Ads", "Google Ads", "Social Media", "Market Research", "Communication", "Copywriting", "Analytics"],
        "cv_improvements": [
            "Thêm 1-2 case study chiến dịch marketing có mục tiêu, ngân sách/kênh triển khai và kết quả đo được",
            "Viết rõ kinh nghiệm phân tích số liệu campaign: CTR, CPC, CPA, conversion rate hoặc traffic/lead",
            "Bổ sung portfolio nội dung: bài viết, landing page, social post, email hoặc kịch bản quảng cáo",
            "Làm rõ khả năng phối hợp với sales/design/product và cách bạn ra quyết định dựa trên dữ liệu",
        ],
        "learning": ["Google Ads", "Meta Ads", "SEO", "GA4/Google Analytics", "Content Strategy", "Marketing Funnel", "A/B Testing"],
    },
    "ai": {
        "terms": ["ai", "machine learning", "deep learning", "llm", "rag", "nlp", "computer vision", "tri tue nhan tao"],
        "jd_skills": ["Python", "SQL", "Data Science", "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "NLP", "Computer Vision", "LLM", "RAG", "MLOps"],
        "cv_improvements": [
            "Thêm project AI có dataset, mô hình/framework, cách đánh giá và kết quả đo được",
            "Ghi rõ pipeline xử lý dữ liệu, training/inference, API demo hoặc deployment",
            "Nêu vai trò cá nhân trong từng project thay vì chỉ liệt kê công nghệ",
        ],
        "learning": ["Python", "SQL", "Data Science", "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "NLP", "Computer Vision", "LLM", "RAG", "MLOps"],
    },
    "backend": {
        "terms": ["backend", "java", "spring", "api", "server"],
        "jd_skills": ["Java/Spring Boot", "REST API", "SQL", "Authentication/JWT", "Docker", "Testing", "System Design"],
        "cv_improvements": [
            "Thêm project backend có API, database, auth/phân quyền, logging và xử lý lỗi rõ ràng",
            "Ghi rõ endpoint/chức năng bạn tự xây, schema database và kết quả vận hành",
            "Bổ sung link GitHub/demo hoặc ảnh Postman/Swagger nếu có",
        ],
        "learning": ["Spring Boot", "REST API Design", "SQL nâng cao", "Docker", "Unit/Integration Testing", "Security/JWT"],
    },
    "frontend": {
        "terms": ["frontend", "react", "ui", "javascript", "typescript"],
        "jd_skills": ["React", "JavaScript/TypeScript", "Responsive UI", "API Integration", "Form Validation", "State Management"],
        "cv_improvements": [
            "Thêm project frontend có responsive, loading/error/empty state và form validation",
            "Ghi rõ API đã tích hợp, component bạn xây và cách tối ưu trải nghiệm người dùng",
            "Bổ sung link demo/GitHub hoặc ảnh màn hình sản phẩm",
        ],
        "learning": ["React Hooks", "TypeScript", "Responsive CSS", "API Integration", "State Management", "Accessibility"],
    },
}


def _infer_target_track(user_msg, intent):
    text = norm_text(user_msg or "")
    if any(_profile_term_in_text(term, text) for term in TARGET_PROFILES["customer_service"]["terms"]):
        return "customer_service"
    if any(_profile_term_in_text(term, text) for term in TARGET_PROFILES["driver_logistics"]["terms"]):
        return "driver_logistics"
    if any(_profile_term_in_text(term, text) for term in TARGET_PROFILES["education_english"]["terms"]):
        return "education_english"
    if any(term in text for term in [
        "bat dong san", "bds", "real estate", "moi gioi", "sale", "sales",
        "ban hang", "kinh doanh",
    ]):
        return "sales_real_estate"
    for track, profile in TARGET_PROFILES.items():
        if any(_profile_term_in_text(term, text) for term in profile["terms"]):
            return track
    if intent == "ai_advice":
        return "ai"
    if _extract_target_phrase(user_msg):
        return "dynamic"
    inferred = _infer_career_track(user_msg)
    if inferred in TARGET_PROFILES or inferred in {"backend", "frontend"}:
        return inferred
    return "general"


def _is_noisy_skill(skill):
    return norm_text(skill) in NOISY_ADVISORY_SKILLS


def _unique_nonempty(items, limit=8):
    result = []
    for item in items or []:
        value = str(item or "").strip()
        if value and value not in result:
            result.append(value)
        if len(result) >= limit:
            break
    return result


def _filtered_skills(items, target_track="general", limit=8):
    profile = TARGET_PROFILES.get(target_track)
    allowed_terms = [norm_text(item) for item in (profile or {}).get("jd_skills", [])]
    result = []
    for item in items or []:
        value = str(item or "").strip()
        if not value or _is_noisy_skill(value):
            continue
        value_norm = norm_text(value)
        if profile and allowed_terms:
            profile_terms = [term for term in (profile.get("terms") or []) if len(term) >= 3]
            if not (
                any(value_norm in allowed or allowed in value_norm for allowed in allowed_terms)
                or any(term in value_norm for term in profile_terms)
            ):
                continue
        if value not in result:
            result.append(value)
        if len(result) >= limit:
            break
    return result


def _job_matches_target(job, target_track):
    if target_track == "general":
        return True
    if target_track == "dynamic":
        target_terms = _target_terms_from_query("")
        return True
    profile = TARGET_PROFILES.get(target_track)
    if not profile:
        return True
    text = norm_text(" ".join([
        str(job.get("title") or ""),
        str(job.get("role") or ""),
        str(job.get("skills") or ""),
        str(job.get("context") or ""),
    ]))
    return any(_profile_term_in_text(term, text) for term in profile["terms"])


def _job_matches_query_target(job, user_msg, target_track):
    if target_track != "dynamic":
        return _job_matches_target(job, target_track)
    target_terms = _target_terms_from_query(user_msg)
    if not target_terms:
        return True
    haystack = norm_text(" ".join([
        str(job.get("title") or ""),
        str(job.get("role") or ""),
        str(job.get("skills") or ""),
        str(job.get("context") or ""),
        str(job.get("requirements") or ""),
    ]))
    return any(_profile_term_in_text(term, haystack) for term in target_terms)


def _has_ai_target(text):
    text = norm_text(text or "")
    return (
        re.search(r"(?<!\w)ai(?!\w)", text) is not None
        or any(term in text for term in [
            "tri tue nhan tao", "artificial intelligence", "machine learning",
            "deep learning", "llm", "rag", "computer vision", "nlp",
        ])
    )


def _profile_term_in_text(term, text):
    term_norm = norm_text(term or "")
    text_norm = norm_text(text or "")
    if not term_norm:
        return False
    if " " not in term_norm and len(term_norm) <= 2:
        return re.search(rf"(?<!\w){re.escape(term_norm)}(?!\w)", text_norm) is not None
    if " " in term_norm:
        return re.search(rf"(?<!\w){re.escape(term_norm)}(?!\w)", text_norm) is not None
    return term_norm in set(text_norm.split())


TARGET_STOPWORDS = {
    "toi", "ban", "voi", "cua", "hien", "hien tai", "cv", "ho so",
    "muon", "ung", "tuyen", "vi", "tri", "nganh", "linh", "vuc", "can",
    "hoc", "them", "gi", "chuan", "bi", "nhung", "thi", "nen", "phai",
    "de", "theo", "lam", "vao", "va", "cho", "phu", "hop",
}
SHORT_TARGET_WORDS = {"xe", "hr", "qa", "qc", "ba", "it", "ai"}


def _extract_target_phrase(user_msg):
    text = norm_text(user_msg or "")
    if not text:
        return ""
    patterns = [
        r"(?:ung tuyen|muon ung tuyen|lam|muon lam)\s+(?:vao\s+)?(?:vi tri\s+)?(.+?)(?:\s+thi|\s+can|\s+nen|\s+phai|\s+de|\?|$)",
        r"(?:nganh|linh vuc)\s+(.+?)(?:\s*,|\s+toi|\s+can|\s+nen|\s+thi|\?|$)",
        r"(?:hoc them ve|tim hieu ve|chuyen qua|chuyen sang|theo mang|qua mang)\s+(.+?)(?:\s*,|\s+toi|\s+can|\s+nen|\s+thi|\?|$)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if not match:
            continue
        phrase = _clean_target_phrase(match.group(1))
        if phrase:
            return phrase
    return ""


def _clean_target_phrase(value):
    text = norm_text(value or "")
    text = re.sub(r"\b(?:toi|ban|voi|cv|cua toi|hien tai|cho toi)\b", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" ,.-")
    words = [word for word in text.split() if word not in TARGET_STOPWORDS]
    return " ".join(words).strip()


def _target_terms_from_query(user_msg):
    phrase = _extract_target_phrase(user_msg)
    source = phrase or norm_text(user_msg or "")
    words = [
        word for word in source.split()
        if (len(word) >= 3 or word in SHORT_TARGET_WORDS) and word not in TARGET_STOPWORDS
    ]
    terms = []
    if phrase:
        terms.append(phrase)
    phrase_word_count = len((phrase or "").split())
    for size in (4, 3, 2):
        for idx in range(0, max(len(words) - size + 1, 0)):
            term = " ".join(words[idx:idx + size])
            if term and term not in terms:
                terms.append(term)
    if phrase_word_count <= 1:
        for word in words:
            if word not in terms:
                terms.append(word)
    return terms[:12]


def _display_target_phrase(target_phrase):
    aliases = {
        "cham soc khach hang": "Chăm sóc khách hàng",
        "tai xe lai xe": "Tài xế/Lái xe",
        "tai xe": "Tài xế",
        "lai xe": "Lái xe",
        "ke toan noi bo": "Kế toán nội bộ",
        "ke toan tong hop": "Kế toán tổng hợp",
        "ke toan": "Kế toán",
        "nhan su": "Nhân sự",
        "hanh chinh": "Hành chính",
    }
    normalized = norm_text(target_phrase or "")
    return aliases.get(normalized, target_phrase.strip().title() if target_phrase else "ngành/vị trí bạn đang hỏi")


def _fast_advisory_retrieval(user_msg, top_k=8):
    target = _extract_target_phrase(user_msg) or user_msg
    target_terms = _target_terms_from_query(user_msg)
    jobs = _fast_target_job_search(app_state.get("job_info") or {}, target_terms or [target], top_k=top_k)
    return {
        "retrieved_jobs": jobs[:top_k],
        "source": "lexical_target",
        "error": None if jobs else "target_not_found_in_jd",
        "debug": {"target": target, "target_terms": target_terms, "count": len(jobs)},
    }


def _fast_target_job_search(job_info, target_terms, top_k=8):
    normalized_terms = [norm_text(term) for term in target_terms or [] if norm_text(term)]
    normalized_terms = [term for term in normalized_terms if term not in TARGET_STOPWORDS]
    if not normalized_terms:
        return []

    scored = []
    for node_id, info in (job_info or {}).items():
        skills = info.get("prob_skills") or {}
        if isinstance(skills, dict):
            skill_text = " ".join(str(skill) for skill in skills.keys())
        else:
            skill_text = " ".join(str(skill) for skill in skills)
        title = norm_text(info.get("title") or "")
        role = norm_text(info.get("role_can") or info.get("role") or "")
        focus = norm_text(" ".join([
            str(info.get("title") or ""),
            str(info.get("role_can") or info.get("role") or ""),
            skill_text,
        ]))
        haystack = norm_text(" ".join([
            str(info.get("title") or ""),
            str(info.get("role_can") or info.get("role") or ""),
            skill_text,
            str(info.get("requirements") or ""),
            str(info.get("description") or ""),
            str(info.get("text") or ""),
        ]))
        if not haystack:
            continue

        score = 0.0
        aligned = False
        for term in normalized_terms:
            if not term:
                continue
            if _profile_term_in_text(term, title) or _profile_term_in_text(term, role):
                score += 8.0
                aligned = True
            elif _profile_term_in_text(term, focus):
                score += 5.0
                aligned = True
            elif _profile_term_in_text(term, haystack):
                score += 2.0
                aligned = True
            else:
                words = [
                    word for word in term.split()
                    if (len(word) >= 3 or word in SHORT_TARGET_WORDS) and word not in TARGET_STOPWORDS
                ]
                overlap = sum(1 for word in words if _profile_term_in_text(word, haystack))
                if words and overlap / max(len(words), 1) >= 0.66:
                    score += min(overlap, 3) * 0.7
                    aligned = True

        if not aligned or score < 2.0:
            continue
        scored.append((_enrich_fast_job_result(node_id, info, score), score))

    scored.sort(key=lambda item: item[1], reverse=True)
    return [item for item, _ in scored[:max(int(top_k), 1)]]


def _enrich_fast_job_result(node_id, info, score):
    skills = info.get("prob_skills") or {}
    if isinstance(skills, dict):
        skill_names = list(skills.keys())[:12]
    else:
        skill_names = [str(skill) for skill in list(skills)[:12]]
    return {
        "job_id": str(info.get("job_id") or info.get("source_job_id") or node_id),
        "node_id": str(info.get("node_id") or node_id),
        "title": info.get("title") or "JD liên quan",
        "role": info.get("role_can") or info.get("role") or "",
        "domain": "",
        "company": info.get("company") or "N/A",
        "location": info.get("city") or info.get("location") or "",
        "skills": ", ".join(skill_names),
        "url": info.get("url") or info.get("job_url") or "#",
        "context": "\n".join([
            f"Title: {info.get('title') or ''}",
            f"Role: {info.get('role_can') or info.get('role') or ''}",
            f"Skills: {', '.join(skill_names)}",
            f"Requirements: {info.get('requirements') or ''}",
            f"Description: {info.get('description') or ''}",
        ])[:1800],
        "similarity_score": round(float(score), 4),
        "intent_aligned": True,
    }


def _non_overlapping_items(items, exclude_items, limit=6):
    excluded = {norm_text(item) for item in exclude_items or []}
    result = []
    for item in items or []:
        value = str(item or "").strip()
        if not value:
            continue
        value_norm = norm_text(value)
        if value_norm in excluded:
            continue
        if any(value_norm in ex or ex in value_norm for ex in excluded if ex):
            continue
        if value not in result:
            result.append(value)
        if len(result) >= limit:
            break
    return result


def _build_standard_advisory_reply(user_state, intent, user_msg="", retrieved_payload=None):
    if intent == "job_fit":
        return _build_job_fit_reply(user_state)
    if intent == "salary_advice":
        return _build_salary_advisory_reply(user_state, user_msg, retrieved_payload)

    user_role = user_state.get("user_role_can") or "chưa xác định rõ"
    current_skills = _unique_nonempty((user_state.get("user_prob") or {}).keys(), 8)
    target_label = _infer_target_label(user_msg, intent)
    target_track = _infer_target_track(user_msg, intent)
    target_profile = TARGET_PROFILES.get(target_track, {})
    retrieved_jobs = (retrieved_payload or {}).get("retrieved_jobs") or []
    top_matches = _top_match_snapshots(user_state, limit=3)

    jobs = []
    target_jobs = [job for job in retrieved_jobs if _job_matches_query_target(job, user_msg, target_track)]
    if not target_jobs and target_track == "general":
        target_jobs = retrieved_jobs

    for job in target_jobs[:3]:
        skills = _filtered_skills(str(job.get("skills") or "").split(","), target_track, 6)
        if not skills:
            skills = _filtered_skills(target_profile.get("jd_skills", []), target_track, 5)
        jobs.append({
            "title": job.get("title") or "JD liên quan",
            "company": job.get("company") or "N/A",
            "url": job.get("url") or "#",
            "requirements": skills,
        })
    if not jobs:
        for item in top_matches:
            if target_track != "general" and not _job_matches_query_target(item, user_msg, target_track):
                continue
            jobs.append({
                "title": item["title"],
                "company": item["company"],
                "url": item.get("url") or "#",
                "requirements": _filtered_skills(item.get("requirements"), target_track, 6),
            })

    required = []
    for job in jobs:
        required.extend(job.get("requirements") or [])
    if not required:
        required = target_profile.get("jd_skills", [])
    required = _filtered_skills(required, target_track, 10)

    current_norm = {norm_text(skill): skill for skill in current_skills}
    missing = []
    for skill in required:
        skill_norm = norm_text(skill)
        if skill_norm and not any(skill_norm in key or key in skill_norm for key in current_norm):
            missing.append(skill)
    missing = _unique_nonempty(missing, 8)

    cv_improvements = _non_overlapping_items(
        target_profile.get("cv_improvements", []),
        required + current_skills,
        6,
    )
    if not cv_improvements:
        cv_improvements = [
            "Làm rõ summary nghề nghiệp để giải thích vì sao kinh nghiệm hiện tại liên quan đến vị trí mục tiêu",
            "Bổ sung project/case study có mục tiêu, công cụ đã dùng, vai trò cá nhân và kết quả đo được",
            "Chỉnh lại CV theo từ khóa của JD nhưng không chỉ liệt kê keyword rời rạc",
        ]

    learning_pool = target_profile.get("learning", [])
    if not learning_pool:
        track = _infer_career_track(user_msg)
        learning_pool = [skill for skill, _ in CAREER_ROADMAPS.get(track, [])]
    learning = _non_overlapping_items(learning_pool, required + cv_improvements + current_skills, 6)
    if target_track == "dynamic" and not learning:
        learning = _unique_nonempty(missing or required, 6)
    if not learning and missing:
        learning = _non_overlapping_items(missing, required + cv_improvements + current_skills, 6)

    lines = [
        f"Tôi thấy CV của bạn đang hướng về **{user_role}**.",
        f"\nĐể theo được **{target_label}** thì tôi thấy một số công ty đang tuyển dụng họ yêu cầu:",
    ]

    if jobs:
        for job in jobs[:3]:
            req_text = ", ".join(job.get("requirements")[:5]) if job.get("requirements") else "chưa rõ yêu cầu kỹ năng chính trong dữ liệu JD"
            lines.append(f"+ {_markdown_job_link(job['title'], job.get('url'))} - {job['company']}: {req_text}")
    elif required:
        for skill in required[:5]:
            lines.append(f"+ **{skill}**")
    else:
        lines.append("+ Dữ liệu JD hiện tại chưa đủ rõ để kết luận yêu cầu cụ thể.")

    if current_skills:
        lines.append(f"\nKỹ năng CV của bạn đang có thể tận dụng: {', '.join(current_skills[:6])}.")

    lines.append("\nBạn cần cải thiện thêm về phần này để có thể phù hợp với những công ty đang tuyển dụng khác:")
    for item in cv_improvements[:6]:
        lines.append(f"+ {item}")

    lines.append("\nHoặc bạn có thể học:")
    if learning:
        for skill in learning[:6]:
            lines.append(f"+ **{skill}**")
    else:
        lines.append("+ Cách đọc JD mục tiêu và chỉnh CV theo đúng keyword tuyển dụng.")

    lines.append("\nKhi cập nhật CV, hãy thêm 1-2 project bám sát JD mục tiêu, ghi rõ bài toán, công cụ/kỹ năng đã dùng, vai trò cá nhân và kết quả định lượng.")
    return "\n".join(lines)


def _build_job_fit_reply(user_state):
    user_role = user_state.get("user_role_can") or "chưa xác định rõ"
    current_skills = _unique_nonempty((user_state.get("user_prob") or {}).keys(), 8)
    top_matches = _top_match_snapshots(user_state, limit=5)

    if not top_matches:
        return (
            "Mình chưa có đủ kết quả matching để đề xuất vị trí thật sự phù hợp. "
            "Bạn hãy quét hoặc upload CV trước, sau đó mình sẽ dựa trên JD và điểm match để gợi ý vị trí cụ thể."
        )

    lines = [f"Dựa trên CV hiện tại, hệ thống đang hiểu bạn nghiêng về **{user_role}**."]
    if current_skills:
        lines.append(f"Kỹ năng nổi bật có thể dùng để ứng tuyển: {', '.join(current_skills[:8])}.")

    lines.append("\nCác vị trí nên ưu tiên ứng tuyển:")
    for item in top_matches[:3]:
        matched = ", ".join(item["matched"][:4]) if item["matched"] else "chưa rõ kỹ năng match chính"
        missing = ", ".join(item["missing"][:4]) if item["missing"] else "chưa thấy gap lớn từ dữ liệu JD"
        lines.append(
            f"+ {_markdown_job_link(item['title'], item.get('url'))} - {item['company']} "
            f"({item['score']}%, {item['city']}): match ở {matched}; cần bổ sung/nhấn mạnh {missing}."
        )

    lines.append(
        "\nKhuyến nghị thực tế: hãy ưu tiên các job top 1-3 vì chúng bám sát CV hiện tại nhất. "
        "Nếu muốn chuyển sang ngành khác, hãy hỏi rõ ngành mục tiêu, ví dụ: 'muốn chuyển sang Sales bất động sản cần học gì'."
    )
    return "\n".join(lines)


SALARY_BUCKET_LABELS = {
    "Salary_0_10M": "0-10 triệu VND/tháng",
    "Salary_10_20M": "10-20 triệu VND/tháng",
    "Salary_20_40M": "20-40 triệu VND/tháng",
    "Salary_40M_plus": "trên 40 triệu VND/tháng",
    "Salary_USD_<1k": "dưới 1.000 USD/tháng",
    "Salary_USD_1k_3k": "1.000-3.000 USD/tháng",
    "Salary_USD_3k_plus": "trên 3.000 USD/tháng",
    "Salary_Negotiable": "thỏa thuận",
    "Salary_Unknown": "chưa công khai",
}


def _build_salary_advisory_reply(user_state, user_msg="", retrieved_payload=None):
    top_salary_jobs = _top_salary_snapshots(user_state, limit=5)
    user_role = user_state.get("user_role_can") or "chưa xác định rõ"
    current_skills = _unique_nonempty((user_state.get("user_prob") or {}).keys(), 8)

    if not top_salary_jobs:
        return (
            "Mình chưa có đủ kết quả JD matching để ước lượng lương theo CV này. "
            "Bạn hãy quét/upload CV trước, sau đó mình sẽ lấy các JD phù hợp nhất để ước lượng thận trọng."
        )

    numeric_ranges = [item["range"] for item in top_salary_jobs if item.get("range")]
    lines = [f"Dựa trên CV hiện tại, role hệ thống nhận diện là **{user_role}**."]
    if current_skills:
        lines.append(f"Kỹ năng đang ảnh hưởng đến mức lương: {', '.join(current_skills[:6])}.")

    if numeric_ranges:
        lows = [rng[0] for rng in numeric_ranges]
        highs = [rng[1] for rng in numeric_ranges]
        avg_low = int(np.mean(lows) / 1_000_000)
        avg_high = int(np.mean(highs) / 1_000_000)
        lines.append(
            f"\nƯớc lượng thận trọng theo các JD phù hợp nhất: khoảng **{avg_low}-{avg_high} triệu VND/tháng**."
        )
    else:
        buckets = _unique_nonempty([item.get("salary_label") for item in top_salary_jobs], 3)
        lines.append(
            "\nCác JD phù hợp hiện tại không công khai đủ lương số. "
            f"Dải thấy được trong dữ liệu: **{', '.join(buckets) if buckets else 'chưa công khai/thỏa thuận'}**."
        )

    lines.append("\nMột số JD dùng để tham chiếu:")
    for item in top_salary_jobs[:3]:
        lines.append(
            f"+ {_markdown_job_link(item['title'], item.get('url'))} - {item['company']} "
            f"({item['score']}%): {item['salary_label']}"
        )

    lines.append(
        "\nLưu ý: đây là ước lượng theo dữ liệu JD và CV hiện tại, không phải cam kết offer. "
        "Muốn tăng range lương, nên bổ sung project/kết quả đo được, kinh nghiệm thực tế và kỹ năng còn thiếu theo JD top match."
    )
    return "\n".join(lines)


def _top_salary_snapshots(user_state, limit=5):
    snapshots = []
    for job_node, score, explain in (user_state.get("scores") or [])[:limit]:
        info = app_state.get("job_info", {}).get(job_node, {})
        if not info:
            continue
        raw_salary = _find_raw_salary_for_job(info)
        salary_range = _parse_vnd_salary_range(raw_salary)
        sal_bucket = info.get("sal_bucket") or "Salary_Unknown"
        salary_label = raw_salary if raw_salary and raw_salary.lower() not in {"nan", "none"} else SALARY_BUCKET_LABELS.get(sal_bucket, sal_bucket)
        snapshots.append({
            "title": info.get("title", "Unknown"),
            "company": info.get("company", "N/A"),
            "url": info.get("url") or "#",
            "score": round(float(score or 0) * 100, 1),
            "salary_label": salary_label,
            "range": salary_range,
        })
    return snapshots


def _find_raw_salary_for_job(info):
    df = app_state.get("df")
    if df is None or getattr(df, "empty", True):
        return ""
    ids = {str(info.get("job_id") or ""), str(info.get("source_job_id") or "")}
    ids.discard("")
    if "job_id" not in df.columns or "salary" not in df.columns:
        return ""
    matches = df[df["job_id"].astype(str).isin(ids)]
    if matches.empty:
        return ""
    return str(matches.iloc[0].get("salary") or "").strip()


def _parse_vnd_salary_range(raw_salary):
    text = norm_text(raw_salary or "")
    if not text or "thoa thuan" in text or "negotiable" in text:
        return None
    if "usd" in text or "$" in text:
        return None
    nums = [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", text)]
    if not nums:
        return None
    if len(nums) == 1:
        value = nums[0] * 1_000_000
        return (value, value)
    low, high = nums[0] * 1_000_000, nums[1] * 1_000_000
    if high < low:
        low, high = high, low
    return (low, high)


CAREER_ROADMAPS = {
    "customer_service": [
        ("Giao tiếp khách hàng", "Biết lắng nghe, đặt câu hỏi, giải thích rõ và giữ thái độ chuyên nghiệp."),
        ("Xử lý khiếu nại", "Nắm quy trình tiếp nhận vấn đề, phân loại, phản hồi và theo dõi đến khi hoàn tất."),
        ("CRM/ghi nhận ticket", "Biết lưu thông tin khách hàng, lịch sử trao đổi và trạng thái xử lý."),
        ("Email/Chat/Call support", "Luyện cách viết phản hồi, gọi điện, tư vấn và hỗ trợ qua nhiều kênh."),
        ("Kiến thức sản phẩm", "Hiểu sản phẩm/dịch vụ để tư vấn đúng và chuyển tuyến khi cần."),
    ],
    "driver_logistics": [
        ("Bằng lái phù hợp", "Chuẩn bị đúng hạng bằng theo loại xe/vị trí ứng tuyển."),
        ("An toàn giao thông", "Nắm luật, kỹ năng lái an toàn, kiểm tra xe và xử lý tình huống trên đường."),
        ("Quy trình giao nhận", "Biết nhận hàng, bàn giao, kiểm đếm, ký nhận và xử lý phát sinh."),
        ("Quản lý lộ trình", "Biết đọc bản đồ, tối ưu tuyến đường, đúng giờ và cập nhật trạng thái chuyến đi."),
        ("Dịch vụ khách hàng", "Giao tiếp lịch sự khi giao nhận, xử lý phản hồi và bảo quản hàng hóa."),
    ],
    "education_english": [
        ("Nền tảng tiếng Anh", "Phát âm, giao tiếp, ngữ pháp ứng dụng và khả năng giải thích dễ hiểu."),
        ("Chứng chỉ", "IELTS/TOEIC để chứng minh năng lực tiếng Anh; TESOL/TEFL là điểm cộng cho giảng dạy."),
        ("Lesson Planning", "Biết thiết kế giáo án, mục tiêu buổi học, hoạt động luyện tập và bài kiểm tra."),
        ("Classroom Management", "Quản lý lớp, tương tác học viên, xử lý lớp đông hoặc học viên yếu."),
        ("Student Assessment", "Đánh giá đầu vào, theo dõi tiến bộ và phản hồi sau buổi học."),
    ],
    "sales_real_estate": [
        ("Kiến thức thị trường bất động sản", "Hiểu loại hình sản phẩm, khu vực, giá, pháp lý cơ bản và quy trình giao dịch."),
        ("Tư vấn bán hàng", "Khai thác nhu cầu, giới thiệu sản phẩm, xử lý từ chối và chốt lịch hẹn."),
        ("Lead Generation", "Tìm kiếm khách hàng qua data, mạng xã hội, referral hoặc telesales."),
        ("CRM", "Quản lý pipeline khách hàng, lịch chăm sóc, trạng thái deal và follow-up."),
        ("Đàm phán/hợp đồng", "Nắm cách thương lượng, đặt cọc, hồ sơ giao dịch và phối hợp pháp lý."),
    ],
    "fullstack": [
        ("Frontend nền tảng", "HTML/CSS responsive, JavaScript/TypeScript, React component/state/API call."),
        ("Backend Java", "Java core, Spring Boot, REST API, validation, exception handling."),
        ("Database", "SQL, schema design, JOIN, index cơ bản, transaction."),
        ("Integration", "JWT auth, upload file, phân quyền, gọi API frontend-backend."),
        ("Deployment", "Docker cơ bản, env config, deploy một app full-stack hoàn chỉnh."),
    ],
    "frontend": [
        ("JavaScript/TypeScript", "Nắm async/await, fetch API, module, typing cơ bản."),
        ("React", "Component, hooks, state, routing, form validation."),
        ("UI/CSS", "Responsive layout, Bootstrap/Tailwind, accessibility cơ bản."),
        ("API integration", "Gọi REST API, xử lý loading/error/empty state."),
    ],
    "backend": [
        ("Java/Spring Boot", "REST controller, service, repository, validation, security cơ bản."),
        ("SQL", "Thiết kế bảng, query, transaction, index."),
        ("API quality", "Pagination, filtering, error response, logging."),
        ("Deployment", "Docker, config theo môi trường, kiểm thử API."),
    ],
}


def _infer_career_track(user_msg):
    text = norm_text(user_msg or "")
    if any(_profile_term_in_text(term, text) for term in TARGET_PROFILES["customer_service"]["terms"]):
        return "customer_service"
    if any(_profile_term_in_text(term, text) for term in TARGET_PROFILES["driver_logistics"]["terms"]):
        return "driver_logistics"
    if any(_profile_term_in_text(term, text) for term in TARGET_PROFILES["education_english"]["terms"]):
        return "education_english"
    if any(term in text for term in ["bat dong san", "bds", "real estate", "moi gioi", "sale", "sales", "ban hang", "kinh doanh"]):
        return "sales_real_estate"
    if "full stack" in text or "fullstack" in text or ("frontend" in text and "backend" in text):
        return "fullstack"
    if "frontend" in text:
        return "frontend"
    if "backend" in text or "java" in text:
        return "backend"
    return "general"


def _build_out_of_scope_reply():
    return (
        "Mình không chắc về thông tin này vì nó nằm ngoài phạm vi Mock Interview. "
        "Hiện tại mình chỉ trả lời các nội dung liên quan đến **JD, CV của bạn, kỹ năng, "
        "gợi ý công việc, lộ trình cải thiện CV và luyện phỏng vấn**. "
        "Bạn vui lòng hỏi đúng trọng tâm JD/CV để mình tư vấn chính xác hơn."
    )


def _build_career_advisory_reply(user_state, user_msg):
    user_role = user_state.get("user_role_can", "Unknown")
    user_skills = set((user_state.get("user_prob") or {}).keys())
    top_matches = _top_match_snapshots(user_state, limit=2)
    track = _infer_career_track(user_msg)

    if track == "general":
        return _build_interview_advisory_reply(user_state, "cv_advice")

    roadmap = CAREER_ROADMAPS[track]
    existing = []
    missing = []
    for skill, why in roadmap:
        skill_norm = norm_text(skill)
        has_skill = any(norm_text(s) in skill_norm or skill_norm in norm_text(s) for s in user_skills)
        if has_skill:
            existing.append(skill)
        else:
            missing.append((skill, why))

    track_label = {
        "education_english": "Giáo viên tiếng Anh",
        "sales_real_estate": "Sales bất động sản",
        "fullstack": "Full-stack Web Developer",
        "frontend": "Frontend Developer",
        "backend": "Backend Java Developer",
    }[track]

    lines = [
        f"Bạn có thể đi theo hướng **{track_label}**, nhưng nên trình bày rõ trong CV để hệ thống/JD không hiểu bạn chỉ là **{user_role}**.",
    ]
    if top_matches:
        best = top_matches[0]
        lines.append(
            f"Hiện job match cao nhất là **{best['title']}** ({best['score']}%). "
            f"Điểm mạnh đang thấy: {', '.join(best['matched'][:4]) if best['matched'] else 'chưa rõ'}."
        )

    if existing:
        lines.append(f"\nKỹ năng đã có tín hiệu: {', '.join(existing[:4])}.")

    lines.append("\nNên bổ sung/nhấn mạnh theo thứ tự:")
    for idx, (skill, why) in enumerate(missing[:5], start=1):
        lines.append(f"{idx}. **{skill}**: {why}")

    if track == "education_english":
        lines.append(
            "\nHoạt động nên đưa vào CV: dạy kèm/trợ giảng, thiết kế giáo án mẫu, lớp demo, kết quả học viên hoặc chứng chỉ tiếng Anh."
        )
    elif track == "customer_service":
        lines.append(
            "\nHoạt động nên đưa vào CV: hỗ trợ khách hàng/người dùng, xử lý phản hồi, tư vấn qua chat/call/email, dùng CRM/ticket và kết quả đo được."
        )
    elif track == "driver_logistics":
        lines.append(
            "\nThông tin nên đưa vào CV: hạng bằng lái, kinh nghiệm lái/giao nhận, tuyến đường quen thuộc, loại xe, sức khỏe, tính đúng giờ và an toàn."
        )
    elif track == "sales_real_estate":
        lines.append(
            "\nHoạt động nên đưa vào CV: case tìm kiếm khách hàng, tư vấn sản phẩm, chăm sóc lead, chốt lịch hẹn/chốt hợp đồng và kết quả đo được."
        )
    elif track == "fullstack":
        lines.append(
            "\nProject nên thêm vào CV: một website full-stack dùng **React + Spring Boot/Java + SQL**, "
            "có đăng nhập JWT, CRUD, tìm kiếm/lọc, upload file hoặc dashboard. "
            "Ghi rõ bạn làm cả frontend, backend, database và deploy."
        )
    elif track == "frontend":
        lines.append(
            "\nProject nên thêm vào CV: dashboard hoặc job-search UI gọi API thật, có responsive, loading/error state và form validation."
        )
    else:
        lines.append(
            "\nProject nên thêm vào CV: REST API Java/Spring Boot có database, auth, phân quyền, test API và Docker."
        )

    return "\n".join(lines)


AI_SKILL_ROADMAP = [
    ("Python", "Nền tảng bắt buộc để xử lý dữ liệu, train/inference model và viết demo AI."),
    ("SQL", "Cần cho Data/AI vì dữ liệu thường nằm trong database, phải biết query và chuẩn bị dữ liệu."),
    ("Data Science", "Bao gồm pandas, numpy, thống kê cơ bản và đánh giá mô hình."),
    ("Deep Learning", "Nền tảng cho CV, NLP, LLM; nên biết CNN/RNN/Transformer ở mức ứng dụng."),
    ("PyTorch", "Framework phổ biến để xây dựng và fine-tune model AI."),
    ("TensorFlow", "Hữu ích nếu JD yêu cầu production hoặc ecosystem TensorFlow/Keras."),
    ("NLP", "Phù hợp nếu bạn muốn làm chatbot, text classification, information extraction."),
    ("Computer Vision", "Phù hợp nếu bạn muốn làm xử lý ảnh, detection, OCR, camera AI."),
    ("LLM", "Nên biết prompt, function calling/tool use, đánh giá output và giới hạn hallucination."),
    ("RAG", "Rất thực tế cho đồ án/doanh nghiệp: embedding, vector database, retrieval, reranking."),
    ("MLOps", "Triển khai model, API inference, monitoring và quản lý version model/dataset."),
]


def _ai_related_job_snapshots(user_state, limit=3):
    ai_roles = {"AI Engineer", "Data Scientist", "Data Engineer", "Data Analyst", "Software Engineer", "Backend Developer"}
    ai_terms = ["ai", "artificial intelligence", "machine learning", "deep learning", "llm", "rag", "nlp", "computer vision"]
    snapshots = []
    for job_node, score, explain in (user_state.get("scores") or []):
        info = app_state.get("job_info", {}).get(job_node, {})
        text = norm_text(f"{info.get('title', '')} {info.get('description', '')} {info.get('requirements', '')}")
        role = info.get("role_can", "")
        if role not in ai_roles and not any(term in text for term in ai_terms):
            continue
        evidence = explain.get("evidence", {}) if isinstance(explain, dict) else {}
        skill_evidence = evidence.get("skill", {}) if isinstance(evidence, dict) else {}
        snapshots.append({
            "title": info.get("title", "Unknown"),
            "company": info.get("company", "N/A"),
            "score": round(float(score or 0) * 100, 1),
            "matched": _skill_names(skill_evidence.get("matched_skills"), 4),
            "missing": _skill_names(skill_evidence.get("missing_skills"), 5),
        })
        if len(snapshots) >= limit:
            break
    return snapshots


def _build_ai_advisory_reply(user_state):
    user_skills = set((user_state.get("user_prob") or {}).keys())
    existing_ai = [skill for skill in user_skills if skill in {name for name, _ in AI_SKILL_ROADMAP}]
    recommended = [(skill, why) for skill, why in AI_SKILL_ROADMAP if skill not in user_skills]
    ai_jobs = _ai_related_job_snapshots(user_state, limit=3)

    lines = []
    if existing_ai:
        lines.append(f"CV của bạn đã có tín hiệu liên quan AI/Data: {', '.join(existing_ai[:6])}.")
    else:
        lines.append("CV của bạn chưa thể hiện rõ hướng AI. Nếu bạn muốn đi AI, cần bổ sung project và keyword AI cụ thể.")

    if ai_jobs:
        lines.append("\nCác job AI/Data/Software gần nhất trong hệ thống:")
        for idx, job in enumerate(ai_jobs, start=1):
            missing = ", ".join(job["missing"][:3]) if job["missing"] else "ít gap chính"
            matched = ", ".join(job["matched"][:3]) if job["matched"] else "chưa rõ"
            lines.append(
                f"{idx}. **{job['title']}** - {job['company']} ({job['score']}%)\n"
                f"   Match: {matched}. Nên bổ sung: {missing}."
            )

    lines.append("\nNếu mục tiêu là AI Engineer/AI Backend, nên ưu tiên cải thiện:")
    for idx, (skill, why) in enumerate(recommended[:6], start=1):
        lines.append(f"{idx}. **{skill}**: {why}")

    lines.append(
        "\nProject nên đưa vào CV: xây chatbot RAG cho tài liệu PDF/JD, phân loại CV-job match, "
        "hoặc Computer Vision demo. Mỗi project nên ghi rõ dataset, model/framework, API/demo, và kết quả đo được."
    )
    return "\n".join(lines)


def _build_interview_advisory_reply(user_state, intent):
    user_role = user_state.get("user_role_can", "Unknown")
    user_skills = list((user_state.get("user_prob") or {}).keys())

    if intent == "out_of_scope":
        return _build_out_of_scope_reply()
    if isinstance(intent, tuple) and intent[0] == "career_advice":
        return _build_career_advisory_reply(user_state, intent[1])

    top_matches = _top_match_snapshots(user_state, limit=3)

    if not top_matches:
        return (
            "Mình chưa có kết quả matching để tư vấn chính xác. "
            "Bạn hãy upload/scan CV trước, sau đó mình sẽ chỉ ra job phù hợp, skill còn thiếu và hướng cải thiện CV."
        )

    best = top_matches[0]
    lines = []

    if intent == "ai_advice":
        return _build_ai_advisory_reply(user_state)

    if intent == "skill_gap":
        missing = best["missing"] or []
        if missing:
            lines.append(f"Với job phù hợp nhất hiện tại là **{best['title']}** ({best['score']}%), CV của bạn nên bổ sung trước:")
            for idx, skill in enumerate(missing[:5], start=1):
                lines.append(f"{idx}. **{skill}**")
        else:
            lines.append(f"Với job **{best['title']}**, hệ thống chưa thấy skill gap lớn từ dữ liệu hiện tại.")
        if best["matched"]:
            lines.append(f"\nĐiểm mạnh đang có: {', '.join(best['matched'][:5])}.")
        lines.append("\nƯu tiên cải thiện CV: thêm project thật, công nghệ đã dùng, vai trò cá nhân và kết quả đo được.")
        return "\n".join(lines)

    if intent == "job_fit":
        lines.append(f"Dựa trên CV, role nhận diện là **{user_role}**. Các công việc phù hợp nhất hiện tại:")
        for item in top_matches:
            matched = ", ".join(item["matched"][:3]) if item["matched"] else "chưa rõ skill match"
            missing = ", ".join(item["missing"][:3]) if item["missing"] else "ít gap chính"
            lines.append(
                f"{item['rank']}. **{item['title']}** - {item['company']} ({item['score']}%, {item['city']})\n"
                f"   Match: {matched}. Cần bổ sung: {missing}."
            )
        lines.append("\nKhuyến nghị: ưu tiên ứng tuyển job top 1-3, đồng thời chỉnh CV theo đúng từ khóa trong JD.")
        return "\n".join(lines)

    lines.append(f"CV của bạn đang được hệ thống hiểu là **{user_role}**.")
    if user_skills:
        lines.append(f"Skill nổi bật: {', '.join(user_skills[:8])}.")
    lines.append(f"Job phù hợp nhất: **{best['title']}** ({best['score']}%).")
    if best["missing"]:
        lines.append(f"Cần bổ sung/nhấn mạnh thêm: {', '.join(best['missing'][:5])}.")
    lines.append("Cách cải thiện nhanh: viết 2-3 project theo mẫu: bài toán, công nghệ, phần bạn làm, kết quả định lượng.")
    return "\n".join(lines)


def _ollama_interview_reply(user_msg, history, context, topic_start=None):
    """Use local Ollama as interviewer when available; return None on failure."""
    client = get_ollama_client()
    ok, message = client.is_available(timeout=1)
    if not ok:
        app.logger.info("[interview_ollama] unavailable: %s", message)
        return None

    recent_history = _normalize_interview_history(history)[-8:]
    transcript = "\n".join(
        f"{item.get('role', 'unknown')}: {item.get('content', '')[:900]}"
        for item in recent_history
        if item.get('content')
    )
    if user_msg == "init_interview":
        user_prompt = "Start the mock interview with a short greeting and the first tailored question."
    else:
        user_prompt = f"Candidate answer: {user_msg}"

    system = (
        "You are a pragmatic Vietnamese technical interviewer for a job matching app. "
        "Interview one candidate for the target job. Respond mostly in Vietnamese, with short English terms only when useful. "
        "Do not roleplay as the candidate. Do not answer your own question. "
        "Each reply must have exactly three parts: "
        "1) one brief acknowledgement or coaching comment, "
        "2) one short assessment of the candidate's previous answer when available, "
        "3) exactly one next interview question. "
        "Keep the response under 140 words. Ask practical questions tied to the candidate CV skills, target job, and missing skills. "
        "If the answer is too short, ask the candidate to give a concrete STAR example with situation, action, result."
    )

    context_text = json.dumps(context, ensure_ascii=False)
    messages = [
        {"role": "system", "content": system},
        {
            "role": "user",
            "content": (
                f"Interview context JSON:\n{context_text}\n\n"
                f"Topic requested: {topic_start or 'auto'}\n"
                f"Recent transcript:\n{transcript or '(empty)'}\n\n"
                f"{user_prompt}"
            ),
        },
    ]

    try:
        reply = client.chat(messages, timeout=45, temperature=0.25)
    except Exception as exc:
        app.logger.warning("[interview_ollama] chat failed: %s", exc)
        return None

    return reply.strip() if reply else None


def _ollama_rag_advisory_reply(user_msg, history, user_state):
    """Use RAG context for career/CV/JD advisory questions when possible."""
    retrieved_payload = {"retrieved_jobs": [], "source": "not_attempted", "error": None}
    try:
        retrieved_payload = retrieve_jobs_for_question(
            user_state.get('cv_text') or "",
            user_msg or "",
            top_k=5,
        )
        app.logger.info(
            "[rag_interview] source=%s retrieved=%s error=%s",
            retrieved_payload.get('source'),
            len(retrieved_payload.get('retrieved_jobs') or []),
            retrieved_payload.get('error'),
        )
    except Exception as exc:
        app.logger.warning("[rag_interview] retrieval failed: %s", exc)
        retrieved_payload = {"retrieved_jobs": [], "source": "error", "error": str(exc)}

    client = get_ollama_client()
    ok, message = client.is_available(timeout=1)
    if not ok:
        app.logger.info("[rag_interview] ollama unavailable: %s", message)
        return None, retrieved_payload, message

    try:
        messages = build_rag_interview_messages(user_msg, history, user_state, retrieved_payload)
        reply = client.chat(messages, timeout=60, temperature=0.2)
        return (reply.strip() if reply else None), retrieved_payload, None
    except Exception as exc:
        app.logger.warning("[rag_interview] ollama failed: %s", exc)
        return None, retrieved_payload, str(exc)


def _build_rag_advisory_fallback(user_state, retrieved_payload):
    """Deterministic fallback that still uses retrieved JD context."""
    return _build_standard_advisory_reply(user_state, "career_advice", "", retrieved_payload)


@app.route('/interview/chat', methods=['POST'])
def interview_chat():
    request_started_at = perf_counter()
    user_state = get_user_state()
    """Smart Bilingual AI Interview — analyzes user responses with NLP"""
    if user_state.get('cv_text') is None:
        return jsonify({'reply': "I'm ready to interview you! Please upload your CV first so I can tailor the questions to your experience.\n\n(Tôi đã sẵn sàng phỏng vấn bạn! Vui lòng tải CV lên trước để tôi có thể điều chỉnh câu hỏi phù hợp với kinh nghiệm của bạn.)"})

    data = request.json
    user_msg = data.get('message', '')
    history = data.get('history', [])
    topic_start = data.get('topic_start', None)  # e.g. 'behavioral_star'

    # ── Context from state ──
    user_role = user_state.get('user_role_can', 'Professional')
    user_skills = list(user_state.get('user_prob', {}).keys())
    
    target_job = "the position"
    if user_state.get('scores') and len(user_state['scores']) > 0:
        target_job = app_state['job_info'][user_state['scores'][0][0]]['title']

    turn_count = len([h for h in history if h.get('role') == 'user'])
    
    skill_1 = user_skills[0] if len(user_skills) > 0 else 'your primary skill'
    skill_2 = user_skills[1] if len(user_skills) > 1 else 'another technical area'
    skill_3 = user_skills[2] if len(user_skills) > 2 else 'a relevant tool'

    # ── Analyze user's previous response ──
    analysis = _analyze_response(user_msg, user_skills) if user_msg != 'init_interview' else None
    intent = _interview_user_intent(user_msg)
    
    # ── Check if response is too shallow (greeting, "ok", "yes", etc.) ──
    is_shallow = False
    if analysis and analysis['depth_score'] < 15 and analysis['word_count'] < 10:
        is_shallow = True

    # ── Compute effective_turn: shallow responses don't advance the question ──
    # Count how many previous user messages were also shallow (from history)
    effective_turn = turn_count
    if is_shallow and turn_count > 0:
        effective_turn = max(turn_count - 1, 0)  # Stay on current question

    if intent != "interview":
        retrieved_payload = {"retrieved_jobs": [], "source": "not_attempted", "error": None}
        rag_error = None
        if intent == "out_of_scope":
            reply = _build_out_of_scope_reply()
            source = "advisory"
        else:
            target_phrase = _extract_target_phrase(user_msg)
            if target_phrase:
                retrieved_payload = _fast_advisory_retrieval(user_msg, top_k=8)
            else:
                try:
                    retrieved_payload = retrieve_jobs_for_question(
                        user_state.get('cv_text') or "",
                        user_msg or "",
                        top_k=8,
                    )
                except Exception as exc:
                    app.logger.warning("[interview_chat] advisory retrieval failed: %s", exc)
                    rag_error = str(exc)
                    retrieved_payload = {"retrieved_jobs": [], "source": "error", "error": rag_error}
            reply = _build_standard_advisory_reply(user_state, intent, user_msg, retrieved_payload)
            source = 'rag_advisory'
        latency_ms = (perf_counter() - request_started_at) * 1000
        app.logger.info(
            "[interview_chat] latency_ms=%.2f source=%s intent=%s turn=%s",
            latency_ms,
            source,
            intent,
            turn_count + 1,
        )
        return jsonify({
            'reply': reply,
            'turn': turn_count + 1,
            'total_turns': 10,
            'analysis': analysis,
            'source': source,
            'intent': intent,
            'rag': {
                'source': retrieved_payload.get('source'),
                'retrieved_count': len(retrieved_payload.get('retrieved_jobs') or []),
                'error': retrieved_payload.get('error') or rag_error,
            },
            'history_contract': {
                'user_turn_requires_analysis': True,
                'analysis_nullable': True
            },
            'shallow': False
        })

    interview_context = _build_interview_context(
        user_state, target_job, user_role, user_skills, analysis, turn_count
    )
    try:
        rag_payload = retrieve_jobs_for_question(
            user_state.get('cv_text') or "",
            target_job if user_msg == "init_interview" else user_msg,
            top_k=3,
        )
        interview_context["retrieved_jd_context"] = rag_payload.get("retrieved_jobs") or []
        interview_context["retriever_source"] = rag_payload.get("source")
    except Exception as exc:
        app.logger.warning("[interview_chat] non-blocking RAG context failed: %s", exc)
    ollama_reply = _ollama_interview_reply(
        user_msg, history, interview_context, topic_start=topic_start
    )
    if ollama_reply:
        latency_ms = (perf_counter() - request_started_at) * 1000
        app.logger.info(
            "[interview_chat] latency_ms=%.2f source=ollama shallow=%s turn=%s topic_start=%s",
            latency_ms,
            is_shallow,
            turn_count + 1,
            topic_start
        )
        return jsonify({
            'reply': ollama_reply,
            'turn': turn_count + 1,
            'total_turns': 10,
            'analysis': analysis,
            'source': 'ollama',
            'history_contract': {
                'user_turn_requires_analysis': True,
                'analysis_nullable': True
            },
            'shallow': is_shallow
        })
    
    # ── Build reply ── 
    if turn_count == 0:
        # Opening — no analysis needed
        reply = (f"Hello! I am your AI Interviewer. Based on your profile, I see you have a strong background as a **{user_role}**. "
                 f"We are considering you for the **{target_job}** role.\n\n"
                 f"(Chào bạn! Tôi là Người phỏng vấn AI. Dựa trên hồ sơ của bạn, tôi thấy bạn có nền tảng vững chắc là **{user_role}**. "
                 f"Chúng tôi đang xem xét bạn cho vị trí **{target_job}**.)\n\n")
        q = INTERVIEW_QUESTIONS['intro']
        reply += f"{q['en']}\n\n({q['vi']})"

    elif topic_start and topic_start in INTERVIEW_QUESTIONS:
        # ── Topic chip was clicked: jump directly to that question ──
        ack_en, ack_vi = _build_acknowledgment(analysis, user_msg) if analysis else ("Great!", "Tuyệt!")
        q = INTERVIEW_QUESTIONS[topic_start]
        q_en = q['en'].format(skill=skill_1, skill_1=skill_1, skill_2=skill_2, skill_3=skill_3)
        q_vi = q['vi'].format(skill=skill_1, skill_1=skill_1, skill_2=skill_2, skill_3=skill_3)
        reply = f"{ack_en}\n\n{q_en}\n\n({ack_vi}\n\n{q_vi})"

    elif is_shallow:
        # ── Response too short / just a greeting — re-ask the current question ──
        import random
        prev_q_key = QUESTION_ORDER[min(effective_turn, len(QUESTION_ORDER) - 1)]
        prev_q = INTERVIEW_QUESTIONS[prev_q_key]
        prev_q_en = prev_q['en'].format(skill=skill_1, skill_1=skill_1, skill_2=skill_2, skill_3=skill_3)
        prev_q_vi = prev_q['vi'].format(skill=skill_1, skill_1=skill_1, skill_2=skill_2, skill_3=skill_3)
        
        nudge_en = random.choice([
            "I appreciate that! But could you go into more detail?",
            "Thanks! I'd love to hear a more detailed answer.",
            "Got it! Could you elaborate a bit more on that?",
            "I see! Can you share more specifics so I can understand your experience better?",
        ])
        nudge_vi = random.choice([
            "Cảm ơn! Nhưng bạn có thể trả lời chi tiết hơn không?",
            "Tôi hiểu! Bạn có thể chia sẻ thêm chi tiết không?",
            "Tốt! Bạn có thể nói rõ hơn một chút không?",
        ])
        
        reply = (f"{nudge_en}\n\n"
                 f"💡 **Tip**: Try to include specific examples, tools you used, and measurable outcomes.\n\n"
                 f"{prev_q_en}\n\n"
                 f"({nudge_vi}\n\n"
                 f"💡 **Mẹo**: Hãy thử đưa vào ví dụ cụ thể, công cụ đã dùng, và kết quả đo lường được.\n\n"
                 f"{prev_q_vi})")

    elif effective_turn >= 10:
        # Final
        ack_en, ack_vi = _build_acknowledgment(analysis, user_msg)
        reply = (f"{ack_en}\n\nThank you for your time! This has been a very productive interview. "
                 "You can click **\"End Session\"** to see your summary.\n\n"
                 f"({ack_vi}\n\nCảm ơn bạn! Đây là buổi phỏng vấn rất hiệu quả. "
                 "Nhấn **\"End Session\"** để xem tóm tắt.)")
    
    else:
        # ── Smart response: Acknowledgment + Next Question ──
        ack_en, ack_vi = _build_acknowledgment(analysis, user_msg)
        
        # Determine next question category
        q_key = QUESTION_ORDER[min(effective_turn, len(QUESTION_ORDER) - 1)]
        q = INTERVIEW_QUESTIONS[q_key]
        
        # Format question with skill placeholders
        q_en = q['en'].format(skill=skill_1, skill_1=skill_1, skill_2=skill_2, skill_3=skill_3)
        q_vi = q['vi'].format(skill=skill_1, skill_1=skill_1, skill_2=skill_2, skill_3=skill_3)
        
        # If user mentioned skills in their answer, dynamically adjust the next skill question
        if q_key in ('skill_deep_1', 'skill_deep_2', 'technical_design') and analysis['mentioned_skills']:
            # Ask about a skill they DIDN'T mention yet for variety
            unmentioned = [s for s in user_skills[:6] if s.lower() not in 
                          [ms.lower() for ms in analysis['mentioned_skills']]]
            if unmentioned:
                pick = unmentioned[0]
                q_en = q['en'].format(skill=pick, skill_1=pick, skill_2=skill_2, skill_3=skill_3)
                q_vi = q['vi'].format(skill=pick, skill_1=pick, skill_2=skill_2, skill_3=skill_3)
        
        reply = f"{ack_en}\n\n{q_en}\n\n({ack_vi}\n\n{q_vi})"
    
    latency_ms = (perf_counter() - request_started_at) * 1000
    app.logger.info(
        "[interview_chat] latency_ms=%.2f shallow=%s turn=%s topic_start=%s",
        latency_ms,
        is_shallow,
        turn_count + 1,
        topic_start
    )

    return jsonify({
        'reply': reply,
        'turn': turn_count + 1,
        'total_turns': 10,
        'analysis': analysis,
        'source': 'rule_based',
        'history_contract': {
            'user_turn_requires_analysis': True,
            'analysis_nullable': True
        },
        'shallow': is_shallow  # Tell frontend this was a shallow response
    })


def _normalize_interview_history(history):
    """Normalize chat history into a stable schema."""
    normalized = []
    for turn in history or []:
        if not isinstance(turn, dict):
            continue
        role = turn.get('role')
        content = turn.get('content', '')
        item = {
            'role': role,
            'content': content
        }
        if role == 'user':
            item['analysis'] = turn.get('analysis')
        elif 'analysis' in turn:
            item['analysis'] = turn.get('analysis')
        normalized.append(item)
    return normalized


def _extract_user_turn_analysis(history, idx, user_turn):
    """
    Prefer analysis on the user turn (new schema), then fallback to nearest following AI turn (legacy schema).
    """
    analysis = user_turn.get('analysis')
    if isinstance(analysis, dict):
        return analysis

    for next_turn in history[idx + 1:]:
        if next_turn.get('role') != 'ai':
            continue
        ai_analysis = next_turn.get('analysis')
        if isinstance(ai_analysis, dict):
            return ai_analysis
        break
    return None


@app.route('/interview/summary', methods=['POST'])
def interview_summary():
    user_state = get_user_state()
    """Generate interview assessment summary"""
    data = request.json
    history = _normalize_interview_history(data.get('history', []))
    
    user_role = user_state.get('user_role_can', 'Professional')
    user_skills = list(user_state.get('user_prob', {}).keys())[:8]
    
    target_job = "the position"
    match_score = 0
    if user_state.get('scores') and len(user_state['scores']) > 0:
        target_job = app_state['job_info'][user_state['scores'][0][0]]['title']
        match_score = round(user_state['scores'][0][1] * 100, 1)
    
    user_turns = [h for h in history if h.get('role') == 'user']
    user_turn_analyses = []
    for idx, h in enumerate(history):
        if h.get('role') == 'user':
            user_turn_analyses.append(_extract_user_turn_analysis(history, idx, h))
    questions_answered = len(user_turns)
    
    # Determine covered topics based on turn count
    topics = []
    topic_labels = [
        "Self Introduction", "Skill Deep-Dive", "Multi-Skill Integration",
        "Behavioral (STAR)", "Technical Design", "Teamwork & Communication",
        "Growth Areas", "Motivation & Culture", "Leadership", "Q&A"
    ]
    for i in range(min(questions_answered, len(topic_labels))):
        topics.append(topic_labels[i])
    
    # 1. Technical Score (Depth)
    tech_depths = [
        a.get('depth_score', 0)
        for a in user_turn_analyses
        if isinstance(a, dict) and a.get('depth_score') is not None
    ]
    avg_tech = sum(tech_depths)/len(tech_depths) if tech_depths else 0
    
    # 2. Communication Score (Word count & Variety)
    word_counts = [len(h.get('content', '').split()) for h in user_turns]
    avg_words = round(sum(word_counts)/len(word_counts), 1) if word_counts else 0
    comm_variety = [len(set(h.get('content', '').split())) for h in user_turns]
    avg_comm = min((sum(comm_variety)/len(comm_variety))/30 * 100, 100) if comm_variety else 0
    
    # 3. Confidence/Structure (STAR check)
    stars_found = 0
    total_star_possible = questions_answered * 4
    for analysis in user_turn_analyses:
        if isinstance(analysis, dict) and isinstance(analysis.get('star_analysis'), dict):
            stars_found += sum(analysis['star_analysis'].values())
    star_score = (stars_found / total_star_possible * 100) if total_star_possible > 0 else 0

    # Assessment logic
    overall = (avg_tech * 0.5) + (avg_comm * 0.2) + (star_score * 0.3)
    
    if overall > 80:
        assessment = "Expert"
        feedback = "Outstanding performance! You provided deep technical insights and structured your answers perfectly using the STAR method."
        feedback_vi = "Tâm điểm tuyệt vời! Bạn đã đưa ra những hiểu biết kỹ thuật sâu sắc và cấu trúc câu trả lời hoàn hảo bằng phương pháp STAR."
    elif overall > 60:
        assessment = "Strong"
        feedback = "Very good session. You demonstrated solid technical knowledge and clear communication."
        feedback_vi = "Buổi phỏng vấn rất tốt. Bạn đã thể hiện kiến thức kỹ thuật vững chắc và khả năng giao tiếp rõ ràng."
    elif overall > 40:
        assessment = "Average"
        feedback = "Decent start. Try to provide more concrete examples and quantitative results in your future sessions."
        feedback_vi = "Khởi đầu khá ổn. Hãy cố gắng đưa ra nhiều ví dụ cụ thể và kết quả đo lường được trong các buổi tới."
    else:
        assessment = "Developing"
        feedback = "Focus on elaborating more on your actions and the specific impact you had in projects."
        feedback_vi = "Hãy tập trung vào việc mô tả chi tiết hơn các hành động và tác động cụ thể của bạn trong các dự án."

    return jsonify({
        'questions_answered': questions_answered,
        'topics_covered': topics,
        'assessment': assessment,
        'scores': {
            'technical': round(avg_tech, 1),
            'communication': round(avg_comm, 1),
            'structure': round(star_score, 1),
            'overall': round(overall, 1)
        },
        'feedback': feedback,
        'feedback_vi': feedback_vi,
        'history_contract': {
            'user_turn_requires_analysis': True,
            'analysis_nullable': True,
            'summary_reads_legacy_ai_analysis': True
        },
        'detected_skills': sorted(list(set([
            s for analysis in user_turn_analyses
            if isinstance(analysis, dict)
            for s in (analysis.get('mentioned_skills') or [])
            if s
        ]))),
        'avg_response_words': avg_words,
        'target_job': target_job,
        'match_score': match_score,
        'top_skills': user_skills,
        'role': user_role
    })

@app.route('/api/user-profile')
def user_profile():
    user_state = get_user_state()
    """Get summarized user profile for UI widgets"""
    if user_state.get('cv_text') is None:
        return jsonify({'active': False})
    
    target_job = "N/A"
    match_score = 0
    if user_state.get('scores') and len(user_state['scores']) > 0:
        best_job_id = user_state['scores'][0][0]
        target_job = app_state['job_info'][best_job_id]['title']
        match_score = user_state['scores'][0][1]

    return jsonify({
        'active': True,
        'role': user_state.get('user_role_can', 'Unknown'),
        'skills_count': len(user_state.get('user_prob', {})),
        'target_job': target_job,
        'match_score': round(match_score * 100, 1),
        'city': user_state.get('user_city', 'Unknown')
    })

@app.route('/api/cv-data')
def cv_data():
    user_state = get_user_state()
    """Extract structured CV data for the CV Builder auto-fill"""
    if user_state.get('cv_text') is None:
        return jsonify({'active': False})
    
    cv_text = user_state['cv_text']
    
    # ── Extract personal info using regex ──
    # Email
    email_match = re.search(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', cv_text)
    email = email_match.group(0) if email_match else ''
    
    # Phone (Vietnamese & international formats)
    phone_match = re.search(r'(?:\+84|0)\s*\d[\d\s.\-]{7,12}', cv_text)
    phone = re.sub(r'\s+', '', phone_match.group(0)) if phone_match else ''
    
    # Name: try first non-empty line that looks like a name (2-4 capitalized words)
    name = ''
    for line in cv_text.split('\n')[:10]:
        line = line.strip()
        if not line or '@' in line or line.startswith('http') or len(line) > 60:
            continue
        words = line.split()
        if 2 <= len(words) <= 5 and all(w[0].isupper() for w in words if w.isalpha()):
            name = line
            break
    
    # LinkedIn
    linkedin_match = re.search(r'(?:linkedin\.com/in/|linkedin:\s*)(\S+)', cv_text, re.IGNORECASE)
    linkedin = f"linkedin.com/in/{linkedin_match.group(1)}" if linkedin_match else ''
    
    # ── Skills ──
    skills = list(user_state.get('user_prob', {}).keys())
    
    # ── Role / Title ──
    role = user_state.get('user_role_can', '')
    
    # ── Location ──
    city = user_state.get('user_city', '')
    
    # ── Summary: take first paragraph-like block that's > 50 chars ──
    summary = ''
    lines = cv_text.split('\n')
    for i, line in enumerate(lines):
        line = line.strip()
        if len(line) > 50 and not re.match(r'^[\w\s]{1,20}:$', line):
            # Skip lines that are mostly special chars or headers
            alpha_ratio = sum(1 for c in line if c.isalpha()) / max(len(line), 1)
            if alpha_ratio > 0.5:
                summary = line
                break
    
    # ── Education: look for university/college keywords ──
    edu_school = ''
    edu_major = ''
    edu_patterns = [
        r'(?:university|đại học|college|học viện|trường)[^\n]{0,80}',
        r'(?:bachelor|master|cử nhân|thạc sĩ|kỹ sư|engineer)[^\n]{0,80}'
    ]
    for pat in edu_patterns:
        m = re.search(pat, cv_text, re.IGNORECASE)
        if m:
            found = m.group(0).strip()
            if not edu_school:
                edu_school = found
            elif not edu_major:
                edu_major = found
            
    # ── Experience: look for job title patterns ──
    exp_role = role if role else ''
    exp_company = ''
    exp_desc = ''
    
    # Look for company names near role mentions
    company_patterns = [
        r'(?:at|tại|@)\s+([A-Z][A-Za-z\s&.]+(?:Inc|Corp|Ltd|LLC|Co|Company|Group|JSC|Technology|Solutions|Vietnam)?)',
        r'(?:company|công ty)[:\s]+([^\n]+)',
    ]
    for pat in company_patterns:
        m = re.search(pat, cv_text, re.IGNORECASE)
        if m:
            exp_company = m.group(1).strip()[:50]
            break
    
    # Look for bullet-point descriptions
    bullet_lines = []
    for line in lines:
        line = line.strip()
        if line.startswith(('•', '-', '●', '○', '▪', '*')) and len(line) > 10:
            bullet_lines.append(line)
            if len(bullet_lines) >= 5:
                break
    exp_desc = '\n'.join(bullet_lines) if bullet_lines else ''
    
    return jsonify({
        'active': True,
        'name': name,
        'title': role,
        'email': email,
        'phone': phone,
        'linkedin': linkedin,
        'location': city,
        'summary': summary,
        'skills': ', '.join(skills[:15]),
        'exp_role': exp_role,
        'exp_company': exp_company,
        'exp_desc': exp_desc,
        'edu_school': edu_school,
        'edu_major': edu_major,
    })


@app.route('/api/salary-estimate', methods=['POST'])
def salary_estimate():
    """Estimate salary based on role, experience, and skills from DB"""
    data = request.json
    role_query = data.get('role', '').lower()
    exp_year = int(data.get('exp', 0))
    location = data.get('location', '').lower()
    skills = data.get('skills', [])

    if app_state['df'] is None:
        return jsonify({
            'min': 1000 + (exp_year * 200),
            'max': 1800 + (exp_year * 300),
            'currency': 'USD (Est.)'
        })

    df = app_state['df']
    mask_role = df['job_title'].str.lower().str.contains(role_query, na=False)
    
    if 'remote' in location:
        mask_loc = df['location'].str.lower().str.contains('remote', na=False)
    elif location:
         mask_loc = df['location'].str.lower().str.contains(location, na=False)
    else:
        mask_loc = True

    subset = df[mask_role & mask_loc]
    if len(subset) < 3:
        subset = df[mask_role]

    if len(subset) == 0:
        return jsonify({'min': 1000, 'max': 2000, 'currency': 'USD'})

    salaries = []
    import re
    def parse_salary_str(s):
        s = str(s).lower().strip()
        if not s or 'thỏa thuận' in s: return None
        is_usd = 'usd' in s or '$' in s
        scale = 25000 if is_usd else 1000000 
        nums = re.findall(r'(\d+[.,]?\d*)', s.replace('.', '').replace(',', ''))
        nums = [float(n) for n in nums]
        if not nums: return None
        if len(nums) == 1:
             val = nums[0] * scale
             return (val, val)
        elif len(nums) >= 2:
             v1 = nums[0] * scale
             v2 = nums[1] * scale
             return (v1, v2)
        return None

    for s_str in subset['salary']:
        parsed = parse_salary_str(s_str)
        if parsed: salaries.append(parsed)
            
    if not salaries:
         return jsonify({'min': 1200, 'max': 2400, 'currency': 'USD'})

    mins = [s[0] for s in salaries]
    maxs = [s[1] for s in salaries]
    
    avg_min = np.mean(mins)
    avg_max = np.mean(maxs)
    
    # Experience Multiplier
    exp_multiplier = 0.7 + (exp_year * 0.1) # 10% increase per year
    exp_multiplier = min(max(exp_multiplier, 0.7), 2.5)
    
    # Skills Bonus (5% per selected skill, max 20%)
    skill_bonus = 1.0 + (min(len(skills), 4) * 0.05)
    
    final_min = (avg_min * exp_multiplier) / 25000
    final_max = (avg_max * exp_multiplier * skill_bonus) / 25000
    
    return jsonify({
        'min': int(final_min),
        'max': int(final_max),
        'currency': 'USD',
        'count': len(salaries)
    })

@app.route('/api/featured-jobs')
def featured_jobs():
    """Get featured job opportunities for home page"""
    if app_state['df'] is None:
        return jsonify({'jobs': []})
    
    df = app_state['df']
    
    # Get 6 random jobs (to have variety on refresh)
    sample_size = min(6, len(df))
    sampled_df = df.sample(n=sample_size)
    
    jobs = []
    for _, row in sampled_df.iterrows():
        # Determine job type badge
        location_lower = str(row.get('location', '')).lower()
        job_type_lower = str(row.get('job_type', '')).lower()
        
        if 'remote' in location_lower or 'từ xa' in location_lower:
            work_type = 'Remote'
            badge_class = 'bg-success bg-opacity-10 text-success'
        elif 'hybrid' in job_type_lower:
            work_type = 'Hybrid'
            badge_class = 'bg-primary bg-opacity-10 text-primary'
        else:
            work_type = 'On-site'
            badge_class = 'bg-warning bg-opacity-10 text-warning'
        
        # Get skills (first 3)
        skills_str = str(row.get('skills', ''))
        skills_list = [s.strip() for s in skills_str.split(',') if s.strip()][:3]
        if not skills_list:
            # Try to extract from requirements
            req_str = str(row.get('requirements', ''))
            common_skills = ['Python', 'Java', 'JavaScript', 'SQL', 'AWS', 'React', 'Node.js', 'Docker']
            skills_list = [s for s in common_skills if s.lower() in req_str.lower()][:3]
        
        jobs.append({
            'id': row.get('job_id', ''),
            'title': row.get('job_title', 'Unknown Role'),
            'company': row.get('company', 'Unknown Company'),
            'location': row.get('location', 'Vietnam'),
            'salary': row.get('salary', 'Thỏa thuận'),
            'url': row.get('job_url', '#'),
            'work_type': work_type,
            'badge_class': badge_class,
            'skills': skills_list
        })
    
    return jsonify({'jobs': jobs[:3]})  # Return only 3 jobs

@app.route('/api/search')
def api_search():
    """Real-time job search with advanced filtering and sorting"""
    query = request.args.get('q', '').lower()
    location = request.args.get('location', 'All Locations').lower()
    offset = int(request.args.get('offset', 0))
    limit = int(request.args.get('limit', 20))
    exp_levels = request.args.get('exp', '') # e.g. "intern,junior,senior,lead"
    job_types = request.args.get('type', '') # e.g. "full,part,remote"
    min_salary = int(request.args.get('min_salary', 0))
    sort_by = request.args.get('sort', 'newest')  # newest, relevance, salary
    if location in ('all', 'all locations'):
        location = ''
    if exp_levels.strip().lower() == 'all':
        exp_levels = ''
    if job_types.strip().lower() == 'all':
        job_types = ''
    
    if app_state['df'] is None:
        return jsonify({'jobs': [], 'has_more': False, 'total': 0})

    df = app_state['df']
    mask = pd.Series([True] * len(df), index=df.index)

    # 1. Keyword Search (support multiple keywords, all must match)
    if query:
        import re
        # Escape special regex characters in query
        query_escaped = re.escape(query)
        # Split into multiple keywords
        keywords = [kw.strip() for kw in query.split() if kw.strip()]
        
        search_cols = ['job_title', 'company', 'requirements', 'job_desc', 'skills', 'benefits', 'location']
        
        for keyword in keywords:
            keyword_escaped = re.escape(keyword.lower())
            kw_mask = pd.Series([False] * len(df), index=df.index)
            for col in search_cols:
                if col in df.columns:
                    kw_mask |= df[col].astype(str).str.lower().str.contains(keyword_escaped, na=False, regex=True)
            mask &= kw_mask

    # 2. Location Filter (Enhanced with VN mappings)
    if location and location != 'all locations':
        loc_map = {
            'ho chi minh city': 'hồ chí minh|hcm|tp. hcm|tphcm|sài gòn',
            'hanoi': 'hà nội|hanoi|hn',
            'da nang': 'đà nẵng|đà nẵng|dn',
            'remote': 'remote|từ xa|work from home|wfh'
        }
        pattern = loc_map.get(location, location)
        mask &= df['location'].str.lower().str.contains(pattern, na=False, regex=True)

    # 3. Job Type Filter (Enhanced)
    if job_types:
        type_list = [t.strip() for t in job_types.split(',') if t.strip()]
        if len(type_list) < 4:
            t_mask = pd.Series([False] * len(df), index=df.index)
            for t in type_list:
                if t == 'full': 
                    t_mask |= df['job_type'].str.lower().str.contains('toàn thời gian|full|fulltime|full-time', na=False, regex=True)
                elif t == 'part': 
                    t_mask |= df['job_type'].str.lower().str.contains('bán thời gian|part|parttime|part-time', na=False, regex=True)
                elif t == 'remote': 
                    t_mask |= df['location'].str.lower().str.contains('remote|từ xa|work from home|wfh', na=False, regex=True)
                elif t == 'contract':
                    t_mask |= df['job_type'].astype(str).str.lower().str.contains(r'hợp đồng|freelance|contract', na=False, regex=True)
            mask &= t_mask

    # 4. Experience Filter
    if exp_levels:
        exp_list = [e.strip() for e in exp_levels.split(',') if e.strip()]
        if len(exp_list) < 4:
            exp_mask = pd.Series([False] * len(df), index=df.index)

            text = (
                df.get('job_title', pd.Series('', index=df.index)).astype(str) + ' ' +
                df.get('experience', pd.Series('', index=df.index)).astype(str) + ' ' +
                df.get('requirements', pd.Series('', index=df.index)).astype(str) + ' ' +
                df.get('job_desc', pd.Series('', index=df.index)).astype(str)
            ).str.lower()

            for level in exp_list:
                if level == 'intern':
                    exp_mask |= text.str.contains(
                        r'intern|fresher|thực tập|sinh viên|trainee|mới tốt nghiệp|không yêu cầu kinh nghiệm|0 năm',
                        na=False, regex=True
                    )
                elif level == 'junior':
                    exp_mask |= text.str.contains(
                        r'junior|entry|nhân viên|1 năm|2 năm|1-2|0-2|ít nhất 1',
                        na=False, regex=True
                    )
                elif level == 'senior':
                    exp_mask |= text.str.contains(
                        r'senior|middle|expert|3 năm|4 năm|5 năm|3-5|từ 3',
                        na=False, regex=True
                    )
                elif level == 'lead':
                    exp_mask |= text.str.contains(
                        r'lead|leader|manager|head|director|trưởng|quản lý|architect',
                        na=False, regex=True
                    )

            mask &= exp_mask

    filtered_df = df[mask]

    # 5. Salary Filter
    if min_salary > 0:
        def check_salary(s_str):
            import re
            s_str = str(s_str).lower()
            if 'thỏa thuận' in s_str: return True
            nums = re.findall(r'(\d+)', s_str.replace('.', '').replace(',', ''))
            if not nums: return True
            is_usd = 'usd' in s_str or '$' in s_str
            val = float(nums[-1])
            if not is_usd: val = val / 25 
            return val >= min_salary
        
        filtered_df = filtered_df[filtered_df['salary'].apply(check_salary)]

    # 6. Sorting
    sort_applied = 'relevance_original_order'
    if sort_by == 'newest':
        # Priority: sort by normalized `job_id` from Excel (higher = newer)
        if 'job_id' in filtered_df.columns:
            filtered_df = filtered_df.copy()
            filtered_df['_sort_job_id'] = pd.to_numeric(filtered_df['job_id'], errors='coerce')
            if filtered_df['_sort_job_id'].notna().any():
                filtered_df = filtered_df.sort_values('_sort_job_id', ascending=False)
                sort_applied = 'job_id_numeric_desc'
            else:
                filtered_df = filtered_df.iloc[::-1]  # Fallback only when job_id is not parseable
                sort_applied = 'fallback_reverse_unparseable_job_id'
            filtered_df = filtered_df.drop(columns=['_sort_job_id'])
        else:
            filtered_df = filtered_df.iloc[::-1]
            sort_applied = 'fallback_reverse_missing_job_id'
    elif sort_by == 'salary':
        # Sort by salary (high to low)
        def extract_max_salary(s_str):
            import re
            s_str = str(s_str).lower()
            if 'thỏa thuận' in s_str: return 0
            nums = re.findall(r'(\d+)', s_str.replace('.', '').replace(',', ''))
            if not nums: return 0
            is_usd = 'usd' in s_str or '$' in s_str
            val = float(nums[-1])
            if not is_usd: val = val / 25
            return val
        filtered_df = filtered_df.copy()
        filtered_df['_sort_salary'] = filtered_df['salary'].apply(extract_max_salary)
        filtered_df = filtered_df.sort_values('_sort_salary', ascending=False)
        filtered_df = filtered_df.drop(columns=['_sort_salary'])
        sort_applied = 'salary_desc'
    # else: relevance - keep original order

    total_count = len(filtered_df)
    results = filtered_df.iloc[offset : offset + limit]
    
    output = []
    for _, row in results.iterrows():
        output.append({
            'id': row.get('job_id', ''),
            'title': row.get('job_title', 'Unknown Role'),
            'company': row.get('company', 'Unknown Company'),
            'location': row.get('location', 'Remote'),
            'salary': row.get('salary', 'Thỏa thuận'),
            'url': row.get('job_url', '#'),
            'type': row.get('job_type', 'Full-time')
        })
    
    if output:
        log_activity('match', 'Global Search', f"Found {total_count} jobs matching '{query}'")
        db_data = load_dashboard_data()
        db_data['stats']['matches'] += (1 if offset == 0 else 0) # Only count initial search
        save_dashboard_data(db_data)

    return jsonify({
        'jobs': output,
        'has_more': (offset + limit) < total_count,
        'total': total_count,
        'sort_applied': sort_applied
    })


def init_application():
    try:
        project_root = os.path.dirname(os.path.dirname(__file__))
        print("[INFO] Initializing NCKH Job Matching System...")
        
        # 1. Load Excel Data
        data_sources, df, data_health = load_job_database(project_root)
        print(f"[INFO] Loaded {len(df)} jobs from {len(data_sources)} source file(s).")
        for source, count in data_health.get("source_rows", {}).items():
            print(f"  - {source}: {count} rows")
        
        app_state['df'] = df
        app_state['data_sources'] = data_sources
        app_state['data_health'] = data_health
        
        # 2. Build Base Job Graph
        G = nx.DiGraph()
        init_rdf_graph()
        job_info = {}
        job_nodes, job_info = build_job_nodes(G, df, job_info)
        app_state['G'] = G
        app_state['job_nodes'] = job_nodes
        app_state['job_info'] = job_info
        configure_rag(job_info=job_info)
        print("RAG retriever configured with current JD catalog.")
        
        # 3. Pre-compute TF-IDF for all jobs
        print("Pre-computing TF-IDF vectors...")
        valid_job_nodes = [j for j in job_nodes if j in job_info]
        texts = [job_info[j]["text"] for j in valid_job_nodes]
        
        tfidf = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5),
            min_df=1, max_df=1.0, max_features=12000,
            sublinear_tf=True, lowercase=True
        )
        X = tfidf.fit_transform(texts)
        X = normalize(X)
        
        app_state['tfidf'] = tfidf
        app_state['X'] = X
        app_state['IDX'] = {j: i for i, j in enumerate(valid_job_nodes)}
        app_state['valid_job_nodes'] = valid_job_nodes
        
        # 4. Pre-compute Job-to-Job Similarities (SIMILAR_TO edges)
        print("Pre-calculating job-job similarities...")
        sim_edge_count = build_job_job_similar_edges(G, valid_job_nodes, job_info, app_state['IDX'], X)
        print(f"Added {sim_edge_count} SIMILAR_TO edges.")
        
        print("[SUCCESS] System Ready. Server starting on http://127.0.0.1:5000")
        app_state['is_ready'] = True
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[ERROR] Failed to initialize: {e}")


# NOTE: Do NOT run this file directly.
# Use: python main.py  (which calls init_application() first)
# Running web/app.py directly will skip init_application() → all requests crash.
if __name__ == "__main__":
    init_application()
    app.run(host="127.0.0.1", port=5000, debug=True)

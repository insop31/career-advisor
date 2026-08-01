from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app.extensions import db
from app.models import User, QuizAnswer
from app.routes.ai import get_career_advice
import markdown
import json
import re
import requests

quiz_bp = Blueprint('quiz', __name__, url_prefix='/quiz')

ALL_QUESTION_NAMES = [
    'question_1', 'question_2', 'question_3',
    'aptitude_q1', 'aptitude_q2', 'aptitude_q3', 'aptitude_q4', 'aptitude_q5',
    'logical_q1', 'logical_q2', 'logical_q3', 'logical_q4', 'logical_q5',
    'interest_q1', 'interest_q2', 'interest_q3', 'interest_q4', 'interest_q5'
]

# =========================================================
# ✨ Helper Functions
# =========================================================
def _markdown_to_html(md_text: str) -> str:
    """Convert Markdown text to HTML safely."""
    try:
        return markdown.markdown(md_text, extensions=['extra', 'sane_lists', 'nl2br'])
    except Exception:
        return "<p class='text-muted'>Error rendering AI content.</p>"


def _compute_performance_score(aptitude_scores, logical_scores, riasec_scores):
    """Compute user's overall performance score. FIX: Added robustness."""
    try:
        apt_total = sum(int(v) for v in aptitude_scores.values())
        log_total = sum(int(v) for v in logical_scores.values())
        
        # Guard against empty RIASEC scores for ZeroDivisionError
        if not riasec_scores:
            riasec_avg = 0.0
        else:
            riasec_total = sum(int(v) for v in riasec_scores.values())
            riasec_avg = riasec_total / len(riasec_scores)
            
        # Assuming max score per question is 5. Guard against division by zero if lists are empty.
        max_apt_score = 5 * len(aptitude_scores) if aptitude_scores else 1 
        max_log_score = 5 * len(logical_scores) if logical_scores else 1 

    except ValueError:
        # Handle case where score values are not valid integers (shouldn't happen with proper form validation)
        print("[ERROR] Score values in quiz are not valid integers.")
        return 0.0
    except Exception as e:
        print(f"[ERROR] Scoring failed: {e}")
        return 0.0

    apt_norm = (apt_total / max_apt_score) * 100
    log_norm = (log_total / max_log_score) * 100
    int_norm = (riasec_avg / 5.0) * 100 # Normalized to a max rating of 5

    # Weights: Aptitude (40%), Logical (40%), Interest (20%)
    score = 0.4 * apt_norm + 0.4 * log_norm + 0.2 * int_norm
    return round(score, 1)


# College fetching function removed as per previous request

# =========================================================
# 🧠 QUIZ ROUTES
# =========================================================
@quiz_bp.route('/start', methods=['GET', 'POST'])
def start_quiz():
    """Start or submit quiz. FIX: Improved validation and data deletion logic."""
    if 'user_id' not in session:
        flash("Please login to take the quiz.", "warning")
        return redirect(url_for('auth.login'))

    user = User.query.get(session['user_id'])
    if not user:
        flash("User session error. Please log in again.", "danger")
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        new_answers = []
        is_complete = True
        
        # 1. Collect and validate ALL answers
        for i, qname in enumerate(ALL_QUESTION_NAMES, start=1):
            answer = request.form.get(qname)
            if not answer or not answer.strip():
                is_complete = False
                break
            new_answers.append(QuizAnswer(user_id=user.id, question_id=i, answer=answer.strip()))

        if not is_complete or len(new_answers) < len(ALL_QUESTION_NAMES):
            flash("Please complete all required fields before submitting the quiz.", "danger")
            # FIX: Redirect to the quiz page without losing answers, forcing the user to complete it
            return redirect(url_for('quiz.start_quiz'))

        try:
            # 2. FIX: Clear old answers ONLY AFTER successful validation
            QuizAnswer.query.filter_by(user_id=user.id).delete()
            
            # 3. Save new answers
            for qa in new_answers:
                db.session.add(qa)
            
            db.session.commit()
            flash("Quiz submitted successfully! Generating report...", "success")
            return redirect(url_for('quiz.result'))
            
        except Exception as e:
            db.session.rollback()
            print(f"[ERROR] Failed to save quiz answers: {e}")
            flash("An error occurred while saving your quiz. Please try again.", "danger")
            return redirect(url_for('quiz.start_quiz'))

    return render_template('question.html')


# =========================================================
# 🧾 RESULT GENERATION
# =========================================================
@quiz_bp.route('/result')
def result():
    """Generate result report based on quiz and profile data."""
    if 'user_id' not in session:
        flash("Please login to view results.", "warning")
        return redirect(url_for('auth.login'))

    user = User.query.get(session['user_id'])
    if not user:
        flash("User session error. Please login again.", "danger")
        return redirect(url_for('auth.login'))

    answers = QuizAnswer.query.filter_by(user_id=user.id).order_by(QuizAnswer.question_id).all()
    if len(answers) < len(ALL_QUESTION_NAMES):
        flash("Please complete the quiz first.", "danger")
        return redirect(url_for('quiz.start_quiz'))

    # ✅ Build score maps (Aptitude, Logical, RIASEC sections omitted for brevity)
    ans_map = {}
    for a in answers:
        raw = a.answer.strip()
        try:
            ans_map[a.question_id] = int(raw)
        except Exception:
            ans_map[a.question_id] = raw

    def safe_get_int(qid):
        v = ans_map.get(qid, 0)
        try:
            return int(v)
        except Exception:
            return 0

    aptitude_scores = {f'Q{i-3}': safe_get_int(i) for i in range(4, 9)}
    logical_scores = {f'Q{i-8}': safe_get_int(i) for i in range(9, 14)}
    riasec_scores = {
        'Realistic': safe_get_int(14),
        'Investigative': safe_get_int(15),
        'Artistic': safe_get_int(16),
        'Social': safe_get_int(17),
        'Enterprising': safe_get_int(18)
    }

    # ✅ Fetch user profile (omitted for brevity)
    profile = getattr(user, 'profile', None)
    profile_data = {
        "education_level": getattr(profile, 'education_level', 'Not specified') if profile else 'Not specified',
        "stream": getattr(profile, 'stream', 'Not specified') if profile else 'Not specified',
        "interests": getattr(profile, 'interests', 'Not specified') if profile else 'Not specified',
        "location": getattr(profile, 'location', 'Not specified') if profile else 'Not specified'
    }

    performance_score = _compute_performance_score(aptitude_scores, logical_scores, riasec_scores)

    # ✅ Prepare AI summary input (omitted for brevity)
    summary_lines = [
        f"Performance Score: {performance_score}",
        f"Aptitude: {json.dumps(aptitude_scores)}",
        f"Logical: {json.dumps(logical_scores)}",
        f"RIASEC: {json.dumps(riasec_scores)}"
    ]
    compact_summary = "\n".join(summary_lines)

    # ✅ Get AI-generated Markdown report
    ai_markdown = get_career_advice(profile_data, compact_summary)

    # =========================================================
    # 🧩 SECTION EXTRACTION (ULTIMATE ROBUST FIX)
    # =========================================================
    section_titles = [
        "Interests & Skill Set",
        "Recommended Courses / Degrees",
        "Job & Career Opportunities",
        "Personalized Guidance"
    ]

    # NOTE: Uncomment the line below temporarily to see the RAW AI output if extraction fails again.
    # print("\n--- RAW AI MARKDOWN ---\n", ai_markdown, "\n--- END ---\n")

    ai_sections = {}
    for title in section_titles:
        # ULTIMATE FIX: Match '##' followed by the title anywhere on the line, ignoring all non-word characters (emojis, punctuation) around it.
        # This is the most lenient pattern possible.
        pattern = rf"(?:^|\n)##[^\n]*?{re.escape(title)}[^\n]*?\n(.*?)(?=\n##|\Z)"
        
        m = re.search(pattern, ai_markdown, re.S | re.I)
        if m:
            content_md = m.group(1).strip()
            ai_sections[title] = _markdown_to_html(content_md)
        else:
            # Custom error message for clear debugging
            ai_sections[title] = f"<p class='text-danger'>Extraction failed for <b>{title}</b>. RAW AI output did not match expected header format.</p>"

    # =========================================================
    # 🖼️ Render Final Report
    # =========================================================
    return render_template(
        'result.html',
        ai_sections=ai_sections,
        performance=performance_score,
        aptitude=aptitude_scores,
        logical=logical_scores,
        riasec=riasec_scores
    )

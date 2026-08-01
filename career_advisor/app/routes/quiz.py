from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from app.extensions import db
from app.models import User, QuizAnswer, Profile
import requests # Used for OpenRouter API call
import markdown # CRITICAL: Used to convert AI Markdown output to clean HTML
import json # Used for handling AI response body

quiz_bp = Blueprint('quiz', __name__, url_prefix='/quiz')

# OpenRouter Configuration (Should be accessed via app.config)
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# ----------------- START QUIZ -----------------
@quiz_bp.route('/start', methods=['GET', 'POST'])
def start_quiz():
    if 'user_id' not in session:
        flash("Please login to take the quiz.", "warning")
        return redirect(url_for('auth.login'))

    user = User.query.get(session['user_id'])
    if not user:
        flash("User session error. Please log in again.", "danger")
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        # --- 1. Clean previous answers ---
        QuizAnswer.query.filter_by(user_id=user.id).delete()
        db.session.commit()

        # --- 2. Process submission (from question.html) ---
        # NOTE: This loop must match the field names in question.html
        questions = ['question_1', 'question_2', 'question_3'] 
        for i, q_name in enumerate(questions, start=1):
            answer = request.form.get(q_name)
            if answer:
                qa = QuizAnswer(user_id=user.id, question_id=i, answer=answer.strip())
                db.session.add(qa)

        db.session.commit()
        return redirect(url_for('quiz.result'))

    # GET request: Render the quiz form
    return render_template('question.html')


# ----------------- QUIZ RESULT -----------------
@quiz_bp.route('/result')
def result():
    if 'user_id' not in session:
        flash("Please login to view results.", "warning")
        return redirect(url_for('auth.login'))

    user = User.query.get(session['user_id'])
    
    # --- 1. Gather User Data (Profile & Quiz) ---
    profile = user.profile
    
    profile_data = {
        "education": getattr(profile, 'education_level', 'Not specified'),
        "stream": getattr(profile, 'stream', 'Not specified'),
        "interests": getattr(profile, 'interests', 'Not specified'),
        "location": getattr(profile, 'location', 'Not specified')
    }
    profile_text = ", ".join([f"{k}: {v}" for k, v in profile_data.items()])

    answers = QuizAnswer.query.filter_by(user_id=user.id).all()
    answers_text = "; ".join([f"Question {a.question_id}: {a.answer}" for a in answers]) or "No answers provided."
    
    # --- 2. Construct Enhanced AI Prompt ---
    api_key = current_app.config.get("OPENROUTER_API_KEY")
    if not api_key:
        ai_suggestion = "Error: AI Service configuration missing (API Key)."
        return render_template('result.html', ai_suggestion=ai_suggestion)

    system_message = (
        "You are an expert, personalized career and education advisor. "
        "Provide actionable advice structured using Markdown with headings (###), bold text (**), "
        "and numbered lists for clear alignment. Suggest exactly three items for each category: "
        "'Career Paths', 'Suitable Courses/Majors', and 'Skill Development'."
    )
    user_prompt = (
        f"Analyze the following data and provide advice structured as requested.\n\n"
        f"User Profile Details: {profile_text}\n"
        f"Quiz Answers (Interests/Aptitude): {answers_text}"
    )

    # --- 3. Call AI ---
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "tngtech/deepseek-r1t2-chimera:free",
        "messages": [
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7 
    }

    ai_suggestion = "Error: AI call failed."
    try:
        response = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=45)
        response.raise_for_status() 
        result_json = response.json()
        ai_suggestion = result_json['choices'][0]['message']['content']
        
    except requests.exceptions.RequestException as e:
        current_app.logger.error(f"OpenRouter API call failed: {e}")
        ai_suggestion = f"Sorry, the AI advisor is currently unavailable due to a service error: {e}"
    except (KeyError, IndexError):
        ai_suggestion = "Error processing AI response format."

    # --- 4. FINAL PROCESSING STEP: Convert Markdown to HTML ---
    # This ensures the browser displays headings, lists, and bold text correctly.
    ai_suggestion_html = markdown.markdown(ai_suggestion)

    # --- 5. Render Result ---
    # Pass the HTML version (ai_suggestion_html) to the template
    return render_template('result.html', ai_suggestion=ai_suggestion_html)
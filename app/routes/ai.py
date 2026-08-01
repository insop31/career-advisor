from flask import Blueprint, jsonify, current_app, request
import requests, time

ai_bp = Blueprint('ai', __name__, url_prefix='/ai')

# =========================================================
# 🎯 FUNCTION 1: Generate AI-Based Career Report
# =========================================================
def get_career_advice(user_data: dict, quiz_summary_with_scores: str) -> str:
    api_key = current_app.config.get("OPENROUTER_API_KEY")
    if not api_key:
        return "⚠️ OpenRouter API key not configured."

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    # --- Extract user info ---
    education = user_data.get("education_level", "Not specified")
    stream = user_data.get("stream", "Not specified")
    interest = (user_data.get("interests", "General") or "General").lower()
    location = user_data.get("location", "India")

    # --- Extract performance score safely ---
    perf_score = 70.0 # fallback
    try:
        perf_line = next((line for line in quiz_summary_with_scores.split("\n") if "Performance Score" in line), "")
        if perf_line:
            score_str = perf_line.split(":")[-1].strip()
            if score_str:
                perf_score = float(score_str)
    except Exception as e:
        print(f"[WARN] Failed to parse performance score: {e}. Using fallback 70.0")

    # --- Determine difficulty band ---
    if perf_score >= 85:
        level = "high"
        difficulty_text = "You have scored exceptionally well, which means you’re ready for top-tier, competitive and high-paying career paths within your interest."
    elif 70 <= perf_score < 85:
        level = "medium"
        difficulty_text = "Your performance shows solid potential — you can handle moderately challenging and stable careers within your interest area."
    else:
        level = "beginner"
        difficulty_text = "Your score indicates developing skills — you should start with easier, skill-building programs and gradually move to advanced roles."

    # =========================================================
    # 🧠 System Prompt (Stricter and Score-Integrated)
    # =========================================================
    system_message = (
        f"You are an Indian career counselor AI. Your report must read as if you are only focused on the user’s single interest.\n"
        f"The user's single and most important interest is **{interest.upper()}**.\n"
        f"DO NOT include any unrelated field or mix other domains.\n"
        f"The user’s performance score is {perf_score}, which means their difficulty level is {level}.\n\n"
        f"Your task: Generate a realistic, structured career report **strictly focused** on {interest}.\n\n"
        f"Follow this structure strictly, using Markdown Level 2 Headers (##) with emojis as specified:\n"
        "## 💡 Interests & Skill Set:\n"
        "- Describe how their interest ({{interest}}) connects to their abilities.\n"
        "- Mention 2–3 core strengths and 2 improvement points within {{interest}}.\n\n"
        "## 🎓 Recommended Courses / Degrees:\n"
        "- Suggest 4–6 courses ONLY related to {{interest}}, adjusted to their performance level.\n"
        "- If score is high, suggest elite programs (IIT, NIT, AIIMS, IIM level).\n"
        "- If medium, suggest solid mainstream degrees.\n"
        "- If low, suggest diplomas or practical courses — still within {{interest}}.\n\n"
        "## 🧑‍💼 Job & Career Opportunities:\n"
        "- Recommend 4–6 jobs *within {{interest}}* that match their performance level.\n"
        "- If high score, show competitive & high-paying jobs.\n"
        "- If low score, show entry-level or simpler jobs — all still inside {{interest}}.\n"
        "- Ensure the rationale for each job specifically links back to their Aptitude, Logical, or RIASEC strengths.\n\n"
        "## ✨ Personalized Guidance:\n"
        "- Give motivating and realistic advice to help the user grow in {interest}.\n"
        f"{difficulty_text}\n\n"
        "Be direct, avoid fluff, and NEVER mix other fields or domains. Use clean markdown lists and formatting."
    )

    # =========================================================
    # 🧾 User Prompt
    # =========================================================
    user_prompt = (
        f"User Profile:\n"
        f"Education: {education}\n"
        f"Stream: {stream}\n"
        f"Interest: {interest}\n"
        f"Location: {location}\n\n"
        f"Performance Score: {perf_score}\n"
        f"Summary of Quiz Results (Aptitude, Logical, RIASEC): {quiz_summary_with_scores}\n\n"
        f"Now write the complete structured report as described above, strictly using the requested Markdown headers."
    )

    payload = {
        # FIX: Switched to a highly stable model to avoid internal 500 errors
        "model": "openai/gpt-3.5-turbo",
        "messages": [
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.6,
        "max_tokens": 1600
    }

    # =========================================================
    # 🔁 API Call (with retry)
    # =========================================================
    for attempt in range(2):
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=45
            )
            response.raise_for_status() 
            data = response.json()
            text = (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )
            if text:
                print(f"\n✅ AI Response received for interest: {interest.upper()}\n")
                return text
            else:
                # ADDED DEBUGGING: Print full response on empty text
                print(f"⚠️ Empty AI response on attempt {attempt+1}. Full Data received: {data}. Retrying...") 
                time.sleep(2)
        except requests.exceptions.HTTPError as e:
            # Catch API key, rate limit, or server errors
            status_code = e.response.status_code
            print(f"DEBUG: ❌ HTTP ERROR on attempt {attempt+1}: {status_code}. Response: {e.response.text[:100]}...")
            time.sleep(2)
        except Exception as e:
            print(f"⚠️ Attempt {attempt+1} failed due to connection/internal error: {e}")
            time.sleep(2)

    return "⚠️ Failed to generate AI career report after 2 attempts. Please retry later or check API key."


# =========================================================
# 🎯 FUNCTION 2: Quick Career Info API
# =========================================================
@ai_bp.route("/api/career_info", methods=["GET"])
def get_career_info():
    career = request.args.get("career")
    if not career:
        return jsonify({"error": "Career not specified"}), 400

    api_key = current_app.config.get("OPENROUTER_API_KEY")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    prompt = (
        f"Provide a short 150-word overview of the career '{career}' in India.\n"
        "- Include: overview, qualifications, key skills, average salary, and scope.\n"
        "Keep it simple and easy to understand."
    )

    payload = {
        # FIX: Changed to a more reliable model on OpenRouter
        "model": "openai/gpt-3.5-turbo",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.6,
        "max_tokens": 400
    }

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=25
        )
        response.raise_for_status() 
        data = response.json()
        text = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        return jsonify({"career": career, "description": text})
    except requests.exceptions.HTTPError as e:
        status_code = e.response.status_code
        print(f"⚠️ Career info fetch failed - HTTP Error: {status_code}")
        return jsonify({"error": f"API Error: {status_code}"}), status_code
    except Exception as e:
        print("⚠️ Career info fetch failed:", e)
        return jsonify({"error": "Internal server or API connection error."}), 500


# =========================================================
# 🎯 TEST ROUTE
# =========================================================
@ai_bp.route("/test", methods=["GET"])
def test_ai():
    return jsonify({"status": "AI blueprint working ✅"})

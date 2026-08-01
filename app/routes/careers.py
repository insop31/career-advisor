# app/routes/careers.py
from flask import Blueprint, render_template, request, jsonify, current_app
import requests

careers_bp = Blueprint('careers', __name__)

# ---------------------------------
# 1️⃣ Show Career Tree
# ---------------------------------
@careers_bp.route('/')
def show_career_paths():
    # Example tree structure for career guidance after 10th
    career_tree = {
        "Science": {
            "Medical": ["Doctor", "Pharmacist", "Biotechnologist", "Dentist"],
            "Engineering": ["Software Engineer", "Mechanical Engineer", "Civil Engineer", "Data Scientist"],
            "Pure Science": ["Physicist", "Chemist", "Mathematician"]
        },
        "Commerce": {
            "Finance & Accounts": ["CA (Chartered Accountant)", "Banker", "Financial Analyst"],
            "Business": ["Entrepreneur", "Business Manager", "Economist"],
            "IT & Commerce": ["E-commerce Analyst", "Digital Marketer"]
        },
        "Arts": {
            "Humanities": ["Psychologist", "Sociologist", "Historian"],
            "Creative Fields": ["Designer", "Journalist", "Actor", "Photographer"],
            "Law & Civil": ["Lawyer", "Civil Services", "Political Analyst"]
        }
    }
    return render_template('career_paths.html', career_tree=career_tree)


# ---------------------------------
# 2️⃣ Career Detail Page (New)
# ---------------------------------
@careers_bp.route('/detail/<career_name>')
def career_detail(career_name):
    """Fetch and display AI-based career details"""

    api_key = current_app.config.get("OPENROUTER_API_KEY")
    if not api_key:
        return render_template("career_detail.html", name=career_name, error="API key missing")

    prompt = (
        f"Provide a short, structured overview of the career '{career_name}'. "
        f"Include these points:\n"
        f"- Overview\n"
        f"- Required qualifications\n"
        f"- Key skills\n"
        f"- Average salary in India\n"
        f"- Future scope\n"
        f"Keep the response student-friendly and under 200 words."
    )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    data = {
        "model": "gpt-3.5-turbo",
        "messages": [{"role": "user", "content": prompt}],
    }

    try:
        response = requests.post("https://openrouter.ai/api/v1/chat/completions",
                                 headers=headers, json=data, timeout=30)
        response.raise_for_status()
        result = response.json()
        text = result["choices"][0]["message"]["content"].strip()
        return render_template("career_detail.html", name=career_name, details={"description": text})

    except Exception as e:
        return render_template("career_detail.html", name=career_name, error=str(e))

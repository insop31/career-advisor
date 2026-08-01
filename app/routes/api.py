from flask import Blueprint, jsonify

api_bp = Blueprint('api', __name__)

career_data = {
    "doctor": {
        "qualification": "MBBS followed by MD/MS specialization",
        "average_salary": "₹8–15 LPA",
        "description": "Doctors diagnose and treat patients in hospitals or clinics."
    },
    "software engineer": {
        "qualification": "B.Tech / B.E. in Computer Science or IT",
        "average_salary": "₹6–20 LPA",
        "description": "Software Engineers design, develop, and maintain software applications."
    },
    "lawyer": {
        "qualification": "LLB followed by practice under a senior advocate",
        "average_salary": "₹5–12 LPA",
        "description": "Lawyers represent clients in legal matters in courts and tribunals."
    }
}

@api_bp.route('/api/career/<career_name>')
def get_career_info(career_name):
    data = career_data.get(career_name.lower())
    if not data:
        return jsonify({"error": "Career not found"}), 404
    return jsonify(data)

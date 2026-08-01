# app/routes/ai.py (Assuming you rename it to ai.py for simplicity)
from flask import Blueprint, jsonify, current_app
import requests
import os

ai_bp = Blueprint('ai', __name__, url_prefix='/ai')

# -------------------------------------------------------------
# Placeholder for the core AI logic to be used by other blueprints
# -------------------------------------------------------------
def get_career_advice(user_data: dict, quiz_data: dict) -> str:
    """
    Constructs a prompt and calls the OpenRouter API for career advice.
    """
    
    # 1. Get API Key and Construct Headers
    # Assuming OPENROUTER_API_KEY is loaded via .env and available in app config
    api_key = current_app.config.get('OPENROUTER_API_KEY')
    if not api_key:
        return "Error: AI API Key not configured."
        
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    # 2. Construct the Comprehensive Prompt
    # This prompt tells the AI its role and feeds it all the user's data.
    profile_summary = (
        f"Education: {user_data.get('education_level', 'N/A')}. "
        f"Stream: {user_data.get('stream', 'N/A')}. "
        f"Interests: {user_data.get('interests', 'N/A')}."
    )
    quiz_summary = ", ".join([f"Q{a['question_id']}:{a['answer']}" for a in quiz_data])
    
    system_message = (
        "You are an expert, personalized career and education advisor. "
        "Analyze the user's profile and quiz answers. Provide advice structured "
        "under three headings: CAREER PATHS (3 options), SUITABLE COURSES/MAJORS (3 options), "
        "and SKILLS TO DEVELOP (3 items). Use clear Markdown formatting."
    )
    
    user_prompt = (
        f"Here is the user's profile: {profile_summary}. "
        f"Here are their quiz results: {quiz_summary}."
    )

    # 3. Prepare the Request Body
    data = {
        "model": "google/gemma-2-27b-it", # Replace with your preferred DeepSeek model if needed
        "messages": [
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_prompt}
        ],
    }

    # 4. Make the API Call
    try:
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=30 # Set a timeout for the API call
        )
        response.raise_for_status() # Raise HTTPError for bad responses (4xx or 5xx)
        
        # Extract the AI's response text
        advice = response.json()['choices'][0]['message']['content']
        return advice

    except requests.exceptions.RequestException as e:
        current_app.logger.error(f"AI API call failed: {e}")
        return "Sorry, the AI advisor is currently unavailable. Please try again later."
    except KeyError:
        return "Error: Invalid response format from AI service."


# -------------------------------------------------------------
# Test Route (Kept for verification)
# -------------------------------------------------------------
@ai_bp.route('/test', methods=['GET'])
def test_ai():
    # You can test the API call here with mock data if needed
    # mock_data = {"education_level": "High School", ...}
    # advice = get_career_advice(mock_data, [])
    
    return jsonify({"status": "AI blueprint works!", "details": "Logic ready for integration."})
# career_advisor/app/ai_helper.py

import os
import json
from openai import OpenAI
from flask import current_app # <-- Import to access app context configuration

# NOTE: The client MUST be initialized inside the function or route 
# if the API key is loaded via the Flask config.

def get_ai_career_suggestion(user_profile: str, quiz_answers: str) -> dict:
    """
    Sends user profile and quiz answers to AI and returns structured career/course guidance 
    as a Python dictionary (parsed from AI-generated JSON).
    """
    
    # CRITICAL FIX: Get the API key from Flask's centralized configuration
    api_key = current_app.config.get("OPENROUTER_API_KEY")

    if not api_key:
        return {
             "careers": ["Error: API Key Missing"],
             "recommended_courses": ["Please configure OPENROUTER_API_KEY in .env"],
             "scholarships": ["N/A"]
        }

    # Initialize client inside the function, using the retrieved API key
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key
    )

    prompt = f"""
You are a highly analytical career advisor AI. Your recommendations must be based exclusively on the provided profile and quiz data.
Provide a structured recommendation in valid JSON format ONLY. Do not include any text, greetings, or explanations outside the JSON block.

User Profile Summary: {user_profile}

User Quiz Answers: {quiz_answers}

Based on this data, provide three recommendations for each category in the following JSON format:
{{
    "careers": ["Career 1", "Career 2", "Career 3"],
    "recommended_courses": ["Course 1", "Course 2", "Course 3"],
    "scholarships": ["Scholarship 1 (Merit, Location-based, etc.)", "Scholarship 2", "Scholarship 3"]
}}
"""

    try:
        response = client.chat.completions.create(
            model="tngtech/deepseek-r1t2-chimera:free", # Using your preferred model
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.7 # Add temperature for better results
        )

        ai_content = response.choices[0].message.content
        
        # Strip potential leading/trailing non-JSON text and parse
        # This is robust because some AIs wrap JSON in code fences (```json...```)
        if ai_content.strip().startswith('```'):
            ai_content = ai_content.split('```json', 1)[-1].split('```', 1)[0].strip()
            
        suggestion = json.loads(ai_content)
        
    except Exception as e:
        # Log the error for debugging
        current_app.logger.error(f"AI call or JSON parsing failed: {e}")
        
        # Fallback dictionary
        suggestion = {
            "careers": ["Recommendation Unavailable (Error)", "Check log for details"],
            "recommended_courses": ["Ensure the AI returned valid JSON."],
            "scholarships": ["N/A"]
        }

    return suggestion
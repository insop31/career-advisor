# app/__init__.py
from flask import Flask, render_template, redirect, url_for, session
from .extensions import db, migrate, sess
import os
from dotenv import load_dotenv

# -----------------------
# Load environment variables
# -----------------------
load_dotenv()

def create_app():
    app = Flask(__name__)
    
    # -----------------------
    # Configuration
    # -----------------------
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'mysecretkey')
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///career_advisor.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SESSION_TYPE'] = 'filesystem'

    # ✅ Load OpenRouter API Key (for AI)
    app.config['OPENROUTER_API_KEY'] = os.getenv('OPENROUTER_API_KEY')

    # -----------------------
    # Initialize extensions
    # -----------------------
    db.init_app(app)
    migrate.init_app(app, db)
    sess.init_app(app)

    # -----------------------
    # Import models
    # -----------------------
    from . import models

    # -----------------------
    # Import & Register Blueprints
    # -----------------------
    from .routes.auth import auth_bp
    from .routes.quiz import quiz_bp
    from .routes.ai import ai_bp
    from .routes.careers import careers_bp
    from .routes.college import college_bp
    from .routes.api import api_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(quiz_bp, url_prefix='/quiz')
    app.register_blueprint(ai_bp, url_prefix='/ai')
    app.register_blueprint(careers_bp, url_prefix='/career')   # ✅ Use “/career” (singular) for clarity
    app.register_blueprint(college_bp, url_prefix='/college')
    app.register_blueprint(api_bp)

    # -----------------------
    # Main Routes
    # -----------------------
    @app.route('/')
    def home_page():
        return render_template('home.html')

    @app.route('/dashboard')
    def dashboard_page():
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return render_template('dashboard.html', user_name=session.get('user_name'))

    return app

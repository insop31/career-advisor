from flask import Flask, render_template, redirect, url_for, session
from .extensions import db, migrate, sess
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def create_app():
    app = Flask(__name__)
    
    # -----------------------
    # Config
    # -----------------------
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'mysecretkey')
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///career_advisor.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SESSION_TYPE'] = 'filesystem'
    # Configuration for OpenRouter API Key
    app.config['OPENROUTER_API_KEY'] = os.getenv('OPENROUTER_API_KEY')

    # -----------------------
    # Initialize extensions (Links the centralized objects to the app)
    # -----------------------
    db.init_app(app)
    migrate.init_app(app, db)
    sess.init_app(app)

    # -----------------------
    # Import Models (Must be done after db is initialized for migrations)
    # -----------------------
    from . import models

    # -----------------------
    # Blueprints
    # -----------------------
    from .routes.auth import auth_bp
    from .routes.quiz import quiz_bp
    from .routes.ai import ai_bp # Assuming you renamed ai_routes.py to ai.py
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(quiz_bp, url_prefix='/quiz')
    app.register_blueprint(ai_bp, url_prefix='/ai')

    # -----------------------
    # Home / Dashboard Routes (Defined here since they don't belong to a blueprint)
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
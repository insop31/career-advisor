# app/models.py (CORRECTED)

# 1. REMOVE the import for SQLAlchemy and the global definition of db here.
# from flask_sqlalchemy import SQLAlchemy  <-- REMOVE THIS
# db = SQLAlchemy()                        <-- REMOVE THIS ENTIRE LINE

# 2. IMPORT the single, central db object from your new extensions file.
from .extensions import db 
from werkzeug.security import generate_password_hash, check_password_hash


# ----------------- USER MODEL -----------------
class User(db.Model):
    __tablename__ = 'user' # Added for clarity, though optional
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), nullable=False, unique=True)
    email = db.Column(db.String(150), nullable=False, unique=True)
    password_hash = db.Column(db.String(200), nullable=False)

    # One-to-one relationship with Profile
    profile = db.relationship('Profile', backref='user', uselist=False)
    quiz_answers = db.relationship('QuizAnswer', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# ----------------- PROFILE MODEL -----------------
class Profile(db.Model):
    __tablename__ = 'profile'
    id = db.Column(db.Integer, primary_key=True)
    # Ensure the ForeignKey references the correct table name
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False) 
    education_level = db.Column(db.String(100), nullable=True)
    stream = db.Column(db.String(100), nullable=True)
    interests = db.Column(db.String(300), nullable=True)
    location = db.Column(db.String(100), nullable=True)


# ----------------- QUIZ ANSWER MODEL -----------------
class QuizAnswer(db.Model):
    __tablename__ = 'quiz_answer'
    id = db.Column(db.Integer, primary_key=True)
    # Ensure the ForeignKey references the correct table name
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    question_id = db.Column(db.Integer, nullable=False)
    answer = db.Column(db.String(50), nullable=False)
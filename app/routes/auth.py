from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash

# Importing the correct db and models from the centralized locations
from app.extensions import db
from app.models import User, Profile

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

# ----------------- REGISTER -----------------
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')

        # Check if user already exists
        existing_user = User.query.filter((User.username==username)|(User.email==email)).first()
        if existing_user:
            flash("Username or email already exists!", "danger")
            return redirect(url_for('auth.register'))

        # Create new user
        new_user = User(username=username, email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        # CRITICAL: Automatically create empty profile linked to the new user
        profile = Profile(user_id=new_user.id)
        db.session.add(profile)
        db.session.commit()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for('auth.login'))

    return render_template('register.html')


# ----------------- LOGIN -----------------
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # NOTE: Using 'username' as expected by the corrected login.html
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()
        if not user or not user.check_password(password):
            flash("Invalid username or password", "danger")
            return redirect(url_for('auth.login'))

        # Store user info in session
        session['user_id'] = user.id
        session['user_name'] = user.username
        flash("Login successful!", "success")
        return redirect(url_for('dashboard_page'))

    return render_template('login.html')


# ----------------- PROFILE EDIT -----------------
@auth_bp.route('/profile', methods=['GET', 'POST'])
def profile_edit():
    if 'user_id' not in session:
        flash("You must be logged in to edit your profile.", "warning")
        return redirect(url_for('auth.login'))

    user = User.query.get(session['user_id'])
    
    # Profile is guaranteed to exist because it's created during registration
    profile = user.profile

    if request.method == 'POST':
        # Get data from the profile.html form
        profile.education_level = request.form.get('education_level')
        profile.stream = request.form.get('stream')
        profile.interests = request.form.get('interests')
        profile.location = request.form.get('location')
        
        # Save changes to the database
        db.session.commit()
        
        flash("Your profile has been successfully updated!", "success")
        return redirect(url_for('dashboard_page'))

    # GET request: Render the profile editing form
    # The profile object is passed to the template for pre-filling the fields
    return render_template('profile.html', profile=profile)


# ----------------- LOGOUT -----------------
@auth_bp.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('auth.login'))
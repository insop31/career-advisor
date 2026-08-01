from app import create_app
from flask import session, redirect, url_for, render_template

app = create_app()

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    return render_template('dashboard.html', user_name=session['user_name'])

if __name__ == "__main__":
    app.run(debug=True)

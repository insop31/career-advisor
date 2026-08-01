from flask import Blueprint, render_template

college_bp = Blueprint('college', __name__, url_prefix='/college')

@college_bp.route('/find_colleges')
def find_colleges():
    # Later you can add logic here using Geocoding API
    return render_template('find_colleges.html')

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_session import Session

# Create the objects WITHOUT linking them to the app yet.
db = SQLAlchemy()
migrate = Migrate()
sess = Session()
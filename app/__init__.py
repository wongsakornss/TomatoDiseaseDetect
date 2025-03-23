from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer
from flask_migrate import Migrate

mail = Mail()

app = Flask(__name__, template_folder='templates')
app.secret_key = 'secret_key' 

app.config['STATIC_FOLDER'] = 'static'
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Database connection
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/detectingapp'
# app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://detectingapp_user:bkAJXX3WY5SrslyveVYZFK1YGDKPR4Ee@dpg-cv66042n91rc73bc183g-a.singapore-postgres.render.com/detectingapp'
db = SQLAlchemy(app)

# CORS
CORS(app)

# Import routes และ models หลังจากสร้างแอปแล้ว
from . import routes  # Import routes หลังจากสร้าง app เสร็จ
from .models import *     # Import models หลังจากสร้าง app เสร็จ


mail = Mail(app)


# Initialize Flask-Migrate
# migrate = Migrate(app, db)
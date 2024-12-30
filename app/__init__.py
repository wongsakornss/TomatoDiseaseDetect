from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS

from flask import Flask

app = Flask(__name__, template_folder='C:\\Users\\Admin\\Documents\\GitHub\\TomatoLeafDiseaseDetect\\app\\templates')
app.secret_key = 'secret_key' 

app.config['STATIC_FOLDER'] = 'C:\\Users\\Admin\\Documents\\GitHub\\TomatoLeafDiseaseDetect\\app\\static'

# Database connection
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/detectingapp'
db = SQLAlchemy(app)

# CORS
CORS(app)

# Import routes และ models หลังจากสร้างแอปแล้ว
from . import routes  # Import routes หลังจากสร้าง app เสร็จ
from .models import *     # Import models หลังจากสร้าง app เสร็จ

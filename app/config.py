import os

class Config:
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:@localhost/detectingapp'
    SECRET_KEY = 'secret_key'
    UPLOAD_FOLDER = './static/uploads'
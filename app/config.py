import os

class Config:
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:@localhost/detectingapp'
    SECRET_KEY = 'secret_key'
    UPLOAD_FOLDER = './static/uploads'

    # ตั้งค่า Flask-Mail
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 465
    MAIL_USE_SSL = True
    MAIL_USERNAME = "pratya.po@kkumail.com"
    MAIL_PASSWORD = "o899495766"
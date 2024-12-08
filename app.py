import os
import numpy as np
import tensorflow as tf
from PIL import Image
from flask import Flask, render_template, request, url_for, redirect,session, jsonify
from flask_sqlalchemy import SQLAlchemy
import bcrypt
from tensorflow.keras.preprocessing.image import load_img, img_to_array
import folium
from werkzeug.utils import secure_filename

app = Flask(__name__)
# Database Connection
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/detectingapp'
db = SQLAlchemy(app)
app.secret_key = 'secret_key'

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))

    def __init__(self,email,password,name):
        self.name = name
        self.email = email
        self.password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def check_password(self,password):
        return bcrypt.checkpw(password.encode('utf-8'),self.password.encode('utf-8'))

class Province(db.Model):
    __tablename__ = 'provinces'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.Integer, unique=True, nullable=False)
    name_in_thai = db.Column(db.String(150), nullable=False)
    name_in_english = db.Column(db.String(150), nullable=False)

class District(db.Model):
    __tablename__ = 'districts'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.Integer, unique=True, nullable=False)
    name_in_thai = db.Column(db.String(150), nullable=False)
    name_in_english = db.Column(db.String(150), nullable=False)
    province_id = db.Column(db.Integer, db.ForeignKey('provinces.id'), nullable=False)

class Subdistrict(db.Model):
    __tablename__ = 'subdistricts'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.Integer, unique=True, nullable=False)
    name_in_thai = db.Column(db.String(150), nullable=False)
    name_in_english = db.Column(db.String(150))
    latitude = db.Column(db.Numeric(6, 3), nullable=False)
    longitude = db.Column(db.Numeric(6, 3), nullable=False)
    district_id = db.Column(db.Integer, db.ForeignKey('districts.id'), nullable=False)


############### APP ROUTES #########################


BASE_PATH = os.getcwd()

# Directory to save uploaded images
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Load model
model = tf.keras.models.load_model('./static/models/mobilenetv2_model.h5')

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/result', methods=['POST'])
def result():
    # Get uploaded file
    upload_file = request.files['image_name']
    filename = secure_filename(upload_file.filename)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    # Save file to upload folder
    upload_file.save(file_path)

    # Read image
    image = Image.open(upload_file.stream)
    image = image.resize((224, 224))  # Resize Image
    image_arr = img_to_array(image) / 255.0  # Normalize
    image_arr = image_arr.reshape(1, 224, 224, 3)  # Reshape model input

    # Make predictions
    predictions = model.predict(image_arr)
    predicted_class = np.argmax(predictions, axis=1)  # Get Highest accuracy index
    confidence = np.max(predictions) * 100  # Calculate confidence percentage

    # Class labels
    class_labels = [
                        'โรคแผลจุดแบคทีเรีย (Bacterial Spot)',
                        'โรคใบจุดแห้ง (Early Blight)',
                        'โรคใบไหม้ (Late Blight)',
                        'โรคใบรา (Leaf Mold)',
                        'โรคใบจุด (Septoria Leaf Spot)',
                        'ไรแดง (Spider Mites)',
                        'โรคใบจุดวงแหวน (Target Spot)',
                        'ไวรัสใบม้วนเหลือง (Tomato Yellow Leaf Curl Virus)',
                        'ไวรัสโมเสค (Tomato Mosaic Virus)',
                        'ใบมะเขือเทศของคุณไม่มีโรค (Healthy)',
                        'โรคราแป้ง (Powdery Mildew)'
                    ]
    predicted_label = class_labels[predicted_class[0]]

    print("Class index ", predicted_class)
    print(predicted_label)

    return render_template('result.html', prediction=predicted_label,confidence=f"{confidence:.2f}%", image_url=url_for('static', filename=f'uploads/{filename}'))

@app.route('/predict', methods=['GET'])
def application():
    return render_template('predict.html')

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register',methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        new_user = User(name=name,email=email,password=password)
        db.session.add(new_user)
        db.session.commit()
        return redirect('/login')

@app.route('/login',methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            session['email'] = user.email
            return redirect('/dashboard')
        else:
            return render_template('login.html',error='Invalid user')

    return render_template('login.html')

# ข้อมูลจังหวัด อำเภอ ตำบล
@app.route('/get_provinces', methods=['GET'])
def get_provinces():
    provinces = Province.query.all()
    return jsonify({'provinces': [{'id': province.id, 'name': province.name_in_thai} for province in provinces]})

@app.route('/get_districts', methods=['POST'])
def get_districts():
    province_id = request.json['province_id']
    districts = District.query.filter_by(province_id=province_id).all()
    return jsonify({'districts': [{'id': district.id, 'name': district.name_in_thai} for district in districts]})

@app.route('/get_subdistricts', methods=['POST'])
def get_subdistricts():
    district_id = request.json['district_id']
    subdistricts = Subdistrict.query.filter_by(district_id=district_id).all()
    return jsonify({'subdistricts': [{'id': subdistrict.id, 'name': subdistrict.name_in_thai, 'latitude': str(subdistrict.latitude), 'longitude': str(subdistrict.longitude)} for subdistrict in subdistricts]})

# แสดงหน้าแผนที่
@app.route('/map',methods=['GET','POST'])
def map():
    return render_template('map.html')

if __name__ == "__main__":
    app.run()
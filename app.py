import datetime
import os
import numpy as np
import tensorflow as tf
from PIL import Image
from flask import Flask, render_template, request, url_for, redirect,session, jsonify, flash
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
import bcrypt
import requests
from tensorflow.keras.preprocessing.image import load_img, img_to_array
import folium
from werkzeug.utils import secure_filename
from datetime import datetime
from . import routes

app = Flask(__name__)
# Database Connection
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/detectingapp'
#app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://detectingapp_user:bkAJXX3WY5SrslyveVYZFK1YGDKPR4Ee@dpg-cv66042n91rc73bc183g-a.singapore-postgres.render.com/detectingapp'
db = SQLAlchemy(app)
app.secret_key = 'secret_key'

# บัญชีผู้ใช้
class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    fname = db.Column(db.String(100), nullable=False)
    lname = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(10), nullable=False) 

    def __init__(self,fname,lname,email,password,phone):
        self.fname = fname
        self.lname = lname
        self.email = email
        self.password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        self.phone = phone
    
    def check_password(self,password):
        return bcrypt.checkpw(password.encode('utf-8'),self.password.encode('utf-8'))
    
# บัญชี Admin
class Admin(db.Model):
    __tablename__ = 'admin'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String, unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)

    def __init__(self, username, password):
        self.username = username
        self.password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self,password):
        return bcrypt.checkpw(password.encode('utf-8'),self.password.encode('utf-8'))

# จังหวัด อำเภอ ตำบล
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

# ที่ตั้งสวน
class Farms(db.Model):
    __tablename__ = 'farms'
    FarmID = db.Column(db.Integer, primary_key=True)
    FarmName = db.Column(db.String(255), nullable=False)  # ชื่อฟาร์ม
    village = db.Column(db.String(255), nullable=False)
    home_no = db.Column(db.String(8), nullable=False)
    moo = db.Column(db.String(4), nullable=False)
    street = db.Column(db.String(255), nullable=True)
    soi = db.Column(db.String(255), nullable=True)
    Location = db.Column(db.String(255), nullable=False)  # ที่ตั้ง
    Lat = db.Column(db.Numeric(10, 8), nullable=False)  # ละติจูด
    Lng = db.Column(db.Numeric(11, 8), nullable=False)  # ลองจิจูด
    OwnerID = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # เจ้าของฟาร์ม
    province_id = db.Column(db.Integer, db.ForeignKey('provinces.id'), nullable=False) #จังหวัด อำเภอ ตำบล
    district_id = db.Column(db.Integer, db.ForeignKey('districts.id'), nullable=False)
    subdistrict_id = db.Column(db.Integer, db.ForeignKey('subdistricts.id'), nullable=False)
    
class DiseaseInfo(db.Model):
    __tablename__ = 'diseaseinfo'
    diseaseID = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    symptoms = db.Column(db.Text, nullable=False)
    prevention = db.Column(db.Text, nullable=False)
    treatment = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(255), nullable=False)

# Notification
class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)  # Primary Key
    farm_id = db.Column(db.Integer, db.ForeignKey('farms.FarmID'), nullable=False)  # ฟาร์มที่จะตรวจสอบ
    admin_id = db.Column(db.Integer, db.ForeignKey('admin.id'), nullable=False)  # Admin ที่รับผิดชอบ
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # User เจ้าของฟาร์ม
    inspection_date = db.Column(db.Date, nullable=False)  # วันที่ตรวจสอบ
    inspection_time = db.Column(db.Time, nullable=False)  # เวลาตรวจสอบ
    status = db.Column(db.String(50), default='รอการยืนยัน')  # สถานะการตรวจสอบ (รอการยืนยัน, ยินยอม, ไม่ยินยอม, กำลังตรวจสอบ, เสร็จสิ้น)
    subject = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=True)

    farm = db.relationship('Farms', backref=db.backref('inspection_notifications', lazy=True)) 
    admin = db.relationship('Admin', backref=db.backref('inspection_tasks', lazy=True)) 
    user = db.relationship('User', backref=db.backref('inspection_notifications', lazy=True)) 

    def __init__(self, farm_id, admin_id, user_id, inspection_date, inspection_time, status, subject, message=None):
        self.farm_id = farm_id
        self.admin_id = admin_id
        self.user_id = user_id
        self.inspection_date = inspection_date
        self.inspection_time = inspection_time
        self.status = status
        self.subject = subject
        self.message = message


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
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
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
                        'ไวรัสโมเสก (Tomato Mosaic Virus)',
                        'ใบมะเขือเทศของคุณไม่มีโรค (Healthy)',
                        'โรคราแป้ง (Powdery Mildew)'
                    ]
    predicted_label = class_labels[predicted_class[0]]

    print("Class index ", predicted_class)
    print(predicted_label)
    
    # Query disease information from the database
    disease_info = DiseaseInfo.query.filter_by(name=predicted_label).first()

    if disease_info:
        # Pass disease information to the result page
        return render_template(
            'result.html',
            prediction=predicted_label,
            confidence=f"{confidence:.2f}%",
            image_url=url_for('static', filename=f'uploads/{filename}'),
            disease_description=disease_info.description,
            disease_symptoms=disease_info.symptoms,
            disease_prevention=disease_info.prevention,
            disease_treatment=disease_info.treatment,
            disease_image_url=disease_info.image_url,
            logged_in=logged_in
        )
    else:
        # Handle the case where no disease information is found
        return render_template(
            'result.html',
            prediction=predicted_label,
            confidence=f"{confidence:.2f}%",
            image_url=url_for('static', filename=f'uploads/{filename}'),
            disease_description="ไม่พบข้อมูลในฐานข้อมูล",
            disease_symptoms="-",
            disease_prevention="-",
            disease_treatment="-",
            disease_image_url=None,
            logged_in=logged_in
        )

@app.route('/predict', methods=['GET'])
def application():
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
    return render_template('predict.html', logged_in=logged_in)

# Context processor ให้ fname และ lname สามารถเข้าถึงได้ในทุก template
@app.context_processor
def inject_user():
    return dict(user_id=session.get('user_id'), fname=session.get('user_fname'), lname=session.get('user_lname'))

@app.context_processor
def inject_admin():
    return dict(admin_id=session.get('admin_id'), username=session.get('admin_username'))

# หน้าหลัก
@app.route('/')
def home():
        logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
        return render_template("home.html", logged_in=logged_in)


# หน้าสมัครสมาชิก
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        fname = request.form['fname']
        lname = request.form['lname']
        email = request.form['email']
        password = request.form['password']
        phone = request.form['phone']
        
        # สร้างผู้ใช้งานใหม่
        new_user = User(fname=fname, lname=lname, email=email, password=password, phone=phone)
        
        # เพิ่มผู้ใช้งานลงในฐานข้อมูล
        db.session.add(new_user)
        db.session.commit()
        
        return redirect(url_for('login'))  # Redirect ไปยังหน้าเข้าสู่ระบบหลังจากลงทะเบียน

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_input = request.form['login_input']
        password = request.form['password']

       # ค้นหาผู้ใช้ตามอีเมลหรือหมายเลขโทรศัพท์
        user = User.query.filter((User .email == login_input) | (User .phone == login_input)).first()
        
        if user and bcrypt.checkpw(password.encode('utf-8'), user.password.encode('utf-8')):  # ตรวจสอบรหัสผ่าน
            session['user_id'] = user.id  # เก็บ ID ของผู้ใช้ใน session
            session['user_fname'] = user.fname  # เก็บชื่อของผู้ใช้ใน session
            session['user_lname'] = user.lname  # เก็บนามสกุลของผู้ใช้ใน session
            session["logged_in"] = True
            flash('Login successful!', 'success')  # แสดงข้อความ login สำเร็จ
            print('Session :', session)
            return redirect(url_for('home'))  # Redirect ไปยังหน้า Home
        else:
            flash('Invalid email or password')

    return render_template('login.html')

# AdminLogin
@app.route('/login_admin', methods=['GET', 'POST'])
def login_admin():
    if request.method == 'POST':
        login_admin = request.form['login_admin']
        password = request.form['password']

       # ค้นหา Admin username
        admin = Admin.query.filter((Admin .username == login_admin)).first()

        if admin and bcrypt.checkpw(password.encode('utf-8'), admin.password.encode('utf-8')):  # ตรวจสอบรหัสผ่าน
            session['admin_id'] = admin.id
            session['admin_username'] = admin.username
            flash('Login successful!', 'success')
            print('Session :', session)
            return redirect(url_for('soil_admin'))  # Redirect ไปยังหน้า Home
        else:
            flash('Invalid username or password')

    return render_template('login_admin.html')

@app.route('/logout')
def logout():
    session.clear()  # Clear the session
    session['user_id'] = None
    flash('You have been logged out successfully.', 'success') 
    return redirect(url_for('login'))

# API ดึงจังหวัด
@app.route('/api/provinces', methods=['GET'])
def get_provinces():
    provinces = Province.query.all()
    return jsonify([{'id': p.id, 'name': p.name_in_thai} for p in provinces])

# API ดึงอำเภอตามจังหวัด
@app.route('/api/districts/<int:province_id>', methods=['GET'])
def get_districts(province_id):
    districts = District.query.filter_by(province_id=province_id).all()
    return jsonify([{'id': d.id, 'name': d.name_in_thai} for d in districts])

# API ดึงตำบลตามอำเภอ
@app.route('/api/subdistricts/<int:district_id>', methods=['GET'])
def get_subdistricts(district_id):
    subdistricts = Subdistrict.query.filter_by(district_id=district_id).all()
    return jsonify([{'id': s.id, 'name': s.name_in_thai, 'latitude': float(s.latitude), 'longitude': float(s.longitude)} for s in subdistricts])

# API บันทึกตำแหน่งฟาร์ม
@app.route('/api/farms', methods=['POST'])
def save_farm():
    data = request.json
    OwnerID = data.get('OwnerID')
    print("Session Data:", session)
    print("OwnerID:", OwnerID)
    print("Received data:", data)  # แสดงข้อมูลที่ได้รับจากฟอร์ม
    print("Province ID:", data['province_id'])  # ID ของ province
    print("District ID:", data['district_id'])  # ID ของ district
    print("Subdistrict ID:", data['subdistrict_id'])  # ID ของ subdistrict

    # Retrieve the IDs from the database
    province = Province.query.get(data['province_id'])
    print("Province:", province)  # พิมพ์รายละเอียดของ province จากฐานข้อมูล
    district = District.query.filter_by(id=data['district_id'], province_id=data['province_id']).first()
    print("District:", district)  # พิมพ์รายละเอียดของ district จากฐานข้อมูล
    subdistrict = Subdistrict.query.filter_by(id=data['subdistrict_id'], district_id=data['district_id']).first()
    print("Subdistrict:", subdistrict)  # พิมพ์รายละเอียดของ subdistrict จากฐานข้อมูล

    if not province or not district or not subdistrict:
        return jsonify({'error': 'Invalid province, district, or subdistrict'}), 404

    new_farm = Farms(
        FarmName=data['FarmName'],
        village=data['village'],
        home_no=data['home_no'],
        moo=data['moo'],
        street=data['street'],
        soi=data['soi'],
        Location= f"{province.name_in_thai}, {district.name_in_thai}, {subdistrict.name_in_thai}",   
        Lat=data['latitude'],
        Lng=data['longitude'],
        OwnerID=OwnerID,
        province_id=data['province_id'],
        district_id=data['district_id'],
        subdistrict_id=data['subdistrict_id']
    )

    db.session.add(new_farm)
    db.session.commit()

    return jsonify({'message': 'Farm location saved successfully!'}), 201

# API USER DATA for map_admin
@app.route('/api/user_data_map', methods=['GET'])
def get_user_data_map():
    # Retrieve all users from database
    users = User.query.all()
    user_list = [{
        'id': user.id,
        'fname': user.fname,
        'lname': user.lname,
        'email': user.email,
        'phone': user.phone
    } for user in users]

    # Retrieve all farms for each user
    farms_data = []
    for user in users:
        farms = Farms.query.filter_by(OwnerID=user.id).all()
        farm_list = [{
            'FarmID': farm.FarmID,
            'FarmName': farm.FarmName,
            'village': farm.village,
            'home_no': farm.home_no,
            'moo': farm.moo,
            'street': farm.street,
            'soi': farm.soi,
            'location': farm.Location,
            'latitude': float(farm.Lat),
            'longitude': float(farm.Lng)
        } for farm in farms]
        farms_data.append({
            'id': user.id,
            'fname': user.fname,
            'lname': user.lname,
            'email': user.email,
            'phone': user.phone,
            'farms': farm_list
        })

    return jsonify({'users': user_list, 'farms_data': farms_data})

# API USER DATA for soil_admin
@app.route('/api/user_data_soil', methods=['GET'])
def get_user_data_soil():
    # Retrieve all users from database
    users = User.query.all()
    user_list = [{
        'id': user.id,
        'fname': user.fname,
        'lname': user.lname,
        'email': user.email,
        'phone': user.phone
    } for user in users]
    # Retrieve all farms for each user
    farms_data = []
    for user in users:
        farms = Farms.query.filter_by(OwnerID=user.id).all()
        farm_list = [{
            'FarmID': farm.FarmID,
            'FarmName': farm.FarmName,
            'village': farm.village,
            'home_no': farm.home_no,
            'moo': farm.moo,
            'street': farm.street,
            'soi': farm.soi,
            'location': farm.Location,
            'latitude': float(farm.Lat),
            'longitude': float(farm.Lng)
        } for farm in farms]
        farms_data.append({
            'user_id': user.id,
            'farms': farm_list
        })
    return jsonify({'users': user_list, 'farms_data': farms_data})

# ดึง Table จาก user id มาแสดง
@app.route('/api/user_farms', methods=['GET'])
def get_user_farms():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Unauthorized'}), 401

    farms = Farms.query.filter_by(OwnerID=user_id).all()
    farm_list = [{
        'FarmID': farm.FarmID,
        'FarmName': farm.FarmName,
        'village' : farm.village,
        'home_no' : farm.home_no,
        'moo' :     farm.moo,
        'street' : farm.street,
        'soi' :     farm.soi,
        'location': farm.Location,
        'latitude': float(farm.Lat), 
        'longitude': float(farm.Lng)
    } for farm in farms]

    return jsonify(farm_list)


# Route สำหรับแสดงหน้า map.html
@app.route('/map', methods=['GET', 'POST'])
def map_page():
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
    # ตรวจสอบว่าผู้ใช้ล็อกอินแล้วหรือยัง
    if not session.get("logged_in"):
        return redirect(url_for("login"))  # หากยังไม่ได้ล็อกอิน ให้เปลี่ยนไปหน้าล็อกอิน
    if request.method == 'POST':
        data = request.form
        OwnerID = session.get('user_id')
        farm_data = {
            'FarmName': data.get('FarmName'),
            'village': data.get('village'),
            'home_no' : data.get('home_no'),
            'street' : data.get('street'),
            'soi'   : data.get('soi'),
            'location' : f"{data.get('province_name')}, {data.get('district_name')}, {data.get('subdistrict_name')}",
            'latitude': data.get('latitude'),
            'longitude': data.get('longitude'),
            'OwnerID': OwnerID,
            'province_id': data.get('province_id'),
            'district_id': data.get('district_id'),
            'subdistrict_id': data.get('subdistrict_id'),
        }
        # Call API to save farm data
        response = requests.post('http://localhost:5000/api/farms', json=farm_data)
        return render_template('map.html', message=response.json().get('message', ''))
    return render_template('map.html',logged_in=logged_in)

# DELETE FARM
@app.route('/api/farms/<int:farm_id>', methods=['DELETE'])
def delete_farm(farm_id):
    user_id = session.get('user_id')
    print('\n FarmID',farm_id,'\nUser id: ', user_id)
    if not user_id:
        return jsonify({'error': 'Unauthorized'}), 401

    farm = Farms.query.filter_by(FarmID=farm_id, OwnerID=user_id).first()
    if not farm:
        return jsonify({'error': 'Farm not found or unauthorized access'}), 404

    db.session.delete(farm)
    db.session.commit()
    return jsonify({'message': 'Farm deleted successfully!'})

# ADMIN ตรวจดิน 
@app.route('/soil_admin')
def soil_admin():
    return render_template('soil_admin.html')

# Map Admin
@app.route('/api/map_admin/<int:farm_id>')
def map_admin(farm_id):
    farm = Farms.query.get(farm_id)
    user = User.query.get(farm.OwnerID)
    return render_template('map_admin.html', farm=farm_id, user=user)

# Admin ส่งคำขอลงพื้นที่เก็บตัวอย่างดิน
@app.route('/collect_soil_admin')
def soil_sample_request():
    return render_template('collect_soil_admin.html')


# บันทึกการใช้สารเคมี
@app.route('/chem_record',methods=['GET','POST'])
def chem_record():
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
    return render_template('chem_record.html',logged_in=logged_in)

#โรคและแมลงศัตรูพืชสำคัญ
@app.route("/diseasesinfo")
def disease_list():
    diseases = DiseaseInfo.query.all()
    # กรองโรคที่ไม่ต้องการแสดง เช่น diseaseID = 1 และ diseaseID = 3
    excluded_ids = [13]
    diseases_to_show = [disease for disease in diseases if disease.diseaseID not in excluded_ids]
    return render_template("diseasesinfo.html", diseases=diseases_to_show)

# API สำหรับดึงข้อมูลโรค
@app.route('/api/diseasesinfo/<int:diseaseID>', methods=['GET'])    
def get_disease(diseaseID):
    disease = DiseaseInfo.query.get(diseaseID)
    if not disease:
        return jsonify({"error": "Disease not found"}), 404
    return jsonify({
        "diseaseID": disease.diseaseID,    
        "name": disease.name,
        "description": disease.description,
        "symptoms": disease.symptoms,
        "prevention": disease.prevention,
        "treatment": disease.treatment,
        "image_url": disease.image_url
    })
    
# ข้อมูลทั่วไปเกี่ยวกับมะเขือเทศ
@app.route('/generalinfo')
def generalinfo():
    return render_template('generalinfo.html')

# ลักษณะของมะเขือเทศ
@app.route('/tomatochar')
def tomatochar():
    return render_template('tomatochar.html')

# วิะีการเพาะปลูกมะเขือเทศ
@app.route('/howtogrow')
def howtogrow():
    return render_template('howtogrow.html')

# ส่ง Notification ไปยัง User
@app.route('/api/notify/<int:farm_id>', methods=['POST'])
def send_notification(farm_id):
    data = request.json
    farm = Farms.query.get(farm_id)
    admin_id = session.get('admin_id')
    user_id = farm.OwnerID

    print("Received data:", data)
    print(user_id)
    print(admin_id)

    subject = data.get('subject')
    notification_date = data.get('date')
    notification_time = data.get('time')
    message = data.get('message')
    status = "รอการยืนยัน"

    if not subject or not message:
        return jsonify({"status": "error", "message": "Subject and message are required."}), 400

    # Determine the subject
    if subject == "Option 1":
        subject = "เจ้าหน้าที่ต้องการเก็บตัวอย่างดินในสวนของท่าน"
    elif subject == "Option 2":
        subject = "ข้อความจากเจ้าหน้าที่"
        current_datetime = datetime.now()
        notification_date = current_datetime.strftime('%Y-%m-%d')  # แปลงเป็นรูปแบบวันที่
        notification_time = current_datetime.strftime('%H:%M:%S')  # แปลงเป็นรูปแบบเวลา 

    try:
        # Save notification
        new_notification = Notification(
            farm_id=farm_id,
            admin_id=admin_id,
            user_id=user_id,
            inspection_date=notification_date,
            inspection_time=notification_time,
            status=status,
            subject=subject,
            message=message
        )

        db.session.add(new_notification)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": f"Database error: {str(e)}"}), 500

    return jsonify({"status": "success", "message": "Notification saved successfully!"}), 200


if __name__ == "__main__":
    CORS(app)
    app.run(debug=True)
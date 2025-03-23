import re
from app import app, db
from flask import render_template, request, redirect, url_for, session, jsonify, flash
from app.models import AllChemicals, SoilAnalysis, User, Admin, Province, District, Subdistrict, Farms, DiseaseInfo, Notification, PredictImage, Chemical, AdviceHistory
import os
import requests
from PIL import Image
import numpy as np
import tensorflow as tf
import bcrypt
import torch
from werkzeug.utils import secure_filename
from keras.preprocessing.image import img_to_array
from datetime import datetime, date, timedelta
from sqlalchemy.orm import joinedload
from ultralytics import YOLO
from werkzeug.security import generate_password_hash
from itsdangerous import URLSafeTimedSerializer
from flask_mail import Mail, Message

from . import mail


# ตั้งค่าโฟลเดอร์ Cache สำหรับ YOLOv8
ultralytics_cache_path = os.path.join(os.getcwd(), "ultralytics_cache")
os.environ["ULTRALYTICS_CACHE_DIR"] = ultralytics_cache_path

# Create the directory if it does not exist
if not os.path.exists(ultralytics_cache_path):
    os.makedirs(ultralytics_cache_path)

# Load model ตรวจสอบว่าเป็นใบไม้มั้ย
model1 = YOLO("app/static/models/model1.pt")
# Load model 2 ตรวจสอบว่าเป็นโรคมั้ย
model2 = YOLO("app/static/models/model2.pt")  # แทน Mobilenet

# Directory to save uploaded images
BASE_PATH = os.getcwd()
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_PATH, 'app', 'static', 'uploads')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

#หน้า result
@app.route('/result', methods=['GET','POST'])
def result():
    logged_in = session.get("logged_in", False)
    user_id = session.get("user_id")
    
    if 'image_name' not in request.files:
        return render_template('predict.html', error_message="กรุณาอัปโหลดรูปภาพ", logged_in=logged_in, user_id=user_id)

    # รับไฟล์ที่อัปโหลด
    upload_file = request.files['image_name']

    if upload_file.filename == '':
        return render_template('predict.html', error_message="กรุณาเลือกไฟล์", logged_in=logged_in, user_id=user_id)

    # ตรวจสอบว่าไฟล์ที่อัปโหลดมีชนิดที่อนุญาตหรือไม่
    if not allowed_file(upload_file.filename):
        return render_template('predict.html', error_message="กรุณาอัปโหลดไฟล์ที่เป็นรูปภาพ (PNG, JPG, JPEG, GIF)", logged_in=logged_in, user_id=user_id)

    #filename = secure_filename(upload_file.filename)
    # บันทึกไฟล์ที่อัปโหลด
    filename = re.sub(r'[\/:*?"<>|]', '', upload_file.filename)  # ลบอักขระต้องห้าม
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    upload_file.save(file_path)
    
    # === Step 1: ตรวจจับใบมะเขือเทศด้วย Model1 ===
    results1 = model1(file_path)  # ใช้ YOLOv8 Detection
    detections = results1[0].boxes.xyxy  # ดึง bounding boxes (ถ้ามี)
    
    if len(detections) == 0:
        return render_template('predict.html', error_message="กรุณาอัปโหลดภาพใบมะเขือเทศ", logged_in=logged_in, user_id=user_id)
    
    # === Step 2: ครอปใบมะเขือเทศที่เจอ ===
    from PIL import Image
    image = Image.open(file_path)
    x1, y1, x2, y2 = map(int, detections[0])  # ใช้ใบที่ตรวจเจอ
    cropped_image = image.crop((x1, y1, x2, y2))
    
    # บันทึกภาพที่ครอป
    cropped_filename = f"cropped_{filename}"
    cropped_path = os.path.join(app.config['UPLOAD_FOLDER'], cropped_filename)
    cropped_image.save(cropped_path)

    # === Step 1: ตรวจจับใบมะเขือเทศด้วย Model1 ===
    results1 = model1(file_path)  # ใช้ YOLOv8 Detection
    detections = results1[0].boxes.xyxy  # ดึง bounding boxes (ถ้ามี)

    if len(detections) == 0:
        flash("ไม่พบใบมะเขือเทศในภาพ กรุณาอัปโหลดใหม่!", "error")
        return redirect(url_for('predict'))

    # === Step 2: ครอปใบมะเขือเทศที่เจอ ===
    from PIL import Image
    image = Image.open(file_path)
    x1, y1, x2, y2 = map(int, detections[0])  # ใช้ใบที่ตรวจเจอ
    cropped_image = image.crop((x1, y1, x2, y2))

    # บันทึกภาพที่ครอป
    cropped_filename = f"cropped_{filename}"
    cropped_path = os.path.join(app.config['UPLOAD_FOLDER'], cropped_filename)
    cropped_image.save(cropped_path)

    # === Step 3: จำแนกโรคด้วย Model2 ===
    results2 = model2(cropped_path)  # ใช้ YOLOv8 Classification Model ในการจำแนกโรค
    predicted_class = results2[0].probs.top1  # คลาสที่ทำนายได้
    confidence = results2[0].probs.top1conf * 100  # ค่าconfidence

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
    predicted_label = class_labels[predicted_class]

    print("Class index ", predicted_class)
    print(predicted_label)
    
    # Query disease information from database
    disease_info = DiseaseInfo.query.filter_by(name=predicted_label).first()

    if disease_info:
        # result page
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
            logged_in=logged_in,
            user_id=user_id
        )
    else:
        # No disease information found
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
            logged_in=logged_in,
            user_id=user_id
        )

@app.route('/predict', methods=['GET'])
def predict():
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
    user_id = session.get("user_id")
    return render_template('predict.html', logged_in=logged_in, user_id=user_id)

# Context processor ให้ fname และ lname สามารถเข้าถึงได้ในทุก template
@app.context_processor
def inject_session_data():
    return {
        'logged_in': session.get("logged_in", False),
        'user_id': session.get("user_id"),
        'fname': session.get('user_fname'),
        'lname': session.get('user_lname'),
        'admin_id': session.get('admin_id'),
        'username': session.get('admin_username'),
    }


# หน้าหลัก
@app.route('/')
def home():
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
    user_id = session.get("user_id")  # ดึง user_id จาก session

    farm_id = None
    if logged_in and user_id:
        # ดึง farm_id ที่เกี่ยวข้องกับ user_id
        farm = Farms.query.filter_by(OwnerID=user_id).first()  # ดึงฟาร์มแรกที่ผู้ใช้เป็นเจ้าของ
        if farm:
            farm_id = farm.FarmID

    # ส่ง logged_in และ farm_id ไปยัง Template
    return render_template("home.html", logged_in=logged_in, farm_id=farm_id)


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
        login_input = request.form.get('login_input', '').strip()  # ดึงค่าจากฟอร์มและตัดช่องว่าง
        password = request.form.get('password', '').strip()

        # ตรวจสอบว่าป้อนข้อมูลครบหรือไม่
        if not login_input or not password:
            flash('กรุณากรอกอีเมล/เบอร์โทรศัพท์ และรหัสผ่าน', 'warning')
            return redirect(url_for('login'))

        # ค้นหาผู้ใช้ตามอีเมลหรือหมายเลขโทรศัพท์
        user = User.query.filter((User.email == login_input) | (User.phone == login_input)).first()
        
        if user:
            if bcrypt.checkpw(password.encode('utf-8'), user.password.encode('utf-8')):  # ตรวจสอบรหัสผ่าน
                session.permanent = True
                session['user_id'] = user.id  
                session['user_fname'] = user.fname  
                session['user_lname'] = user.lname  
                session["logged_in"] = True
                flash('เข้าสู่ระบบสำเร็จ!', 'success')
                return redirect(url_for('home'))
            else:
                flash('รหัสผ่านไม่ถูกต้อง', 'danger')  # แจ้งเตือนเมื่อรหัสผ่านผิด
        else:
            flash('ไม่พบบัญชีผู้ใช้งาน', 'danger')  # แจ้งเตือนเมื่อไม่มีบัญชีในระบบ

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
    session.pop('user',None)
    session.pop('admin',None)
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

# API USER DATA for soil_admin
@app.route('/api/user_data_soil', methods=['GET'])
def get_user_data_soil():
    # Retrieve all users from database
    users = User.query.all()
    user_list = []
    farms_data = []

    for user in users:
        # Retrieve farms for the current user
        farms = Farms.query.filter_by(OwnerID=user.id).all()

        if farms:  # Only add users who have farms
            user_data = {
                'id': user.id,
                'fname': user.fname,
                'lname': user.lname,
                'email': user.email,
                'phone': user.phone
            }
            user_list.append(user_data)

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

            # Retrieve notifications for this user
            notify = Notification.query.filter_by(subject='เจ้าหน้าที่ต้องการเก็บตัวอย่างดินในสวนของท่าน').all()
            notify_list = [{
                'inspection_date': noti.inspection_date.strftime('%Y-%m-%d') if noti.inspection_date else "ไม่ระบุ",
                'id': noti.id,
                'admin_id': noti.admin_id,
                'user_id': noti.user_id,
                'farm_id': noti.farm_id,
                'status': noti.status,
                'subject': noti.subject
            } for noti in notify]
    
    return jsonify({'users': user_list, 'farms_data': farms_data, 'notify': notify_list})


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

    user_id = session.get('user_id')
    
    if user_id is None:  # ถ้าผู้ใช้ยังไม่ได้ล็อกอิน
        return redirect(url_for('login'))  # ส่งไปหน้า login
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
    print('\n FarmID', farm_id, '\nUser id: ', user_id)
    if not user_id:
        return jsonify({'error': 'Unauthorized'}), 401

    farm = Farms.query.filter_by(FarmID=farm_id, OwnerID=user_id).first()
    if not farm:
        return jsonify({'error': 'Farm not found or unauthorized access'}), 404

    # ลบ notifications ที่ตรงกับ farm ที่จะลบ
    notifications = Notification.query.filter_by(farm_id=farm_id).all()
    for notification in notifications:
        db.session.delete(notification)

    # ลบ farm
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
    # Convert Decimal to float for Lat and Lng
    farm.Lat = float(farm.Lat)
    farm.Lng = float(farm.Lng)

    return render_template('map_admin.html', farm=farm, user=user)

# Admin ส่งคำขอลงพื้นที่เก็บตัวอย่างดิน
@app.route('/collect_soil_admin')
def soil_sample_request():
    # ดึงข้อมูล Notification ที่มี subject ตรงกับ 'เจ้าหน้าที่ต้องการเก็บตัวอย่างดินในสวนของท่าน'
    notifications = Notification.query.filter_by(subject='เจ้าหน้าที่ต้องการเก็บตัวอย่างดินในสวนของท่าน').all()
    notify_list = [{
        'inspection_date': noti.inspection_date.strftime('%Y-%m-%d') if noti.inspection_date else "ไม่ระบุ",
        'id': noti.id,
        'admin_id': noti.admin_id,
        'user_id': noti.user_id,
        'farm_id': noti.farm_id,
        'status': noti.status
    } for noti in notifications]
    
    return render_template('collect_soil_admin.html', notifications=notify_list)

# บันทึกผลตรวจดิน
@app.route('/api/save_soil_data/<int:farm_id>', methods=['POST'])
def save_soil_data(farm_id):
    data = request.get_json()
    admin_id = session.get('admin_id')
    farm = Farms.query.filter_by(FarmID=farm_id).first()
    OwnerID = farm.OwnerID
    # หา user_id จาก OwnerID
    user = User.query.filter_by(id=OwnerID).first()
    user_id = user.id

    pH_buffer = data.get('pH')
    pH_general = data.get('pH2')
    EC = data.get('EC')
    Ca = data.get('Ca')
    soil_texture = data.get('soil_texture')
    K = data.get('K')
    P = data.get('P')
    Mg = data.get('Mg')
    OM = data.get('OM')
    chemical_residue = data.get('chemical_residue')

    notification = Notification.query.filter_by(farm_id=farm_id, status='กำลังดำเนินการ').first()
    if notification:
        notification.status = 'เสร็จสิ้น'

    # Create a new SoilData object and add it to the database
    soil_data = SoilAnalysis(admin_id = admin_id, user_id=user_id, farm_id=farm_id, pH_buffer=pH_buffer, pH_general=pH_general, EC=EC, Ca=Ca, soil_texture=soil_texture,
                         K=K, P=P, Mg=Mg, OM=OM, chemical_residue=chemical_residue)
    db.session.add(soil_data)

    notification = Notification.query.filter_by(user_id=user_id, farm_id=farm_id, status='รอการตรวจสอบ').first()
    if notification:
        notification.status = 'เสร็จสิ้น'  # Update status to "เสร็จสิ้น"
        db.session.commit() #Commit Notify

    db.session.commit()

    return jsonify({'message': 'Soil data saved successfully!'}), 201

# เรียกดูดินที่บันทึก
@app.route('/api/get_soil_data/<int:farm_id>', methods=['GET'])
def get_soil_data(farm_id):
    # Fetch soil data from farm_id
    soil_data = SoilAnalysis.query.filter_by(farm_id=farm_id).first()

    if soil_data:
        # Return the soil data as JSON
        return jsonify({
            'pH_buffer': soil_data.pH_buffer,
            'pH_general': soil_data.pH_general,
            'EC': soil_data.EC,
            'Ca': soil_data.Ca,
            'soil_texture': soil_data.soil_texture,
            'K': soil_data.K,
            'P': soil_data.P,
            'Mg': soil_data.Mg,
            'OM': soil_data.OM,
            'chemical_residue' : soil_data.chemical_residue
        })
    else:
        return jsonify({'message': 'No soil data found for this farm.'}), 404

# chem_home
@app.route('/chem_home', methods=['GET'])
def chemical_home():
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
    return render_template('chem_home.html',logged_in=logged_in)

# ประวัติการใช้สารเคมี
@app.route('/chem_record/<int:farm_id>', methods=['GET', 'POST'])
def chem_record(farm_id):
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
    user_id = session.get('user_id')
    farms = Farms.query.filter_by(OwnerID=user_id).all()

    # ค้นหาฟาร์มที่ตรงกับ farm_id
    farm = Farms.query.filter_by(FarmID=farm_id, OwnerID=user_id).first()
    chemicals = Chemical.query.filter_by(farm_id=farm_id).all()

    return render_template('chem_record.html', logged_in=logged_in, farms=farms, farm=farm, farm_id=farm_id, chemicals=chemicals)

# เพิ่มการใช้สารเคมี
@app.route('/add_chem/<int:farm_id>', methods=['GET', 'POST'])
def add_chem(farm_id):
    user_id = session.get('user_id')
    farms = Farms.query.filter_by(OwnerID=user_id).all()
    farm = Farms.query.filter_by(FarmID=farm_id).first()
    all_chemicals = AllChemicals.query.filter(
        (AllChemicals.user_id == None) | (AllChemicals.user_id == user_id)
    ).all()


    if request.method == 'POST':
        data = request.get_json()
        chemical_id = data.get("chemical_id")
        quantity = data.get("quantity")
        unit = data.get("unit")
        user_id = session.get('user_id')
        farm_id = farm_id

        use_date = data.get("use_date")

        # บันทึกสารเคมีใหม่ลงในฐานข้อมูล
        new_chemical = Chemical(
            date=datetime.now(),
            use_date=use_date,
            quantity=quantity,
            unit=unit,
            user_id=user_id,
            farm_id=farm_id,
            chemical_id=chemical_id
        )
        db.session.add(new_chemical)
        db.session.commit()

        # ส่งข้อความตอบกลับหลังจากบันทึกข้อมูลสำเร็จ
        return jsonify({"message": "บันทึกสำเร็จ!"}), 200
    # การทำ GET (การ render หน้า HTML)
    return render_template('add_chem.html', all_chemicals=all_chemicals, farms=farms, farm=farm)

#เพิ่มสารเคมีที่ไม่มีใน allChemicals
@app.route('/add_new_chem/<int:farm_id>', methods=['POST'])
def add_new_chem(farm_id):
    user_id = session.get('user_id')
    
    # รับข้อมูลจากฟอร์มที่ส่งมาจากหน้า HTML
    data = request.get_json()
    new_chemical_name = data.get('chemical_name')
    quantity = data.get('quantity')
    unit = data.get('unit')
    use_date = data.get('use_date')

    if not new_chemical_name or not quantity or not unit or not use_date:
        return jsonify({"message": "ข้อมูลไม่ครบถ้วน"}), 400  # แจ้งข้อผิดพลาดหากข้อมูลไม่ครบ

    try:
        # สร้างสารเคมีใหม่และบันทึกในฐานข้อมูล
        new_chemical = AllChemicals(
            name=new_chemical_name,
            image_filename='/No_image.png',
            user_id=user_id  # บันทึก user_id เพื่อเชื่อมโยงกับผู้ใช้งาน
        )
        db.session.add(new_chemical)
        db.session.commit()  # บันทึกสารเคมีใหม่
        
        # สร้างรายการบันทึกการใช้สารเคมีในตาราง Chemical
        new_chemical_record = Chemical(
            date=datetime.now(),
            use_date=use_date,
            quantity=quantity,
            unit=unit,
            user_id=user_id,
            farm_id=farm_id,
            chemical_id=new_chemical.id  # ใช้ chemical_id จากสารเคมีใหม่
        )
        db.session.add(new_chemical_record)
        db.session.commit()  # บันทึกรายการการใช้สารเคมี

        return jsonify({"message": "สารเคมีใหม่ถูกเพิ่มเรียบร้อย!"}), 200
    
    except Exception as e:
        db.session.rollback()  # ยกเลิกการเปลี่ยนแปลงในกรณีที่เกิดข้อผิดพลาด
        print(f"Error: {e}")  # แสดงข้อผิดพลาดใน console
        return jsonify({"message": "เกิดข้อผิดพลาดในการเพิ่มสารเคมี"}), 500



# ลบสารเคมีที่เกษตรกรใช้
@app.route('/delete_chem/<int:chem_id>', methods=['DELETE'])
def delete_chem(chem_id):
    chem = Chemical.query.get(chem_id)
    if chem:
        db.session.delete(chem)
        db.session.commit()
        return jsonify({"message": "ลบสำเร็จ!"}), 200
    return jsonify({"message": "ไม่พบสารเคมี!"}), 404


# ประวัติการส่งตัวอย่างดิน soil_record.html
@app.route('/soil_record',methods=['GET','POST'])
def soil_record():
    
    user_id = session.get('user_id')  # ใช้ .get() เพื่อป้องกัน KeyError

    if user_id is None:  # ถ้าผู้ใช้ยังไม่ได้ล็อกอิน
        return redirect(url_for('login'))  # ส่งไปหน้า login
    
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน

    # ดึงข้อมูล SoilAnalysis สำหรับฟาร์มที่เจ้าของเป็นผู้ใช้คนนี้
    records = db.session.query(SoilAnalysis, Farms, User) \
        .join(Farms, Farms.FarmID == SoilAnalysis.farm_id) \
        .join(User, User.id == Farms.OwnerID) \
        .filter(Farms.OwnerID == user_id) \
        .all()

    return render_template('soil_record.html',logged_in=logged_in, records=records)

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
        "image_url": disease.image_url,
    })
    
# ข้อมูลทั่วไปเกี่ยวกับมะเขือเทศ
@app.route('/generalinfo')
def generalinfo():
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
    user_id = session.get("user_id")  # ดึง user_id จาก session
    return render_template('generalinfo.html', logged_in=logged_in,user_id=user_id)

# ลักษณะของมะเขือเทศ
@app.route('/tomatochar')
def tomatochar():
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
    user_id = session.get("user_id")  # ดึง user_id จาก session
    return render_template('tomatochar.html', logged_in=logged_in,user_id=user_id)

# วิธีการเพาะปลูกมะเขือเทศ
@app.route('/howtogrow')
def howtogrow():
    logged_in = session.get("logged_in", False)  # ตรวจสอบสถานะล็อกอิน
    user_id = session.get("user_id")  # ดึง user_id จาก session
    return render_template('howtogrow.html', logged_in=logged_in,user_id=user_id)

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
        
    # กำหนดสถานะตามหัวข้อ
    if subject == "ข้อความจากเจ้าหน้าที่":
        status = "เสร็จสิ้น"  # กำหนดสถานะอื่นที่ไม่ใช่ "รอการยืนยัน"
    else:
        status = "รอการยืนยัน"  # ใช้ค่า default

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

# Get Notification จาก admin

@app.route('/api/get_notify', methods=['GET'])
def get_notify():
    user_id = session.get('user_id')  # ดึง user_id จาก session
    if not user_id:
        return jsonify({"status": "error", "message": "Unauthorized."}), 401

    try:
        # ดึงฟาร์มทั้งหมดที่เป็นของ User
        farms = Farms.query.filter_by(OwnerID=user_id).all()
        farm_ids = [farm.FarmID for farm in farms]

        # ดึง Notification ของฟาร์มที่ User เป็นเจ้าของ
        notifications = Notification.query.filter(Notification.farm_id.in_(farm_ids)).order_by(Notification.id.desc()).all()

        # แปลงข้อมูล Notification เป็น JSON
        notifications_data = [
            {
                "id": notification.id,
                "farm_id": notification.farm_id,
                "admin_id": notification.admin_id,
                "user_id": notification.user_id,
                "inspection_date": notification.inspection_date.strftime('%Y-%m-%d') if notification.inspection_date else None,
                "inspection_time": notification.inspection_time.strftime('%H:%M:%S') if notification.inspection_time else None,
                "status": notification.status,
                "subject": notification.subject,
                "message": notification.message
            }
            for notification in notifications
        ]

        return jsonify({"status": "success", "notifications": notifications_data}), 200

    except Exception as e:
        return jsonify({"status": "error", "message": f"Database error: {str(e)}"}), 500


@app.route('/api/update_status/<int:notification_id>', methods=['POST'])
def update_status(notification_id):
    data = request.get_json()
    status = data.get('status')

    notification = Notification.query.get(notification_id)
    if notification:
        notification.status = status
        db.session.commit()
        return jsonify({"status": "success"})
    else:
        return jsonify({"status": "error", "message": "Notification not found"})

    
#ส่งภาพโรคไปให้เจ้าหน้าที่ตรวจสอบ
@app.route('/result/submit', methods=['POST'])
def submit_advice():
    user_id = session.get('user_id')
    image_url = request.form.get('image_url')
    prediction_result = request.form.get('prediction_result')
    confidence_rate = request.form.get('confidence_rate')
    request_subject = request.form.get('subject') 
    request_msg = request.form.get('details')
    advice_date = ''

    predict_image = PredictImage(
        user_id=user_id,
        image_url=image_url,
        prediction_result=prediction_result,
        confidence_rate=confidence_rate,
        advice_date=advice_date,
        request_subject=request_subject,
        request_msg=request_msg,
        status='รอการตรวจสอบ'
    )

    db.session.add(predict_image)
    db.session.commit()
    return redirect(url_for('disease_advice', user_id=user_id))

# ตรวจสอบผลการวินิจฉัย
@app.route('/disease_advice', methods=['GET'])
def disease_advice():
    logged_in = session.get("logged_in", False)
    user_id = session.get('user_id')
    predict_images = PredictImage.query.filter_by(user_id=user_id).all()

    predict_image_ids = [img.id for img in predict_images]  # ดึง id ของ predict_images
    
    # ดึงเฉพาะคำแนะนำที่ตรงกับ predict_image_ids เท่านั้น
    advice_history = AdviceHistory.query.options(joinedload(AdviceHistory.predict_image))\
        .filter(AdviceHistory.image_id.in_(predict_image_ids))\
        .order_by(AdviceHistory.advice_date.desc()).all()
    
    return render_template('disease_advice.html', predict_images=predict_images, logged_in=logged_in, advice_history=advice_history)

# แก้ไขผลการวินิจฉัยสำหรับ admin
@app.route('/edit_advice')
def show_advice():
    user = User.query.all()
    predict_image = PredictImage.query.all()
    return render_template('edit_advice.html',user=user, predict_images=predict_image)

@app.route('/save_advice', methods=['POST'])
def save_advice():
    image_id = request.json.get('image_id')
    advice = request.json.get('advice')

    predict_image = PredictImage.query.get(image_id)

    if predict_image:
        # ✅ บันทึกคำแนะนำใหม่ลงใน AdviceHistory (ไม่แก้ไขของเดิม)
        new_advice_history = AdviceHistory(
            image_id=image_id,
            advice=advice,
            advice_date=datetime.now()
        )
        db.session.add(new_advice_history)

        # ✅ อัปเดตสถานะของภาพเป็น "เสร็จสิ้น" เพื่อป้องกันการแก้ไขย้อนหลัง
        predict_image.advice = advice
        predict_image.advice_date = datetime.now()
        predict_image.status = 'เสร็จสิ้น'
        
        db.session.commit()

        return jsonify({"message": "บันทึกคำแนะนำใหม่เรียบร้อย"}), 200
    else:
        return jsonify({"message": "ไม่พบข้อมูลของภาพ"}), 404



#ประวัติการให้คำแนะนำโรค
@app.route('/advice_history')
def advice_history():
    advice_history = AdviceHistory.query.options(joinedload(AdviceHistory.predict_image))\
                                       .order_by(AdviceHistory.advice_date.desc()).all()
    return render_template('advice_history.html', advice_history=advice_history)

# บันทึกผลการวิเคราะห์ดิน
@app.route('/soil_analysis_history',methods=['GET','POST'])
def soil_analysis_history():
    
    records = db.session.query(SoilAnalysis, Farms, User).join(Farms, Farms.FarmID == SoilAnalysis.farm_id).join(User, User.id == Farms.OwnerID).all()
    print(records)

    return render_template('soil_analysis_history.html', records=records)

# User Profile Update
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if not session.get('logged_in'):
        flash('Please login to access this page.', 'danger')
        return redirect(url_for('login'))

    user_id = session.get('user_id')
    user = User.query.get(user_id)

    if request.method == 'POST':
        user.fname = request.form['fname']
        user.lname = request.form['lname']
        user.phone = request.form['phone']
        user.details = request.form['details']
        user.city = request.form['city']
        user.state = request.form['state']
        user.zip = request.form['zip']

        db.session.commit()
        flash('Your profile has been updated!', 'success')
        return redirect(url_for('profile'))

    return render_template('profile.html', user=user, logged_in=True)

#Update Password
@app.route('/update-password', methods=['POST'])
def update_password():
    if not session.get('logged_in'):
        flash('Please login to access this page.', 'danger')
        return redirect(url_for('login'))

    user_id = session.get('user_id')
    user = User.query.get(user_id)

    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')

    if not current_password or not new_password or not confirm_password:
        flash('All fields are required.', 'danger')
        return redirect(url_for('profile'))

    if not bcrypt.checkpw(current_password.encode('utf-8'), user.password.encode('utf-8')):
        flash('Current password is incorrect.', 'danger')
        return redirect(url_for('profile'))

    if new_password != confirm_password:
        flash('New passwords do not match.', 'danger')
        return redirect(url_for('profile'))

    # อัปเดตรหัสผ่าน
    user.password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    db.session.commit()

    flash('Your password has been updated!', 'success')
    return redirect(url_for('profile'))


# ตรวจสอบสารเคมีที่เกษตรกรใช้
@app.route('/chem_record_admin', methods=['GET','POST'])
def chem_record_admin():
    return render_template('chem_record_admin.html')

@app.route('/chem_record2_admin/<int:farm_id>', methods=['GET', 'POST'])
def chem_record2_admin(farm_id):
    farm = Farms.query.get(farm_id)
    user = User.query.get(farm.OwnerID)
    chemicals = Chemical.query.filter_by(farm_id=farm_id).all()
    all_chemicals = AllChemicals.query.all()

    return render_template(
        'chem_record2_admin.html',
        farm=farm,
        farm_id=farm_id,
        chemicals=chemicals,
        all_chemicals=all_chemicals,
        user=user
    )
    

from flask import render_template_string

# For sending email securely
s = URLSafeTimedSerializer(app.config['SECRET_KEY'])

app.config['SECRET_KEY'] = 'your_secret_key'
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'pratya.po@kkumail.com'
app.config['MAIL_PASSWORD'] = 'o899495766'

# RESET PASSWORD
@app.route('/reset', methods=['GET', 'POST'])
def reset_request():
    if request.method == 'POST':
        email = request.form['email']
        token = s.dumps(email, salt='reset-password')
        reset_url = url_for('reset_token', token=token, _external=True)
        
        # ใช้ HTML template ส่งอีเมล
        email_body = render_template_string(open('reset_password.html').read(), reset_url=reset_url)

        msg = Message('Reset Your Password', sender='noreply@gmail.com', recipients=[email])
        msg.html = email_body  # ใช้ HTML อีเมล
        mail.send(msg)

        flash('Reset password link sent to your email', 'info')
        return redirect(url_for('reset_request'))

    return render_template('reset_request.html')

@app.route('/reset/<token>', methods=['GET', 'POST'])
def reset_token(token):
    try:
        email = s.loads(token, salt='reset-password', max_age=900)  # Token ใช้ได้ 15 นาที
    except:
        flash('The reset link is invalid or has expired.', 'danger')
        return redirect(url_for('reset_request'))

    if request.method == 'POST':
        new_password = request.form['password']
        # 🔹 UPDATE PASSWORD ใน DATABASE (ตัวอย่างเท่านั้น)
        print(f'Password for {email} has been changed to: {new_password}')  # เปลี่ยนเป็นบันทึกลง DB จริง

        flash('Your password has been reset!', 'success')
        return redirect(url_for('login'))  # เปลี่ยนเส้นทางไปหน้า Login

    return render_template('reset_password.html')

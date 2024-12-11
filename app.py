import os
import numpy as np
import tensorflow as tf
from PIL import Image
from flask import Flask, render_template, request, url_for, redirect,session, jsonify, flash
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

# บัญชีผู้ใช้
class User(db.Model):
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
    FarmID = db.Column(db.Integer, primary_key=True)
    FarmName = db.Column(db.String(255), nullable=False)  # ชื่อฟาร์ม
    Location = db.Column(db.String(255), nullable=False)  # ที่ตั้ง
    Lat = db.Column(db.Numeric(10, 8), nullable=False)  # ละติจูด
    Lng = db.Column(db.Numeric(11, 8), nullable=False)  # ลองจิจูด
    OwnerID = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # เจ้าของฟาร์ม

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

# Context processor ให้ fname และ lname สามารถเข้าถึงได้ในทุก template
@app.context_processor
def inject_user():
    return dict(uid=session.get('user_id'), fname=session.get('user_fname'), lname=session.get('user_lname'))

# หน้าหลัก
@app.route('/')
def home():
    return render_template('home.html')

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
            flash('Login successful!', 'success')  # แสดงข้อความ login สำเร็จ
            return redirect(url_for('home'))  # Redirect ไปยังหน้า Home
        else:
            flash('Invalid email or password')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()  # Clear the session
    flash('You have been logged out successfully.', 'success')  # Optional: Flash a message
    return redirect(url_for('login'))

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
@app.route('/map', methods=['GET', 'POST'])
def map():
    if request.method == 'POST':
        data = request.get_json()
        farm_name = data.get('farm_name')
        location = data.get('location')
        lat = data.get('lat')
        lng = data.get('lng')
        owner_id = session.get('user_id')  # ID ผู้ใช้งานที่ล็อกอิน

        if owner_id is None:
            return jsonify({'message': 'กรุณาทำการเข้าสู่ระบบก่อนใช้ฟังก์ชันนี้!'}), 403

        if not all([farm_name, location, lat, lng]):
            return jsonify({'message': 'กรุณากรอกข้อมูลให้ครบถ้วน!'}), 400

        try:
            new_farm = Farms(
                FarmName=farm_name,
                Location=str(location),
                Lat=float(lat),
                Lng=float(lng),
                OwnerID=owner_id
            )
            db.session.add(new_farm)
            db.session.commit()
            return jsonify({'message': 'เพิ่มข้อมูลฟาร์มสำเร็จ!'}), 201
        except Exception as e:
            db.session.rollback()
            return jsonify({'message': f'เกิดข้อผิดพลาด: {str(e)}'}), 500
    else:
        farms = Farms.query.filter_by(OwnerID=session.get('user_id')).all()
    
    return render_template('map.html', farms=farms)

# บันทึกการใช้สารเคมี
@app.route('/chem_record',methods=['GET','POST'])
def chem_record():
    return render_template('chem_record.html')

if __name__ == "__main__":
    app.run()
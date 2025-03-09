from app import db
import bcrypt
from datetime import datetime
from sqlalchemy.orm import relationship
from sqlalchemy import Enum

# บัญชีผู้ใช้
class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    fname = db.Column(db.String(100), nullable=False)
    lname = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(10), nullable=False) 
    # คอลัมน์ใหม่
    details = db.Column(db.String(255), default=None)
    city = db.Column(db.String(255), default=None)
    state = db.Column(db.String(255), default=None)
    zip = db.Column(db.CHAR(5), default=None)


    def __init__(self,fname,lname,email,password,phone, details=None, city=None, state=None, zip=None):
        self.fname = fname
        self.lname = lname
        self.email = email
        self.password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        self.phone = phone
        self.details = details
        self.city = city
        self.state = state
        self.zip = zip
    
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
    status = db.Column(db.Enum('รอการยืนยัน', 'ไม่ยินยอม', 'กำลังดำเนินการ', 'เสร็จสิ้น'), default='รอการยืนยัน')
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

# ผลการวิเคราะห์ตัวอย่างดิน
class SoilAnalysis(db.Model):
    __tablename__ = 'soil_analysis'
    id = db.Column(db.Integer, primary_key=True)
    pH_buffer = db.Column(db.Float, nullable=False)  # pH (buffer)
    pH_general = db.Column(db.String(255), nullable=True)  # pH (general)
    EC = db.Column(db.Float, nullable=True)  # Electrical Conductivity
    Ca = db.Column(db.Float, nullable=True)  # Calcium (Ca)
    soil_texture = db.Column(db.String, nullable=True)  # Soil Texture
    K = db.Column(db.Float, nullable=True)  # Potassium (K)
    P = db.Column(db.Float, nullable=True)  # Phosphorus (P)
    Mg = db.Column(db.Float, nullable=True)  # Magnesium (Mg)
    OM = db.Column(db.Float, nullable=True)  # Organic Matter (OM)
    sample_date = db.Column(db.DateTime, default=datetime.utcnow)  # Date of Sample
    chemical_residue = db.Column(db.String(500), nullable=True)
    
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # ผู้ใช้
    farm_id = db.Column(db.Integer, db.ForeignKey('farms.FarmID'), nullable=False)  # ฟาร์ม
    admin_id = db.Column(db.Integer, db.ForeignKey('admin.id'), nullable=True)  # แอดมินที่รับผิดชอบ
    notification_id = db.Column(db.Integer, db.ForeignKey('notifications.id'), nullable=True)  # การแจ้งเตือนที่เกี่ยวข้อง
    
    # Relationships
    user = db.relationship('User', backref=db.backref('soil_analyses', lazy=True))  # เชื่อมกับผู้ใช้
    farm = db.relationship('Farms', backref=db.backref('soil_analyses', lazy=True))  # เชื่อมกับฟาร์ม
    admin = db.relationship('Admin', backref=db.backref('soil_analysis_tasks', lazy=True))  # เชื่อมกับแอดมิน
    notification = db.relationship('Notification', backref=db.backref('soil_analysis_records', lazy=True))  # เชื่อมกับการแจ้งเตือน

    def __init__(self, pH_buffer,pH_general, EC, Ca, soil_texture, K, P, Mg, OM, chemical_residue, user_id, farm_id, admin_id=None, notification_id=None):
        self.pH_buffer = pH_buffer
        self.pH_general = pH_general
        self.EC = EC
        self.Ca = Ca
        self.soil_texture = soil_texture
        self.K = K
        self.P = P
        self.Mg = Mg
        self.OM = OM
        self.chemical_residue = chemical_residue
        self.user_id = user_id
        self.farm_id = farm_id
        self.admin_id = admin_id
        self.notification_id = notification_id

# result.html ขอคำแนะนำเพิ่มเติมจากเจ้าหน้าที่
class PredictImage(db.Model):
    __tablename__ = 'predict_image'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    admin_id = db.Column(db.Integer, db.ForeignKey('admin.id'), nullable=True)
    image_url = db.Column(db.String(255), nullable=False)
    prediction_result = db.Column(db.String(255), nullable=False)
    confidence_rate = db.Column(db.Float, nullable=False)
    request_date = db.Column(db.DateTime, server_default=db.func.now())
    request_subject = db.Column(db.String(255), nullable=False)
    request_msg = db.Column(db.String(500), nullable=True)
    status = db.Column(db.Enum('รอการตรวจสอบ', 'เสร็จสิ้น'), default='รอการตรวจสอบ')
    advice_date = db.Column(db.DateTime, server_default=db.func.now(), nullable=True)
    advice = db.Column(db.Text, nullable=True)

    user = db.relationship('User', backref='predict_images')
    admin = db.relationship('Admin', backref='predict_images')


# ตารางสารเคมีที่ใช้ในสวนเกษตรกร
class Chemical(db.Model):
    __tablename__ = 'chemical'
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    use_date = db.Column(db.Date, nullable=False)  # วันที่ใช้สารเคมี
    quantity = db.Column(db.Float, nullable=False)

    unit = db.Column(db.Enum(
            "มิลลิลิตร (ml)",
            "ลิตร (L)",
            "กรัม (g)",
            "กิโลกรัม (kg)",
            "ลูกบาศก์เซนติเมตร (cc)"
        ),
        nullable=False
    )

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    user = db.relationship('User', backref=db.backref('chemicals', lazy=True))

    farm_id = db.Column(db.Integer, db.ForeignKey('farms.FarmID'), nullable=False)
    farm = db.relationship('Farms', backref=db.backref('chemicals', lazy=True))

    chemical_id = db.Column(db.Integer, db.ForeignKey('allchemicals.id'), nullable=False)
    chemical = db.relationship("AllChemicals", back_populates="chemicals") 

    def __init__(self, date, use_date, quantity, unit, user_id, farm_id, chemical_id):
        self.date = date
        self.use_date = use_date
        self.quantity = quantity
        self.unit = unit
        self.user_id = user_id
        self.farm_id = farm_id
        self.chemical_id = chemical_id


# สารเคมีทั้งหมดในระบบ
class AllChemicals(db.Model):
    __tablename__ = 'allchemicals'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), unique=True, nullable=False)
    image_path = db.Column(db.String(255), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # เชื่อมกับ user (อาจเป็น null ได้)

    chemicals = db.relationship("Chemical", back_populates="chemical")

    def __init__(self, name, image_filename, user_id):
        self.name = name
        self.image_path = f"img/chemicals/{image_filename}"
        
#ประวัติการให้คำแนะนำ
class AdviceHistory(db.Model):
    __tablename__ = 'advice_history'
    id = db.Column(db.Integer, primary_key=True)
    image_id = db.Column(db.Integer, db.ForeignKey('predict_image.id'), nullable=False)
    advice = db.Column(db.Text, nullable=False)
    advice_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # กำหนดความสัมพันธ์ไปยัง PredictImage
    predict_image = relationship('PredictImage', backref='advice_histories')

    def __repr__(self):
        return f"<AdviceHistory {self.id}>"    
        self.user_id = user_id
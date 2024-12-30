from app import db
import bcrypt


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
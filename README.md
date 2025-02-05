- env\Scripts\activate
- pip install flask
- pip install torch torchvision torchaudio
- pip install ultralytics
- pip install onnx onnxruntime torchvision Pillow Flask

#ควรสร้าง requirements.txt ก่อนจะ push ทุกครั้ง
- pip freeze > requirements.txt
- pip install -r requirements.txt
  
#Query ข้อมูลโรคลง DB ใช้ไฟล์ diseasedata.py
- py diseasedata.py

#เพิ่ม Attribute ใน User เพื่อบันทึกที่อยู่ User
ALTER TABLE users
ADD COLUMN details VARCHAR(255) DEFAULT NULL,
ADD COLUMN city VARCHAR(255) DEFAULT NULL,
ADD COLUMN state VARCHAR(255) DEFAULT NULL,
ADD COLUMN zip CHAR(5) DEFAULT NULL;
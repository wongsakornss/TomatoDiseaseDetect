from flask import Flask, render_template, request, jsonify
import torch
from torchvision import transforms
from PIL import Image
import ultralytics

app = Flask(__name__)

def load_model(model_path):
    model = torch.load(model_path)
    return model

# Preprocessing ฟังก์ชัน
def preprocess_image(image_path):
    transform = transforms.Compose([
        transforms.Resize((224, 224)),  # ขนาดภาพที่โมเดลต้องการ
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    image = Image.open(image_path).convert('RGB')
    return transform(image).unsqueeze(0)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    image_path = f"temp/{file.filename}"
    file.save(image_path)

    # เตรียมภาพ
    input_tensor = preprocess_image(image_path)

    # ทำนาย
    with torch.no_grad():
        outputs = model(input_tensor)
        _, predicted_class = outputs.max(1) #  หา class ที่มีค่า accuracy สูงสุด
    
    return jsonify({'predicted_class': int(predicted_class.item())})


# โหลดโมเดล
model_path = 'Model/Yolov8.pt'
model = load_model(model_path)

if __name__ == '__main__':
    app.run()

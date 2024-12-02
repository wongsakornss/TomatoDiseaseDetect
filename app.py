from flask import Flask, request, render_template
import torch
from torchvision import transforms
from PIL import Image
import os

app = Flask(__name__)

# โหลดโมเดล
checkpoint = torch.load('static/models/best.pt', weights_only=False)
model = checkpoint['model']
model.eval() 

# Image preprocessing func
def preprocess_image(image_path):
    image = Image.open(image_path)
    preprocess = transforms.Compose([
        transforms.Resize((224, 224)),  # Resize
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    image = preprocess(image)
    image = image.unsqueeze(0)  # Dimension
    return image

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/result', methods=['POST'])
def result():
    if 'file' not in request.files:
        return "No file", 400
    file = request.files['file']
    if file.filename == '':
        return "No selected file", 400
    
    # Save uploaded image temporarily
    image_path = os.path.join('/temp', file.filename)
    file.save(image_path)

    # Preprocess image and make a prediction
    image_tensor = preprocess_image(image_path)

    image_tensor = image_tensor.half()  # Convert to HalfTensor

    with torch.no_grad():
        output = model(image_tensor)
        _, predicted = torch.max(output, 1)
    
    # Class names
    class_names = ['Bacterial_spot', 'Early_blight', 'Late_blight', 'Leaf_Mold', 'Septoria_leaf_spot', 'Spider_mites Spider_mites', 'Target_Spot', 'Tomato_Yellow_Leaf_Curl_Virus', 'Tomato_mosaic_virus', 'healthy', 'powdery_mildew']

    predicted_class = class_names[predicted.item()]
    
    print("Model output:", output)
    print("Model class:", predicted_class)
    # Optionally, remove the uploaded image after processing
    os.remove(image_path)

    return render_template('result.html', prediction=predicted_class)

if __name__ == '__main__':
    app.run(debug=True)
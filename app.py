import os
import numpy as np
import tensorflow as tf
from PIL import Image
from flask import Flask, render_template, request, url_for
from tensorflow.keras.preprocessing.image import load_img, img_to_array
from werkzeug.utils import secure_filename

app = Flask(__name__)

BASE_PATH = os.getcwd()

# Directory to save uploaded images
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure the upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Load the model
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
    
    # Save the file to the upload folder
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

if __name__ == "__main__":
    app.run()
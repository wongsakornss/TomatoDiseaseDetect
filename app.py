import os
import numpy as np
import tensorflow as tf
from flask import Flask, render_template, request
from tensorflow.keras.preprocessing.image import load_img, img_to_array

app = Flask(__name__)

BASE_PATH = os.getcwd()
UPLOAD_PATH = os.path.join(BASE_PATH, 'static/temp')

# Load the model
model = tf.keras.models.load_model('./static/models/mobilenetv2_model.h5')

@app.route('/result', methods=['POST'])
def result():
    # Get uploaded file
    upload_file = request.files['image_name']
    filename = upload_file.filename
    path_save = os.path.join(UPLOAD_PATH, filename)
    upload_file.save(path_save)

    # Read image
    image = load_img(path_save, target_size=(224, 224))  # Resize Image
    image_arr = img_to_array(image) / 255.0  # Normalize
    image_arr = image_arr.reshape(1, 224, 224, 3)  # Reshape model input

    # Make predictions
    predictions = model.predict(image_arr)
    predicted_class = np.argmax(predictions, axis=1)  # Get Highest accuracy index

    # Class labels
    class_labels = ['Bacterial Spot', 'Early Blight', 'Late Blight', 'Leaf Mold', 'Septoria Leaf Spot', 
                    'Spider Mites', 'Target Spot', 'Tomato Yellow Leaf Curl Virus', 'Tomato Mosaic Virus', 
                    'Healthy', 'Powdery Mildew']
    predicted_label = class_labels[predicted_class[0]]

    print(class_labels)
    print(predicted_label)

    return render_template('result.html', prediction=predicted_label)

@app.route('/', methods=['GET'])
def application():
    return render_template('index.html')

if __name__ == "__main__":
    app.run()
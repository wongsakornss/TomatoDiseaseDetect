<?php
if ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_FILES['image'])) {
    $imagePath = $_FILES['image']['tmp_name'];
    $apiUrl = 'http://127.0.0.1:5000/predict';

    // ส่งภาพไปที่ API
    $curl = curl_init();
    $postData = ['file' => new CURLFile($imagePath)];

    curl_setopt_array($curl, [
        CURLOPT_URL => $apiUrl,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => $postData,
    ]);

    $response = curl_exec($curl);
    curl_close($curl);

    $result = json_decode($response, true);
    echo 'Predicted Class: ' . $result['predicted_class'];
} else {
    echo "กรุณาเลือกรูปภาพใบมะเขือเทศ.";
}
?>

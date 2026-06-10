import os
import io
import json
import base64
import pytest
from flask import url_for

def test_home_page(client):
    """Test that the homepage renders successfully with correct title."""
    response = client.get('/')
    assert response.status_code == 200
    html_content = response.data.decode('utf-8')
    assert 'PPE Detection & Safety Compliance Monitor' in html_content
    assert 'Chế độ kiểm thử' in html_content
    assert 'Thống kê Nhận dạng' in html_content

def test_predict_no_data(client):
    """Test that predicting with no image returns 400 Bad Request."""
    response = client.post('/predict')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data
    assert 'No image data provided' in data['error']

def test_predict_invalid_file(client):
    """Test that predicting with non-image file formats returns 400."""
    data = {
        'file': (io.BytesIO(b'not an image file content'), 'test.txt')
    }
    response = client.post('/predict', data=data, content_type='multipart/form-data')
    assert response.status_code == 400
    res_data = json.loads(response.data)
    assert 'error' in res_data
    assert 'Invalid image format' in res_data['error']

def test_predict_valid_file(client, sample_image_path):
    """Test predicting with a valid image file returns correct prediction data."""
    assert os.path.exists(sample_image_path), "Sample image must exist for integration tests"
    
    with open(sample_image_path, 'rb') as f:
        img_bytes = f.read()
        
    data = {
        'file': (io.BytesIO(img_bytes), 'sample_construction.jpg'),
        'conf': '0.25'
    }
    
    response = client.post('/predict', data=data, content_type='multipart/form-data')
    assert response.status_code == 200
    
    res_data = json.loads(response.data)
    assert res_data['success'] is True
    assert 'image' in res_data
    assert res_data['image'].startswith('data:image/jpeg;base64,')
    assert 'detections' in res_data
    assert 'counts' in res_data
    assert 'safety_status' in res_data
    assert 'violations' in res_data

def test_predict_base64_json(client, sample_image_path):
    """Test predicting by sending base64 JSON payload returns correct prediction data."""
    with open(sample_image_path, 'rb') as f:
        img_bytes = f.read()
    encoded = base64.b64encode(img_bytes).decode('utf-8')
    
    payload = {
        'image': f"data:image/jpeg;base64,{encoded}",
        'conf': 0.25
    }
    
    response = client.post(
        '/predict',
        data=json.dumps(payload),
        content_type='application/json'
    )
    assert response.status_code == 200
    
    res_data = json.loads(response.data)
    assert res_data['success'] is True
    assert 'image' in res_data
    assert 'counts' in res_data
    assert 'safety_status' in res_data

def test_video_feed_headers(client):
    """Test that the webcam stream endpoint returns appropriate multipart headers."""
    # We do a GET request and inspect the headers. Since it is an infinite stream,
    # we don't read the whole body to prevent blocking the test indefinitely.
    response = client.get('/video_feed?conf=0.25')
    assert response.status_code == 200
    assert response.headers['Content-Type'].startswith('multipart/x-mixed-replace; boundary=frame')

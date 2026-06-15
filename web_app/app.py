import os
import sys
import cv2
import numpy as np
import base64
from flask import Flask, render_template, request, jsonify, Response
from ultralytics import YOLO
from PIL import Image
import io

app = Flask(__name__)

# Determine project root and paths relatively for portability
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

# Add workspace path to system path if needed
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

# Load YOLO11n PPE model
MODEL_PATH = os.path.join(PROJECT_ROOT, "results", "OUTPUT", "weights", "best.pt")
print(f"Loading YOLO11n PPE model from {MODEL_PATH}...")
if not os.path.exists(MODEL_PATH):
    print(f"ERROR: Model weights not found at {MODEL_PATH}")
    # Fallback to check other paths relative to PROJECT_ROOT
    fallback_paths = [
        os.path.join(PROJECT_ROOT, "results", "runs", "detect", "ppe_phase2", "weights", "best.pt"),
        os.path.join(PROJECT_ROOT, "results", "runs", "detect", "ppe_phase1", "weights", "best.pt")
    ]
    for p in fallback_paths:
        if os.path.exists(p):
            MODEL_PATH = p
            print(f"Using fallback model: {MODEL_PATH}")
            break

try:
    model = YOLO(MODEL_PATH)
    print("Model loaded successfully!")
except Exception as e:
    print(f"Failed to load model: {e}")
    sys.exit(1)

# Mapping colors for classes to display in frontend if needed
# Hardhat, Mask, NO-Hardhat, NO-Mask, NO-Safety Vest, Person, Safety Cone, Safety Vest, machinery, vehicle
CLASS_COLORS = {
    "Hardhat": "#10b981",       # Emerald Green
    "Mask": "#10b981",          # Emerald Green
    "NO-Hardhat": "#ef4444",     # Red (Violation)
    "NO-Mask": "#ef4444",        # Red (Violation)
    "NO-Safety Vest": "#ef4444", # Red (Violation)
    "Person": "#3b82f6",         # Blue
    "Safety Cone": "#f97316",    # Orange
    "Safety Vest": "#10b981",    # Emerald Green
    "machinery": "#eab308",      # Yellow
    "vehicle": "#a855f7"         # Purple
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    try:
        # Check if file is uploaded or base64 data is sent
        if 'file' in request.files:
            file = request.files['file']
            img_bytes = file.read()
            nparr = np.frombuffer(img_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        elif request.is_json and request.json and 'image' in request.json:
            # Base64 string
            img_data = request.json['image']
            if ',' in img_data:
                img_data = img_data.split(',')[1]
            img_bytes = base64.b64decode(img_data)
            nparr = np.frombuffer(img_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        else:
            return jsonify({'error': 'No image data provided'}), 400

        if img is None:
            return jsonify({'error': 'Invalid image format'}), 400

        # Run inference
        conf_threshold = 0.25
        if 'conf' in request.form:
            try:
                conf_threshold = float(request.form['conf'])
            except ValueError:
                pass
        elif request.is_json and request.json and 'conf' in request.json:
            try:
                conf_threshold = float(request.json['conf'])
            except ValueError:
                pass
        
        results = model.predict(source=img, conf=conf_threshold, save=False, verbose=False)
        result = results[0]

        # Process detections
        detections = []
        counts = {}
        
        # Get annotated image
        annotated_img = result.plot(line_width=1, font_size=6)
        _, buffer = cv2.imencode('.jpg', annotated_img)
        encoded_image = base64.b64encode(buffer).decode('utf-8')

        if result.boxes:
            for box in result.boxes:
                cls_id = int(box.cls[0])
                cls_name = result.names[cls_id]
                conf = float(box.conf[0])
                xyxy = box.xyxy[0].cpu().numpy().tolist()
                
                counts[cls_name] = counts.get(cls_name, 0) + 1
                detections.append({
                    'class': cls_name,
                    'confidence': conf,
                    'bbox': xyxy,
                    'color': CLASS_COLORS.get(cls_name, "#ffffff")
                })

        # Check safety status
        violations = []
        if 'NO-Hardhat' in counts:
            violations.append(f"Thiếu Mũ Bảo Hộ ({counts['NO-Hardhat']} trường hợp)")
        if 'NO-Safety Vest' in counts:
            violations.append(f"Thiếu Áo Phản Quang ({counts['NO-Safety Vest']} trường hợp)")
        if 'NO-Mask' in counts:
            violations.append(f"Thiếu Khẩu Trang ({counts['NO-Mask']} trường hợp)")

        safety_status = "compliant" if not violations else "violation"

        return jsonify({
            'success': True,
            'image': f"data:image/jpeg;base64,{encoded_image}",
            'detections': detections,
            'counts': counts,
            'safety_status': safety_status,
            'violations': violations
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


# Backend Webcam MJPEG Stream Generator
def gen_frames(conf_val=0.25):
    camera = None
    try:
        # 0 is usually the default built-in webcam
        camera = cv2.VideoCapture(0, cv2.CAP_DSHOW) # CAP_DSHOW for faster startup on Windows
        if not camera.isOpened():
            camera = cv2.VideoCapture(0)
            
        while True:
            success, frame = camera.read()
            if not success:
                break
            
            # Predict frame
            results = model.predict(source=frame, conf=conf_val, verbose=False)
            annotated_frame = results[0].plot(line_width=1, font_size=6)
            
            # Encode frame to JPEG
            ret, buffer = cv2.imencode('.jpg', annotated_frame)
            frame_bytes = buffer.tobytes()
            
            # Yield as MJPEG stream frame
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    except Exception as e:
        print(f"Error in webcam stream: {e}")
    finally:
        if camera is not None:
            camera.release()
            print("Webcam released.")

@app.route('/video_feed')
def video_feed():
    conf = float(request.args.get('conf', 0.25))
    return Response(gen_frames(conf), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # Run the application locally
    print("Starting Flask web server on http://127.0.0.1:5000/")
    app.run(host='127.0.0.1', port=5000, debug=False)

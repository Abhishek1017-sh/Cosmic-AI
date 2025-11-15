from flask import Flask, request, jsonify
from flask_cors import CORS
import cv2
import numpy as np
import base64
import traceback
from ultralytics import YOLO

app = Flask(__name__)
CORS(app)

# Global variable for YOLOv8
model = None
yolo_available = False

def load_yolo():
    global model, yolo_available
    try:
        if model is None:
            print("✅ Loading YOLOv8 model...")
            model = YOLO("yolov8s.pt")  # small model (better accuracy)
            yolo_available = True
            print("✅ YOLOv8 model loaded successfully!")
        return True
    except Exception as e:
        print(f"❌ Error loading YOLOv8: {e}")
        traceback.print_exc()
        yolo_available = False
        return False

def draw_detections(img, detections):
    """Draw bounding boxes and labels on image"""
    for obj in detections:
        x = obj['box']['x']
        y = obj['box']['y']
        w = obj['box']['width']
        h = obj['box']['height']
        confidence = obj['confidence']
        class_name = obj['class']
        
        # Draw bounding box
        cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
        
        # Prepare label
        label = f"{class_name}: {confidence:.2f}"
        
        # Draw label background
        label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
        cv2.rectangle(img, (x, y - 30), (x + label_size[0], y), (0, 255, 0), -1)
        
        # Draw label text
        cv2.putText(img, label, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    
    return img

def detect_with_yolo(img):
    """Detect objects using YOLOv8"""
    detected_objects = []
    
    try:
        if not yolo_available:
            print("⚠️  YOLOv8 not available")
            return detected_objects
        
        # Preprocess dark images
        print("🔍 Running YOLOv8 detection...")
        processed_img = img.copy()
        
        # Check if image is dark (low brightness)
        brightness = cv2.cvtColor(processed_img, cv2.COLOR_BGR2GRAY).mean()
        if brightness < 100:
            print(f"   📸 Dark image detected (brightness: {brightness:.1f}), applying enhancement...")
            # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
            lab = cv2.cvtColor(processed_img, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            l = clahe.apply(l)
            processed_img = cv2.merge([l, a, b])
            processed_img = cv2.cvtColor(processed_img, cv2.COLOR_LAB2BGR)
        
        results = model(processed_img, conf=0.25, iou=0.45, imgsz=640)
        
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                confidence = float(box.conf[0])
                class_id = int(box.cls[0])
                class_name = result.names[class_id]
                
                detected_objects.append({
                    "class": class_name,
                    "confidence": confidence,
                    "box": {
                        "x": x1,
                        "y": y1,
                        "width": x2 - x1,
                        "height": y2 - y1
                    }
                })
        
        print(f"✅ YOLOv8 detected {len(detected_objects)} objects")
        return detected_objects
    
    except Exception as e:
        print(f"❌ YOLOv8 detection error: {e}")
        traceback.print_exc()
        return detected_objects

@app.route('/health', methods=['GET'])
def health_check():
    status = "YOLOv8 model loaded" if yolo_available else "YOLOv8 not available"
    return jsonify({
        "status": "Backend is running",
        "detection_mode": status,
        "yolo_available": yolo_available
    }), 200

@app.route('/detect', methods=['POST'])
def detect_objects():
    try:
        print("\n📥 Detection request received...")
        
        if 'file' not in request.files:
            print("❌ No file in request")
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            print("❌ Empty filename")
            return jsonify({"error": "No file selected"}), 400
        
        print(f"📄 Processing file: {file.filename}")
        
        # Read and decode image
        img_data = file.read()
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            print("❌ Failed to decode image")
            return jsonify({"error": "Failed to decode image"}), 400
        
        print(f"✅ Image decoded: {img.shape}")
        
        # Load YOLOv8 if not already loaded
        load_yolo()
        
        # Detect objects
        detected_objects = detect_with_yolo(img)
        
        # Draw detections on image
        print("🎨 Drawing detections...")
        annotated_img = draw_detections(img.copy(), detected_objects)
        
        # Encode image to base64
        _, buffer = cv2.imencode('.jpg', annotated_img)
        img_base64 = base64.b64encode(buffer).decode('utf-8')
        
        print(f"✅ Response ready: {len(detected_objects)} objects detected")
        
        return jsonify({
            "objects": detected_objects,
            "success": True,
            "count": len(detected_objects),
            "annotated_image": f"data:image/jpeg;base64,{img_base64}",
            "detection_method": "YOLOv8"
        }), 200
    
    except Exception as e:
        print(f"❌ Error: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    print("\n" + "="*50)
    print("🚀 Starting Flask Backend with YOLOv8")
    print("="*50)
    print("\n📌 YOLOv8 will auto-download on first run")
    print("   No manual setup required!")
    print("="*50 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)

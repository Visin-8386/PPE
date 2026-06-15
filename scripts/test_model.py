import os
import sys
import argparse
from ultralytics import YOLO
import cv2

def main():
    parser = argparse.ArgumentParser(description="Test trained YOLO11n PPE model on a single image.")
    parser.add_argument("--image", type=str, help="Path to the test image.")
    parser.add_argument("--conf", type=float, default=0.25, help="Confidence threshold.")
    
    # Use relative paths for portability - Adjusted for scripts/ folder
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    default_weights = os.path.join(base_dir, "results", "OUTPUT", "weights", "best.pt")
    default_output = os.path.join(base_dir, "results", "predictions", "test_result.jpg")

    parser.add_argument("--weights", type=str, default=default_weights, help="Path to model weights.")
    parser.add_argument("--output", type=str, default=default_output, help="Path to save output annotated image.")
    args = parser.parse_args()

    # If image path is not provided, ask interactively
    image_path = args.image
    if not image_path:
        print("Please enter the path to the test image: ", end="")
        image_path = input().strip()
        # Remove surrounding quotes if user drag-and-dropped the file
        image_path = image_path.strip('"').strip("'")

    if not os.path.exists(image_path):
        print(f"Error: Image file not found at '{image_path}'")
        sys.exit(1)

    if not os.path.exists(args.weights):
        print(f"Error: Model weights not found at '{args.weights}'")
        sys.exit(1)

    print(f"\n--- Loading YOLO11n PPE Model: {args.weights} ---")
    try:
        model = YOLO(args.weights)
    except Exception as e:
        print(f"Error loading model: {e}")
        sys.exit(1)

    print(f"--- Running Inference on: {image_path} ---")
    results = model.predict(source=image_path, conf=args.conf, save=False, verbose=False)
    result = results[0]

    # Save output annotated image
    output_dir = os.path.dirname(args.output)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        
    annotated_img = result.plot(line_width=1, font_size=6)
    cv2.imwrite(args.output, annotated_img)
    print(f"✓ Saved annotated image to: {args.output}")

    # Print results summary
    print("\n--- Detection Summary ---")
    if not result.boxes or len(result.boxes) == 0:
        print("No objects detected.")
    else:
        print(f"Total objects detected: {len(result.boxes)}")
        class_names = result.names
        
        # Count classes
        counts = {}
        for box in result.boxes:
            cls_id = int(box.cls[0])
            cls_name = class_names[cls_id]
            conf = float(box.conf[0])
            counts[cls_name] = counts.get(cls_name, 0) + 1
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            print(f"  - [{cls_name}]: conf={conf:.2f}, bbox=[{int(x1)}, {int(y1)}, {int(x2)}, {int(y2)}]")
            
        print("\nClass Counts Summary:")
        for cls_name, count in counts.items():
            print(f"  * {cls_name}: {count}")

        # Check for safety violations
        violations = []
        if 'NO-Hardhat' in counts:
            violations.append(f"Missing Hardhat ({counts['NO-Hardhat']} cases)")
        if 'NO-Safety Vest' in counts:
            violations.append(f"Missing Safety Vest ({counts['NO-Safety Vest']} cases)")
        if 'NO-Mask' in counts:
            violations.append(f"Missing Mask ({counts['NO-Mask']} cases)")

        print("\nSafety Assessment:")
        if violations:
            print("  ⚠ WARNING: SAFETY VIOLATION(S) DETECTED!")
            for v in violations:
                print(f"    - {v}")
        else:
            print("  ✓ Safety Compliance: All detected workers are fully equipped.")

if __name__ == "__main__":
    main()

# Personal Protective Equipment (PPE) Detection & Compliance System

This project is a deep learning-based system designed to detect Personal Protective Equipment (PPE) in construction and industrial environments. It uses the YOLO11 model to identify compliance with safety regulations (hard hats, masks, safety vests, etc.).

## 🚀 Key Features

- **Fine-tuned YOLO11 Model**: High-performance detection of 10 safety-related classes.
- **Web Interface**: A user-friendly Flask application for real-time image analysis.
- **TTA & WBF Support**: Optimized inference using Test-Time Augmentation and Weighted Boxes Fusion.
- **Comprehensive Testing**: Robust test suite using `pytest`.
- **Export Ready**: Model available in both PyTorch (`.pt`) and ONNX formats.

## 📂 Project Structure

- `web_app/`: Flask web application for inference.
- `results/`: Contains training logs, weights (best.pt), and performance metrics.
- `tests/`: Automated unit and integration tests.
- `safe_wbf_tta_helper.py`: Helper script for advanced inference techniques.
- `test_model.py`: CLI script for testing the model on a single image.

## 🛠️ Installation

1. Clone the repository:
   ```bash
   git clone <repository_url>
   cd PPE
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## 💻 Usage

### Running the Web Application
```bash
python web_app/app.py
```
Open `http://localhost:5000` in your browser.

### Testing the Model (CLI)
```bash
python test_model.py --image path/to/your/image.jpg
```

### Running Tests
```bash
pytest
```

## 📊 Model Performance

Details about training phases and hyper-parameters can be found in `training_outputs_note.md`.
The model was trained in two phases:
- **Phase 1**: Initial training (75 epochs) with specific augmentations.
- **Phase 2**: Fine-tuning (25 epochs) at higher resolution and adjusted loss gains.

## 📜 License
MIT

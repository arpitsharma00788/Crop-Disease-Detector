# Crop Disease Detector

Deep learning web application that detects plant leaf diseases from a photo and gives
treatment advice in English and Hindi.

## Features
- MobileNetV2 transfer learning, weighted ensemble of two models (96.05% validation accuracy)
- Grad-CAM heatmap, leaf check (rejects non-leaf photos), low confidence warning
- Sign up / login (hashed passwords, token expiry, login lock), account page
- History with notes, feedback, reminders, CSV export and PDF report
- Dashboard, disease library, admin panel, dark mode, Hindi/English, read aloud, WhatsApp share

## Setup
```
pip install -r requirements.txt
python -m uvicorn main:app
```
Open http://127.0.0.1:8000 in the browser. The first user who signs up becomes the admin.

## Tests
```
python -m pytest tests -q
```

## Project structure
- `train_model.py`, `finetune_model.py` - model training
- `evaluate_model.py`, `evaluate_weights.py`, `build_ood.py` - evaluation and leaf check
- `main.py` - FastAPI backend, `disease_info.py` - disease information
- `frontend/index.html` - website
- `tests/test_api.py` - automatic tests
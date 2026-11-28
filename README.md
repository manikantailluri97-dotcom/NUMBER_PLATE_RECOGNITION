# AUTO VISION ANPR

**Smart Detection. Accurate Recognition. Intelligent Mobility.**

An AI-powered Indian Automatic Number Plate Recognition (ANPR) web platform built with **Streamlit**, **Ultralytics YOLO**, **OpenCV**, **EasyOCR**, **SQLite**, **Pandas**, and **Altair**.

## Project Structure

```text
ANPR_Project/
├── .streamlit/
│   └── config.toml          # Dark automotive theme & upload config
├── models/
│   ├── README.md
│   └── best.pt              # Place your trained YOLO weights here
├── ui/
│   ├── __init__.py
│   ├── home.py              # Hero landing page & platform overview
│   ├── dashboard.py         # KPI metrics & Altair analytics charts
│   ├── recognize.py         # YOLO + EasyOCR inference & manual correction
│   ├── history.py           # SQLite audit history, image viewer & CSV/XLSX export
│   ├── vehicles.py          # Vehicle registry CRUD with duplicate protection
│   └── about.py             # Architecture, objectives & roadmap
├── tests/
│   └── test_anpr.py         # Automated verification suite
├── app.py                   # Main Streamlit entry point & sidebar navigation
├── detector.py              # YOLO plate detection & single/double-line EasyOCR
├── database.py              # SQLite persistence for detections & vehicles
├── indian_plates.py         # Indian State/UT/RTO parser & strict validator
├── exporter.py              # CSV & zero-dependency OpenXML (.xlsx) exporter
├── styles.py                # Glassmorphism CSS & automotive AI SVG visuals
└── requirements.txt
```

## Setup & Running

**Download the trained YOLO model:** [best.pt – Google Drive](https://drive.google.com/file/d/1zSddDwjsqYBOBAhB_1QA7YRDMi9-g-Zi/view?usp=sharing)

1. Place your trained YOLO model weights at `ANPR_Project/models/best.pt` (or upload `best.pt` directly inside the **Number Plate Recognition** page).
2. Run the Streamlit application from inside `ANPR_Project/`:

```bash
cd ANPR_Project
streamlit run app.py
```


## 🌐 Live Demo

Try the application here:
https://numberplaterecognition-rgld8pqxbzs4earcjeshlt.streamlit.app/


**Note:** For better recognition accuracy, upload a clear, high-resolution vehicle image with the number plate fully visible. Adjust the confidence threshold as needed to improve detection results.

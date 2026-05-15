Mental Health Chatbot - Basic Offline Version
============================================

This package contains a simple offline mental-health chatbot:
- Backend: Python + Flask (no external APIs)
- Frontend: React + Vite

Folder structure:
/mnt/data/mental-health-chatbot
├── backend/
│   ├── app.py
│   ├── requirements.txt
│   └── data/training.csv
└── frontend/
    ├── index.html
    ├── package.json
    └── src/

How to run
----------

1) Backend (Python)
-------------------
# from terminal
cd backend
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt

# (Optional) NLTK first-run (only if you plan to use nltk features):
# python -c "import nltk; nltk.download('punkt')"

python app.py

The backend will run on http://127.0.0.1:5000

2) Frontend (React + Vite)
--------------------------
cd frontend
npm install
npm run dev

Open the printed local URL (usually http://localhost:5173)

Notes
-----
- This is a basic starter project. Improve the dataset (backend/data/training.csv) to make responses better.
- No external APIs or keys are required.
- If you get CORS errors, ensure backend is running and flask-cors is installed (it's in requirements.txt).

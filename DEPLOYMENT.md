# Deployment

This project has two deployable apps:

- `backend/`: Flask API
- `frontend/`: React/Vite app

## Backend

Deploy the `backend` folder as a Python web service.

Build command:

```bash
pip install -r requirements.txt
```

Start command:

```bash
gunicorn app:app
```

The app reads the cloud provider's `PORT` environment variable automatically.

Health check URL:

```text
/
```

## Frontend

Deploy the `frontend` folder as a static/Vite app.

Build command:

```bash
npm install && npm run build
```

Output directory:

```text
dist
```

Set this frontend environment variable to your deployed backend URL:

```text
VITE_API_URL=https://mental-health-chatbot-l3sm.onrender.com
```

Then rebuild/redeploy the frontend after setting `VITE_API_URL`.

## Local Deployment-Style Test

Backend:

```powershell
cd "C:\Testing Project\mental-health-chatbot\backend"
.\venv\Scripts\python.exe app.py
```

Frontend:

```powershell
cd "C:\Testing Project\mental-health-chatbot\frontend"
$env:VITE_API_URL="http://127.0.0.1:5000"
npm.cmd run build
npm.cmd run preview
```

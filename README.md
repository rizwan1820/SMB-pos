# SMB POS

FastAPI starter app.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

```powershell
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/` to check the existing root response: `{"message":"API is running"}`. This is a basic API response, not a database or dependency readiness check.

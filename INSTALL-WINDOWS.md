# Capital Bridge — Windows setup

Use the repository root as the working directory. Do not replace or merge only the frontend folder; the frontend and Django backend are intended to run together.

## 1. Install backend dependencies

Open PowerShell in the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup-windows.ps1
```

This creates a Windows-native `.venv`, installs `backend/requirements.txt`, and creates `.env` from `.env.example` if needed. Review `.env` locally; do not share it.

## 2. Install frontend dependencies

```powershell
cd frontend
npm ci
```

## 3. Start the backend

Open a second PowerShell terminal in the repository root:

```powershell
.\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
```

## 4. Start the frontend

In the first terminal:

```powershell
cd frontend
npm run dev
```

Open <http://127.0.0.1:5173>.

## 5. Verify before making changes

From the repository root:

```powershell
.\scripts\verify-windows.ps1
```

This performs frontend and backend checks using isolated test settings. It does not connect to or migrate Neon. Read `docs/NEON_SETUP.md` before configuring a shared database.

@echo off
rem Installe (la premiere fois) puis lance l application de pronostics.
cd /d "%~dp0"
if not exist .venv (
  echo Premiere installation, cela prend quelques minutes...
  python -m venv .venv || (echo Python est introuvable : installez-le depuis python.org en cochant "Add to PATH" & pause & exit /b 1)
  .venv\Scripts\pip install -q -r requirements.txt
)
if not exist .env copy .env.exemple .env
.venv\Scripts\streamlit run app\app.py
pause

#!/usr/bin/env bash
# Installe (la première fois) puis lance l'application de pronostics.
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "Première installation, cela prend quelques minutes..."
  python3 -m venv .venv || { echo "Python 3 est introuvable : installez-le depuis python.org"; exit 1; }
  .venv/bin/pip install -q -r requirements.txt
fi
[ -f .env ] || cp .env.exemple .env
.venv/bin/streamlit run app/app.py

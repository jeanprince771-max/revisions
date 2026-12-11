#!/bin/bash
# Lance Speak Up sur http://localhost:8765 (le micro y fonctionne dans Chrome).
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null; then echo "python3 est introuvable : installe-le depuis python.org"; read -r; exit 1; fi
(sleep 1; open "http://localhost:8765/index.html") &
echo "Speak Up tourne sur http://localhost:8765 — laisse cette fenêtre ouverte, ferme-la pour arrêter."
python3 -m http.server 8765 --bind 127.0.0.1

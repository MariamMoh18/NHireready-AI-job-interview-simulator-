# Interview Simulator Backend (Flask)

## Phase-1 setup (text interview)

For the text-only interview integration, use `requirements-phase1.txt`. It
installs just the Flask + LangGraph/OpenAI stack the current text routes need —
it does NOT pull `torch`, `tensorflow`, `deepface`, `mediapipe`, or
`faster-whisper` (those are only for the deferred phase-2 media pipeline).
A valid `OPENAI_API_KEY` must be set in `.env`. Optionally set `JWT_ACCESS_MINUTES`
in `.env` to control access-token lifetime (default `60`); the app auto-redirects
to login on 401, so a short value is fine — for long dev sessions use e.g.
`JWT_ACCESS_MINUTES=10080` (7 days).

```bash
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python.exe -m pip install --upgrade pip
pip install -r requirements-phase1.txt

flask db upgrade      # create the database schema
python manage.py      # seed job positions (needed for /api/jobs + position_id)
python run.py         # serve at http://localhost:5000
```

## Full setup / phase-2 media pipeline (Windows)

The full `requirements.txt` adds the heavy CV/ML deps (torch, tensorflow,
deepface, mediapipe, faster-whisper) used by the deferred video/audio pipeline.

```bash
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python.exe -m pip install --upgrade pip
pip install --use-deprecated=legacy-resolver -r requirements.txt


updating database/////

flask db init
flask db migrate -m "initial migration"
flask db upgrade
////when a conflict happens////
flask db downgrade base
flask db stamp head
flask db migrate -m "clean schema"
flask db upgrade


unit testing
$env:PYTHONPATH="C:\projects"
pytest tests/test_auth.py -v

npx repomix --ignore "**/venv/**,**/node_modules/**,**/.git/**,**/models/**,**/*.onnx,**/*.pth,**/__pycache__/**"


github commands
git add -i
git restore 


```

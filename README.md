# Walimu Edge — v0.1.0

An offline-first STEM learning prototype. Next.js + TypeScript frontend; FastAPI backend; Ollama local generation; BM25 retrieval over a local JSON curriculum-shaped library. The optional Sunbird translation route is separate and is never called automatically by the tutor.

## First run (Windows PowerShell)

Install Node.js 22 LTS or another supported version, Python 3.12/3.13, Git and Ollama. The first setup requires internet for dependencies and model files; afterwards the tutor, library and lab run on localhost. Use three terminal tabs. Run commands from the repository root unless stated otherwise.

### 1. AI model

```powershell
ollama pull qwen3:1.7b
ollama run qwen3:1.7b
```

Ask it a question, then type `/bye`. Keep Ollama running in the background (on Windows the installed app normally starts its server). If the API is not running, start `ollama serve` in a separate terminal. For a stricter offline setup, set `OLLAMA_NO_CLOUD=1` in the environment of the Ollama server and restart it, and physically disable networking for the demo.

The default model is 1.7B for low RAM. To test a stronger model, `ollama pull qwen3:4b-instruct`, then set `$env:WALIMU_MODEL = 'qwen3:4b-instruct'` in the backend terminal before launching the backend. Benchmark both; no speed or RAM guarantee is made.

### 2. Backend terminal

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Use `py -3.12` instead if that is installed. No venv activation is required. Open http://127.0.0.1:8000 for a minimal local diagnostic UI. `/health` shows whether the selected local model is installed and reachable. Model readiness is not an internet connectivity test.

### 3. Frontend terminal (from repository root)

```powershell
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:3000. The frontend proxies `/api/*` to the local backend. No remote fonts, images, analytics, external JS or CDN dependencies are used by the app. For the actual demo, stop the dev server and use `npm run build` followed by `npm start`. Commit the generated `package-lock.json` after first install; switch CI to `npm ci` once the lockfile is committed.

### 4. Optional Luganda translation

Visit https://api.sunbird.ai/ and obtain an API token from your own account. Do not paste tokens in chat or commit them. Set it in the **backend terminal** before launching uvicorn (if already running, stop and restart):

```powershell
$secret = Read-Host 'Sunbird API token' -AsSecureString
$env:SUNBIRD_API_TOKEN = [System.Net.NetworkCredential]::new('', $secret).Password
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The button translates a generated English answer using the connected Sunbird service only after explicit confirmation. Do not send student identifiers, personal or sensitive data. The API token stays in the backend environment. No automatic cloud fallback exists. The optional translation is not fully offline; prepare locally reviewed bilingual notes or integrate an offline Luganda model next. API contract: https://api.sunbird.ai/openapi.json and https://api.sunbird.ai/tutorial. The live endpoint requires credentials and has not been tested here.

## API contracts

- `GET /health`: model readiness and local-only configuration.
- `GET /lessons`: local notes with subject, level, topic, source and review status.
- `POST /ask`: `{"subject":"Physics","level":"S1","mode":"teach","question":"Why does a ship float?"}`. Returns answer, retrieved notes, model name and elapsed time/tokens per second. HTTP 503 if the local model cannot generate; 429 if busy; no_match if retrieval has no result. No canned generated answers.
- `POST /tools/density`: `{"mass_g":200,"volume_cm3":100}`; returns 2 g/cm³ (2000 kg/m³) from deterministic calculation.
- `POST /translate`: `{"text":"Hello","consent":true}`; optional cloud operation only.

## Curriculum: important limitation

The four bundled notes are original draft learning notes, NOT official NCDC excerpts, and are not yet mapped to verified NCDC outcomes. The curriculum team should consult the official NCDC subject syllabi (https://ncdc.go.ug/), then add original or licensed instructional notes, learning outcome references, page numbers, rights information and teacher review. Do not copy or redistribute protected textbooks or syllabus text without permission. Keep private material out of Git. Build a 20-question benchmark with teacher-verified expected answers and source IDs. The current retriever is BM25 lexical retrieval, not vector/semantic retrieval; it is chosen as an efficient low-memory baseline. Next step: evaluate against a local embedding model, optionally use hybrid retrieval.

## Team branches and ownership

One repository, one stable `main`. After the lead creates the private empty repo and pushes this starter, each teammate clones it. Create feature branches:

- `feat/frontend`: interface, accessibility, rendering and navigation (`frontend/`)
- `feat/rag`: curriculum mapping, data and retrieval (`backend/data/`, `backend/app/retrieval.py`)
- `feat/local-ai`: inference, prompts and evaluation (`backend/app/main.py`)
- `feat/luganda`: language adapter and offline strategy (`backend/app/language.py`)
- `feat/stem-lab`: additional deterministic STEM tools and lab UI (coordinate files with frontend and backend owners)

Do not let everyone rewrite `page.tsx` or `main.py` concurrently. Split UI into components and backend into routers before overlapping changes. Agree on the API contracts above. Merge small reviewed PRs with green CI; one integrator owns release/demo. No model binaries, API keys, node_modules, private learner data or copyrighted notes in Git.

```powershell
git switch main
git pull
git switch -c feat/rag
# make and test changes
git add .
git commit -m "feat: add reviewed STEM learning notes"
git push -u origin feat/rag
```

## 24-hour acceptance gates

1. Local model runs on the target 8 GB laptop; record cold and warm response times, tokens/sec and peak process/system RAM. Confirm Ollama model is local, not a cloud tag.
2. Add and review at least 10–20 curriculum-mapped passages for two selected topics; test retrieval and refusal for unsupported topics.
3. Ask at least 10 novel STEM questions without internet, with correct source IDs and teacher-checked answers. Test all three tutor modes.
4. Demonstrate density lab; add one more experiment only after the end-to-end demo works.
5. Verify connected Sunbird translation, then test with Wi-Fi disconnected: core tutor must work and connected translation must fail clearly; show only human-reviewed offline Luganda material if available.
6. Run backend tests and frontend production build, disconnect Wi-Fi/Ethernet, reopen local URL, and rerun demo. Record actual measured metrics, never invented ones.

## Known gaps in this starter

No multi-turn chat/history, semantic embeddings, teacher-reviewed NCDC mapping, offline open-ended Luganda generation, robust child-safety system, authentication, persistent progress, or hardware integration yet. The tutor modes are prompt-based, not validated pedagogical logic. The local health check only detects model presence. Generated answers and source relevance need independent evaluation. Backend unit/API tests pass with mocked generation and translation; real Ollama and Sunbird integration and Next.js build are not verified in the authoring environment. The fallback diagnostic page is real and does not fabricate answers. This is a single-user loopback prototype, not a production school deployment.

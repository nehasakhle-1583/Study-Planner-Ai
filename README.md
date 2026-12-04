# AI Study Planner
Local Qwen AI planner with Flask, Supabase, HTML/CSS/JS.

## Windows setup
Install Python, Ollama and Git. Open this folder in VS Code.
```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama list # reuse existing qwen2.5:1.5b model
Copy-Item .env.example .env
```
Fill .env with your authorized Supabase URL and publishable key. Enable anonymous sign-ins and execute schema.sql in SQL Editor. Existing unrelated tables are untouched. Use the base project URL (no /rest/v1); common API suffixes are normalized automatically. Run `python database.py` to test guest authentication and table reads (creates a test guest). Run `python ai_generator.py` to test seven days of AI generation. Start Ollama, then `python app.py`. Open http://127.0.0.1:5003.

## API testing
GET /api/ai-status; POST /api/guest with empty JSON object; use returned token as Bearer token for POST /api/generate (body below), GET /api/history, GET /api/saved, GET /api/tracking.
```json
{
  "settings": {
    "name": "Python",
    "syllabus": "Loops",
    "date": "2027-01-20",
    "hours": 2,
    "days": 7
  }
}
```
Do not share tokens or .env. Verify generated records in Supabase. Guest history is tied to browser storage; clearing it can lose access. If session expires reload page. AI output is advisory; verify dates, practice questions and study hours manually. Progress is a manual completion log. Regeneration requests different titles but cannot guarantee uniqueness. One AI call per day; 15/30-day plans may take several minutes or longer. Start with seven days. The exam date must be at least the selected duration in the future. No live AI or database test performed in packaging environment.

## GitHub
Check git status and ensure .env is ignored. Commit and push to your authorized repository; do not force push existing history.

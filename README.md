# AI-First CRM HCP Module - LogInteractionScreen

This repository contains  implementation for an AI-first CRM concept focused on Healthcare Professional (HCP) interactions for life-science field teams.

It provides:
- **Dual logging UX**: structured form + conversational chat
- **Frontend**: React + Redux
- **Backend**: FastAPI + LangGraph
- **LLM**: Groq (`gemma2-9b-it`, optional `llama-3.3-70b-versatile`)
- **Database**: SQL via SQLAlchemy (SQLite by default, Postgres/MySQL ready via `DATABASE_URL`)
- **Font**: Google Inter

---

## 1) Architecture Overview

### Frontend (`/frontend`)
- React single-screen module: `LogInteractionScreen`
- Redux Toolkit store for:
  - UI mode (`form` vs `chat`)
  - interaction submissions
  - chat message state
  - loading/error handling

### Backend (`/backend`)
- FastAPI endpoints:
  - `POST /api/interactions/form` - structured logging
  - `POST /api/interactions/chat` - conversational logging via LangGraph
  - `PATCH /api/interactions/edit` - edit existing interaction
  - `GET /api/interactions` - list recent interactions
- SQLAlchemy model stores:
  - HCP/rep IDs, type, channel, notes, summary, entities, next action, status

### LangGraph Agent Role
The LangGraph agent orchestrates how interaction inputs are interpreted and acted on:
1. **Intent classification** from user message
2. **Tool execution** for CRM workflows
3. **Response composition** for a field-rep-friendly assistant output

This is implemented as a graph with nodes:
- `decide_intent -> run_tool -> compose_response -> END`

---

## 2) LangGraph Tools for Sales Activities

At least 5 tools are implemented (`backend/agent.py`):

1. **Log Interaction** (mandatory)  
   - Uses Groq LLM to extract:
     - interaction type
     - channel
     - summary
     - key entities
     - next best action
   - Output is persisted in SQL database.

2. **Edit Interaction** (mandatory)  
   - Accepts interaction ID + patch payload  
   - Validates update intent structure and applies DB updates through API route.

3. **Fetch HCP Profile**  
   - Returns HCP context (specialty/tier/channel preference) used by reps during planning.

4. **Suggest Next Best Action**  
   - Uses LLM to generate one actionable recommendation after an interaction.

5. **Schedule Follow Up**  
   - Suggests cadence (for example, 14-day revisit) with rationale.

6. **Compliance Check**  
   - Uses LLM to return a brief compliance risk note for logged summary content.

---

## 3) Setup Instructions

## Backend Setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Update `.env`:
```env
GROQ_API_KEY=your_new_groq_api_token
GROQ_MODEL=gemma2-9b-it
DATABASE_URL=sqlite:///./crm.db
```

Run backend:
```bash
uvicorn main:app --reload --port 8000
```

## Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

Open Vite URL (usually `http://localhost:5173`).

---

## 4) API Quick Examples

### Form logging
`POST /api/interactions/form`
```json
{
  "hcp_id": "HCP-1001",
  "rep_id": "REP-202",
  "interaction_type": "Detailing Visit",
  "channel": "in-person",
  "raw_notes": "Dr. Rao discussed trial outcomes and requested dosage safety brochure."
}
```

### Chat logging
`POST /api/interactions/chat`
```json
{
  "hcp_id": "HCP-1001",
  "rep_id": "REP-202",
  "messages": [
    { "role": "user", "content": "Log interaction with Dr. Rao; he wants more safety data and prefers in-clinic follow-up." }
  ]
}
```

---

## 5) Submission Checklist

- [x] Single repository with frontend + backend
- [x] React + Redux frontend
- [x] Python FastAPI backend
- [x] LangGraph agent implementation
- [x] Groq model usage (`gemma2-9b-it`)
- [x] SQL persistence layer
- [x] Detailed README with architecture and setup

---

## 6) Suggested Next Enhancements (if time permits)
- Add authentication and role controls for reps/managers
- Add HCP master data table + territory mapping
- Add audit trail/version history for edited interactions
- Add automated tests (Pytest + React Testing Library)
- Add dashboard KPIs (coverage/frequency/next-action completion)

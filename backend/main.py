from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from agent import InteractionAgent
from database import Base, engine, get_db
from models import Interaction
from schemas import (
    InteractionChatPayload,
    InteractionFormPayload,
    InteractionOut,
    InteractionUpdatePayload,
)

app = FastAPI(title="AI-First CRM HCP Module")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)
agent = InteractionAgent()


@app.post("/api/interactions/form", response_model=InteractionOut)
def log_interaction_form(payload: InteractionFormPayload, db: Session = Depends(get_db)):
    # Log Interaction tool: structure + summarize notes via LLM before persistence.
    result = agent.log_interaction(
        {"user_input": payload.raw_notes, "hcp_id": payload.hcp_id, "rep_id": payload.rep_id}
    )
    row = agent.persist_logged_interaction(
        db=db,
        hcp_id=payload.hcp_id,
        rep_id=payload.rep_id,
        raw_notes=payload.raw_notes,
        extracted=result,
    )
    return row


@app.post("/api/interactions/chat")
def log_interaction_chat(payload: InteractionChatPayload, db: Session = Depends(get_db)):
    latest_user_message = next((m.content for m in reversed(payload.messages) if m.role == "user"), "")
    if not latest_user_message:
        raise HTTPException(status_code=400, detail="At least one user message is required")

    result = agent.run_chat(payload.hcp_id, payload.rep_id, latest_user_message)
    tool_output = result.get("tool_output", {})

    created = None
    if tool_output.get("tool") == "log_interaction":
        created = agent.persist_logged_interaction(
            db=db,
            hcp_id=payload.hcp_id,
            rep_id=payload.rep_id,
            raw_notes=latest_user_message,
            extracted=tool_output,
        )

    return {
        "assistant_response": result.get("response"),
        "intent": result.get("intent"),
        "tool_output": tool_output,
        "created_interaction_id": created.id if created else None,
    }


@app.patch("/api/interactions/edit", response_model=InteractionOut)
def edit_interaction(payload: InteractionUpdatePayload, db: Session = Depends(get_db)):
    row = db.query(Interaction).filter(Interaction.id == payload.interaction_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Interaction not found")

    updates = payload.model_dump(exclude_unset=True)
    updates.pop("interaction_id", None)

    # Edit Interaction tool: validates update intent and payload shape through agent contract.
    agent.edit_interaction(
        {
            "interaction_id": payload.interaction_id,
            "update_payload": updates,
            "user_input": f"Edit interaction {payload.interaction_id}",
        }
    )

    for key, value in updates.items():
        setattr(row, key, value)
    row.status = "edited"
    db.commit()
    db.refresh(row)
    return row


@app.get("/api/interactions", response_model=list[InteractionOut])
def list_interactions(db: Session = Depends(get_db)):
    return db.query(Interaction).order_by(Interaction.id.desc()).all()

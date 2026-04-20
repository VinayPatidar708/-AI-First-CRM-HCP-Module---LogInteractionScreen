from pydantic import BaseModel, Field
from typing import List, Optional


class InteractionFormPayload(BaseModel):
    hcp_id: str
    rep_id: str
    interaction_type: str
    channel: str
    raw_notes: str


class ChatMessage(BaseModel):
    role: str = Field(description="user or assistant")
    content: str


class InteractionChatPayload(BaseModel):
    hcp_id: str
    rep_id: str
    messages: List[ChatMessage]


class InteractionOut(BaseModel):
    id: int
    hcp_id: str
    rep_id: str
    interaction_type: str
    channel: str
    raw_notes: str
    summary: str
    key_entities: Optional[str] = None
    next_action: Optional[str] = None
    status: str

    class Config:
        from_attributes = True


class InteractionUpdatePayload(BaseModel):
    interaction_id: int
    summary: Optional[str] = None
    raw_notes: Optional[str] = None
    next_action: Optional[str] = None

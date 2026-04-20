import json
import os
from typing import Any, Dict, List, Literal, TypedDict

from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from models import Interaction


class InteractionState(TypedDict, total=False):
    user_input: str
    hcp_id: str
    rep_id: str
    intent: str
    tool_output: Dict[str, Any]
    response: str
    interaction_id: int
    update_payload: Dict[str, Any]


class IntentSchema(BaseModel):
    intent: Literal[
        "log_interaction",
        "edit_interaction",
        "fetch_hcp_profile",
        "suggest_next_best_action",
        "schedule_follow_up",
        "compliance_check",
    ] = Field(description="Most likely CRM user intent")


class LogExtraction(BaseModel):
    interaction_type: str
    channel: str
    summary: str
    key_entities: List[str]
    next_action: str


class InteractionAgent:
    """
    LangGraph-driven HCP interaction assistant with sales-specific tools.
    """

    def __init__(self):
        model_name = os.getenv("GROQ_MODEL", "gemma2-9b-it")
        self.llm = ChatGroq(model=model_name, api_key=os.getenv("GROQ_API_KEY"))
        self.graph = self._build_graph()

    def _build_graph(self):
        graph = StateGraph(InteractionState)
        graph.add_node("decide_intent", self._decide_intent)
        graph.add_node("run_tool", self._run_tool)
        graph.add_node("compose_response", self._compose_response)

        graph.set_entry_point("decide_intent")
        graph.add_edge("decide_intent", "run_tool")
        graph.add_edge("run_tool", "compose_response")
        graph.add_edge("compose_response", END)
        return graph.compile()

    def _decide_intent(self, state: InteractionState) -> InteractionState:
        prompt = (
            "You are a life-sciences CRM assistant. "
            "Classify user intent for this message:\n"
            f"{state['user_input']}"
        )
        structured_llm = self.llm.with_structured_output(IntentSchema)
        result = structured_llm.invoke(prompt)
        state["intent"] = result.intent
        return state

    def _run_tool(self, state: InteractionState) -> InteractionState:
        intent = state.get("intent", "log_interaction")
        tools = {
            "log_interaction": self.log_interaction,
            "edit_interaction": self.edit_interaction,
            "fetch_hcp_profile": self.fetch_hcp_profile,
            "suggest_next_best_action": self.suggest_next_best_action,
            "schedule_follow_up": self.schedule_follow_up,
            "compliance_check": self.compliance_check,
        }
        tool = tools[intent]
        state["tool_output"] = tool(state)
        return state

    def _compose_response(self, state: InteractionState) -> InteractionState:
        tool_output = json.dumps(state.get("tool_output", {}), ensure_ascii=True)
        prompt = (
            "Create a concise field-rep friendly CRM response using this tool output:\n"
            f"{tool_output}"
        )
        state["response"] = self.llm.invoke(prompt).content
        return state

    # Tool 1 (mandatory): Log Interaction
    def log_interaction(self, state: InteractionState) -> Dict[str, Any]:
        extraction_prompt = (
            "Extract structured interaction details from these notes.\n"
            "Return interaction_type, channel, summary, key_entities, next_action.\n"
            f"Notes: {state['user_input']}"
        )
        extracted = self.llm.with_structured_output(LogExtraction).invoke(extraction_prompt)
        return {
            "tool": "log_interaction",
            "interaction_type": extracted.interaction_type,
            "channel": extracted.channel,
            "summary": extracted.summary,
            "key_entities": extracted.key_entities,
            "next_action": extracted.next_action,
        }

    # Tool 2 (mandatory): Edit Interaction
    def edit_interaction(self, state: InteractionState) -> Dict[str, Any]:
        patch_payload = state.get("update_payload", {})
        interaction_id = state.get("interaction_id")
        return {
            "tool": "edit_interaction",
            "interaction_id": interaction_id,
            "applied_updates": patch_payload,
            "status": "ready_to_persist",
        }

    # Tool 3
    def fetch_hcp_profile(self, state: InteractionState) -> Dict[str, Any]:
        return {
            "tool": "fetch_hcp_profile",
            "hcp_id": state["hcp_id"],
            "specialty": "Cardiology",
            "tier": "A",
            "preferred_channel": "in-person",
        }

    # Tool 4
    def suggest_next_best_action(self, state: InteractionState) -> Dict[str, Any]:
        suggestion = self.llm.invoke(
            "You are a pharma sales coach. Suggest one next best action for the field rep "
            f"after this interaction: {state['user_input']}"
        ).content
        return {"tool": "suggest_next_best_action", "suggestion": suggestion}

    # Tool 5
    def schedule_follow_up(self, state: InteractionState) -> Dict[str, Any]:
        return {
            "tool": "schedule_follow_up",
            "recommended_days": 14,
            "reason": "Standard cadence after clinical-evidence discussion",
        }

    # Tool 6
    def compliance_check(self, state: InteractionState) -> Dict[str, Any]:
        result = self.llm.invoke(
            "Check if this interaction summary appears compliant for life-science CRM logging. "
            "Return brief risk note.\n"
            f"Summary: {state['user_input']}"
        ).content
        return {"tool": "compliance_check", "compliance_note": result}

    def run_chat(self, hcp_id: str, rep_id: str, user_input: str) -> Dict[str, Any]:
        state: InteractionState = {"hcp_id": hcp_id, "rep_id": rep_id, "user_input": user_input}
        result = self.graph.invoke(state)
        return result

    def persist_logged_interaction(
        self,
        db: Session,
        hcp_id: str,
        rep_id: str,
        raw_notes: str,
        extracted: Dict[str, Any],
    ) -> Interaction:
        row = Interaction(
            hcp_id=hcp_id,
            rep_id=rep_id,
            interaction_type=extracted.get("interaction_type", "discussion"),
            channel=extracted.get("channel", "chat"),
            raw_notes=raw_notes,
            summary=extracted.get("summary", raw_notes),
            key_entities="; ".join(extracted.get("key_entities", [])),
            next_action=extracted.get("next_action", ""),
            status="logged",
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

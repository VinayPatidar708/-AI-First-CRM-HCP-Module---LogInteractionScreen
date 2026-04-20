import { useMemo, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import {
  addChatMessage,
  sendChatMessage,
  setMode,
  submitFormInteraction,
} from "./store";

export function LogInteractionScreen() {
  const dispatch = useDispatch();
  const { mode, loading, chatMessages, interactions, error } = useSelector(
    (state) => state.interactions
  );

  const [formData, setFormData] = useState({
    hcp_id: "HCP-1001",
    rep_id: "REP-202",
    interaction_type: "Detailing Visit",
    channel: "in-person",
    raw_notes: "",
  });

  const [chatInput, setChatInput] = useState("");
  const chatPayloadMessages = useMemo(
    () => chatMessages.filter((m) => m.role === "user" || m.role === "assistant"),
    [chatMessages]
  );

  const submitForm = (e) => {
    e.preventDefault();
    dispatch(submitFormInteraction(formData));
  };

  const submitChat = (e) => {
    e.preventDefault();
    if (!chatInput.trim()) return;
    const nextUserMessage = { role: "user", content: chatInput };
    dispatch(addChatMessage(nextUserMessage));
    dispatch(
      sendChatMessage({
        hcp_id: formData.hcp_id,
        rep_id: formData.rep_id,
        messages: [...chatPayloadMessages, nextUserMessage],
      })
    );
    setChatInput("");
  };

  return (
    <div className="page">
      <header>
        <h1>AI-First CRM | HCP Log Interaction Screen</h1>
        <p>Field reps can log interactions using either structured form or conversational AI.</p>
      </header>

      <div className="mode-switch">
        <button className={mode === "form" ? "active" : ""} onClick={() => dispatch(setMode("form"))}>
          Structured Form
        </button>
        <button className={mode === "chat" ? "active" : ""} onClick={() => dispatch(setMode("chat"))}>
          Conversational Chat
        </button>
      </div>

      {mode === "form" ? (
        <form className="card" onSubmit={submitForm}>
          <h2>Form Logger</h2>
          <label>
            HCP ID
            <input value={formData.hcp_id} onChange={(e) => setFormData({ ...formData, hcp_id: e.target.value })} />
          </label>
          <label>
            Rep ID
            <input value={formData.rep_id} onChange={(e) => setFormData({ ...formData, rep_id: e.target.value })} />
          </label>
          <label>
            Interaction Type
            <input
              value={formData.interaction_type}
              onChange={(e) => setFormData({ ...formData, interaction_type: e.target.value })}
            />
          </label>
          <label>
            Channel
            <input value={formData.channel} onChange={(e) => setFormData({ ...formData, channel: e.target.value })} />
          </label>
          <label>
            Notes
            <textarea
              rows={5}
              value={formData.raw_notes}
              onChange={(e) => setFormData({ ...formData, raw_notes: e.target.value })}
              placeholder="Discussed efficacy update, asked for trial outcomes..."
            />
          </label>
          <button type="submit" disabled={loading}>
            {loading ? "Saving..." : "Log Interaction"}
          </button>
        </form>
      ) : (
        <div className="card">
          <h2>Chat Logger</h2>
          <div className="chat-box">
            {chatMessages.map((m, idx) => (
              <div key={`${m.role}-${idx}`} className={`msg ${m.role}`}>
                <b>{m.role}:</b> {m.content}
              </div>
            ))}
          </div>
          <form onSubmit={submitChat} className="chat-form">
            <input
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder="Log my interaction with Dr. Rao about dosage concerns..."
            />
            <button type="submit" disabled={loading}>
              {loading ? "Thinking..." : "Send"}
            </button>
          </form>
        </div>
      )}

      {error && <p className="error">{error}</p>}

      <section className="card">
        <h2>Recent Interactions</h2>
        {interactions.length === 0 ? (
          <p>No interactions logged yet.</p>
        ) : (
          interactions.map((row) => (
            <article key={row.id} className="interaction">
              <p>
                <b>{row.hcp_id}</b> | {row.interaction_type} | {row.channel}
              </p>
              <p>{row.summary}</p>
              <small>Next Action: {row.next_action || "n/a"}</small>
            </article>
          ))
        )}
      </section>
    </div>
  );
}

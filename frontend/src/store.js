import { configureStore, createAsyncThunk, createSlice } from "@reduxjs/toolkit";

const API_BASE = "http://localhost:8000/api";

export const submitFormInteraction = createAsyncThunk(
  "interactions/submitForm",
  async (payload) => {
    const res = await fetch(`${API_BASE}/interactions/form`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error("Failed to submit form interaction");
    return res.json();
  }
);

export const sendChatMessage = createAsyncThunk(
  "interactions/sendChat",
  async (payload) => {
    const res = await fetch(`${API_BASE}/interactions/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error("Failed to process chat message");
    return res.json();
  }
);

const interactionsSlice = createSlice({
  name: "interactions",
  initialState: {
    mode: "form",
    loading: false,
    interactions: [],
    chatMessages: [],
    lastAssistantMessage: "",
    error: "",
  },
  reducers: {
    setMode(state, action) {
      state.mode = action.payload;
    },
    addChatMessage(state, action) {
      state.chatMessages.push(action.payload);
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitFormInteraction.pending, (state) => {
        state.loading = true;
        state.error = "";
      })
      .addCase(submitFormInteraction.fulfilled, (state, action) => {
        state.loading = false;
        state.interactions.unshift(action.payload);
      })
      .addCase(submitFormInteraction.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || "Form submission failed";
      })
      .addCase(sendChatMessage.pending, (state) => {
        state.loading = true;
        state.error = "";
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.loading = false;
        const msg = action.payload.assistant_response || "No assistant response.";
        state.chatMessages.push({ role: "assistant", content: msg });
        state.lastAssistantMessage = msg;
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message || "Chat failed";
      });
  },
});

export const { setMode, addChatMessage } = interactionsSlice.actions;

export const store = configureStore({
  reducer: {
    interactions: interactionsSlice.reducer,
  },
});

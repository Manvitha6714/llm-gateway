
import axios from "axios";

const API = axios.create({
  baseURL: "http://127.0.0.1:8000",
  timeout: 120000,
});

export const getAnalytics = async () => {
  const response = await API.get("/v1/analytics");
  return response.data;
};

export const checkHealth = async () => {
  const response = await API.get("/health");
  return response.data;
};

export const completePrompt = async (
  prompt,
  temperature = 0.2,
  conversationId = null
) => {
  const response = await API.post("/v1/complete", {
    prompt,
    temperature,
    conversation_id: conversationId,
  });

  return response.data;
};

export const getConversations = async () => {
  const response = await API.get("/v1/conversations");
  return response.data;
};

export const createConversation = async (title = "New Conversation") => {
  const response = await API.post("/v1/conversations", { title });
  return response.data;
};

export const getConversation = async (conversationId) => {
  const response = await API.get(
    `/v1/conversations/${conversationId}`
  );
  return response.data;
};

export const deleteConversation = async (conversationId) => {
  const response = await API.delete(
    `/v1/conversations/${conversationId}`
  );
  return response.data;
};

export default API;

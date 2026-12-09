import { apiRequest } from "./client";

/** Planned contracts for the backend. Shapes are placeholders to be finalized with the API. */
export type UploadDatasetResponse = { id: string; name: string };
export type ChatMessage = { role: "user" | "assistant"; content: string };

export const api = {
  uploadDataset: (file: File) => {
    const body = new FormData();
    body.append("file", file);
    return apiRequest<UploadDatasetResponse>("/datasets", { method: "POST", body });
  },
  sendChatMessage: (messages: ChatMessage[]) =>
    apiRequest<ChatMessage>("/chat", { method: "POST", body: JSON.stringify({ messages }) }),
};

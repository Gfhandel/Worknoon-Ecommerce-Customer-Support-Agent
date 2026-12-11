import {
  AuthUser,
  HITLAction,
  LoginPayload,
  LoginResponse,
  Message,
  Order,
  OrderStatus,
  RefundRecord,
  SSEEventType,
  SignupPayload,
  SignupResponse,
  Ticket,
  TicketStatus,
  ToolExecutionBadge,
} from "./types";

const API_BASE = "/api/backend";
const ACCESS_TOKEN_KEY = "ecommerce_access_token";
const REFRESH_TOKEN_KEY = "ecommerce_refresh_token";

export class UnauthorizedError extends Error {
  constructor(message = "Session expired. Please sign in again.") {
    super(message);
    this.name = "UnauthorizedError";
  }
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function setTokens(accessToken: string, refreshToken?: string): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  if (refreshToken) {
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  }
}

export function clearTokens(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

async function extractErrorMessage(res: Response, fallback: string): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string") return data.detail;
    if (Array.isArray(data?.detail) && data.detail[0]?.msg) {
      const first = data.detail[0];
      const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : null;
      return field ? `${field}: ${first.msg}` : first.msg;
    }
    if (typeof data?.message === "string") return data.message;
  } catch {
    // ignore JSON parse failure
  }
  return res.status >= 500 ? `Server error (${res.status})` : fallback;
}

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return null;

  try {
    const res = await fetch(`${API_BASE}/auth/refresh_token`, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${refreshToken}`,
      },
    });
    if (!res.ok) {
      clearTokens();
      return null;
    }
    const data = await res.json();
    if (data?.access_token) {
      setTokens(data.access_token);
      return data.access_token;
    }
  } catch {
    // network error
  }
  return null;
}

async function authFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const token = getAccessToken();
  const headers = new Headers(init.headers || {});
  if (!headers.has("Content-Type") && init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let res = await fetch(`${API_BASE}${path}`, { ...init, headers });

  if (res.status === 401) {
    const newAccess = await refreshAccessToken();
    if (newAccess) {
      headers.set("Authorization", `Bearer ${newAccess}`);
      res = await fetch(`${API_BASE}${path}`, { ...init, headers });
    }
  }

  if (res.status === 401) {
    clearTokens();
    throw new UnauthorizedError();
  }

  return res;
}

export async function login(payload: LoginPayload): Promise<LoginResponse> {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, "Invalid email or password"));
  }
  const data: LoginResponse = await res.json();
  setTokens(data.access_token, data.refresh_token);
  return data;
}

export async function signup(payload: SignupPayload): Promise<SignupResponse> {
  const res = await fetch(`${API_BASE}/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, "Failed to create account"));
  }
  return res.json();
}

export async function getCurrentUser(): Promise<AuthUser> {
  const res = await authFetch("/auth/me");
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, "Failed to load user profile"));
  }
  return res.json();
}

export async function logout(): Promise<void> {
  const token = getAccessToken();
  const refreshToken = getRefreshToken();
  try {
    if (token) {
      await fetch(`${API_BASE}/auth/logout`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
    }
  } catch {
    // best-effort server revocation
  } finally {
    clearTokens();
  }
}

export async function fetchMessages(
  threadId: string,
  cursor: string | null = null,
  limit = 30
): Promise<{ items: Message[]; next_cursor: string | null; has_more: boolean }> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (cursor) params.append("cursor", cursor);

  const res = await authFetch(`/threads/${threadId}/messages?${params.toString()}`);
  if (!res.ok) throw new Error(await extractErrorMessage(res, "Failed to fetch messages"));
  return res.json();
}

export async function fetchOrders(): Promise<Order[]> {
  const res = await authFetch("/orders");
  if (!res.ok) throw new Error(await extractErrorMessage(res, "Failed to fetch orders"));
  return res.json();
}

export async function fetchTickets(): Promise<Ticket[]> {
  const res = await authFetch("/support/tickets");
  if (!res.ok) throw new Error(await extractErrorMessage(res, "Failed to fetch tickets"));
  return res.json();
}

export async function fetchAllTickets(): Promise<Ticket[]> {
  const res = await authFetch("/support/tickets/all");
  if (!res.ok) throw new Error(await extractErrorMessage(res, "Failed to fetch all tickets"));
  return res.json();
}

export async function updateTicketStatus(ticketId: string, status: TicketStatus): Promise<Ticket> {
  const res = await authFetch(`/support/tickets/${ticketId}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
  if (!res.ok) throw new Error(await extractErrorMessage(res, "Failed to update ticket status"));
  return res.json();
}

export async function updateOrderStatus(orderId: string, status: OrderStatus): Promise<Order> {
  const res = await authFetch(`/orders/${orderId}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
  if (!res.ok) throw new Error(await extractErrorMessage(res, "Failed to update order status"));
  return res.json();
}

export async function advanceOrderStatus(orderId: string): Promise<Order> {
  const res = await authFetch(`/orders/${orderId}/advance`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(await extractErrorMessage(res, "Failed to simulate next carrier scan"));
  return res.json();
}

export async function fetchPendingRefunds(): Promise<RefundRecord[]> {
  const res = await authFetch("/refunds/pending");
  if (!res.ok) throw new Error(await extractErrorMessage(res, "Failed to fetch pending refunds"));
  return res.json();
}

export async function approveRefund(refundId: string) {
  const res = await authFetch(`/refunds/${refundId}/approve`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(await extractErrorMessage(res, "Failed to approve refund"));
  return res.json();
}

export async function rejectRefund(refundId: string, denialReason: string) {
  const res = await authFetch(`/refunds/${refundId}/reject`, {
    method: "POST",
    body: JSON.stringify({ denial_reason: denialReason }),
  });
  if (!res.ok) throw new Error(await extractErrorMessage(res, "Failed to reject refund"));
  return res.json();
}

export async function resumeChat(
  threadId: string,
  payload: { approval?: any; form_submission?: any }
) {
  const res = await authFetch("/copilot/resume", {
    method: "POST",
    body: JSON.stringify({ thread_id: threadId, ...payload }),
  });
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, "Failed to resume chat"));
  }
  return res.json();
}

export async function uploadDocument(title: string, content: string) {
  const res = await authFetch("/documents/upload", {
    method: "POST",
    body: JSON.stringify({ title, content }),
  });
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, "Document ingestion failed"));
  }
  return res.json();
}

export async function uploadDocumentFile(file: File, title?: string) {
  const formData = new FormData();
  formData.append("file", file);
  if (title && title.trim()) {
    formData.append("title", title.trim());
  }

  const res = await authFetch("/documents/upload-file", {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, "Document file upload failed"));
  }
  
  return res.json();
}

export interface StreamCallbacks {
  onThreadInit?: (threadId: string) => void;
  onTextDelta: (delta: string) => void;
  onToolCall: (tool: ToolExecutionBadge) => void;
  onHITLRequired: (action: HITLAction) => void;
  onDone: (messageId: string, threadId?: string) => void;
  onError: (err: string) => void;
}

export async function streamChatTurn(
  message: string,
  threadId: string,
  callbacks: StreamCallbacks
) {
  try {
    const res = await authFetch("/copilot/chat/stream", {
      method: "POST",
      body: JSON.stringify({ thread_id: threadId, message }),
    });

    if (!res.ok) {
      callbacks.onError(await extractErrorMessage(res, `HTTP ${res.status}`));
      return;
    }

    if (!res.body) {
      callbacks.onError("No response body received.");
      return;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";
    let receivedTerminalEvent = false;

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        const jsonStr = line.slice(6).trim();
        if (!jsonStr) continue;

        try {
          const event = JSON.parse(jsonStr);
          if (event.event === SSEEventType.THREAD_INIT) {
            callbacks.onThreadInit?.(event.thread_id);
          } else if (event.event === SSEEventType.TEXT_DELTA) {
            callbacks.onTextDelta(event.delta);
          } else if (event.event === SSEEventType.TOOL_CALL) {
            callbacks.onToolCall(event.tool);
          } else if (event.event === SSEEventType.HITL_REQUIRED) {
            callbacks.onHITLRequired(event.action);
          } else if (event.event === SSEEventType.DONE) {
            receivedTerminalEvent = true;
            callbacks.onDone(event.message_id, event.thread_id);
          } else if (event.event === SSEEventType.ERROR) {
            receivedTerminalEvent = true;
            callbacks.onError(event.data || "Streaming error");
          }
        } catch (e) {
          console.error("Failed to parse SSE event:", jsonStr, e);
        }
      }
    }

    if (!receivedTerminalEvent) {
      callbacks.onError("The connection ended unexpectedly before a response completed. Please try again.");
    }
  } catch (err: any) {
    callbacks.onError(err?.message || "Network error");
  }
}

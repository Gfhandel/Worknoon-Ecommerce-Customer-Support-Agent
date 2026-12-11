import React, { useState, useRef, useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Send, Loader2, Bot, AlertCircle } from "lucide-react";
import {
  Message,
  AuthUser,
  ToolExecutionBadge,
  HITLAction,
  MessageRole,
  ToolName,
  ActionType,
  DeferredWidget,
  UserRole,
} from "@/lib/types";

const ORDER_MUTATING_TOOLS = new Set([
  "issue_refund",
  "decide_refund",
  "bulk_decide_refunds",
  "update_order_status",
  "bulk_update_order_status",
]);

const TICKET_MUTATING_TOOLS = new Set([
  "create_support_ticket",
  "request_human_escalation",
  "update_ticket_status",
]);
import { streamChatTurn, resumeChat } from "@/lib/api";
import { useInfiniteMessages } from "./useInfiniteMessages";
import { ChatMessageBubble } from "./ChatMessageBubble";
import { QuickActions } from "./QuickActions";
import { Button } from "@/components/ui/button";

interface ChatThreadProps {
  threadId: string;
  currentUser: AuthUser;
  onEscalationStateChange?: (isEscalated: boolean, ticketId?: string) => void;
}

export function ChatThread({
  threadId,
  currentUser,
  onEscalationStateChange,
}: ChatThreadProps) {
  const queryClient = useQueryClient();

  const {
    messages,
    setMessages,
    hasMore,
    isLoadingInitial,
    loadError,
    retryInitial,
    isLoadingOlder,
    containerRef,
    topSentinelRef,
  } = useInfiniteMessages(threadId);

  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamContent, setStreamContent] = useState("");
  const [streamTools, setStreamTools] = useState<ToolExecutionBadge[]>([]);
  const [streamHITL, setStreamHITL] = useState<HITLAction | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (bottomRef.current && (isStreaming || messages.length > 0)) {
      bottomRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, streamContent, isStreaming]);

  const handleSend = async (customPrompt?: string) => {
    const textToSend = customPrompt || input;
    if (!textToSend.trim() || isStreaming) return;

    setInput("");
    setErrorMessage(null);
    setIsStreaming(true);
    setStreamContent("");
    setStreamTools([]);
    setStreamHITL(null);

    const userMsg: Message = {
      id: `usr_${Date.now()}`,
      thread_id: threadId,
      role: MessageRole.USER,
      content: textToSend,
      tool_calls: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);

    let accumulatedText = "";
    const accumulatedTools: ToolExecutionBadge[] = [];
    let accumulatedHITL: HITLAction | null = null;

    await streamChatTurn(textToSend, threadId, {
      onTextDelta: (delta) => {
        accumulatedText += delta;
        setStreamContent((prev) => prev + delta);
      },
      onToolCall: (tool) => {
        accumulatedTools.push(tool);
        setStreamTools([...accumulatedTools]);
        if (tool.tool_name.toLowerCase() === ToolName.REQUEST_HUMAN_ESCALATION) {
          onEscalationStateChange?.(true, tool.output?.ticket_id);
        }
      },
      onHITLRequired: (action) => {
        accumulatedHITL = action;
        setStreamHITL(action);
      },
      onDone: (messageId) => {
        setIsStreaming(false);
        const assistantMsg: Message = {
          id: messageId,
          thread_id: threadId,
          role: MessageRole.ASSISTANT,
          content: accumulatedText,
          tool_calls: accumulatedTools,
          hitl_action: accumulatedHITL,
          created_at: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, assistantMsg]);
        setStreamContent("");
        setStreamTools([]);
        setStreamHITL(null);

        // Only refetch sidebar/admin queries when a mutating tool actually ran
        const calledTools = new Set(accumulatedTools.map((t) => t.tool_name.toLowerCase()));
        const isManager = currentUser.role === UserRole.MANAGER;
        if ([...ORDER_MUTATING_TOOLS].some((name) => calledTools.has(name))) {
          queryClient.invalidateQueries({ queryKey: ["orders"] });
          if (isManager) {
            queryClient.invalidateQueries({ queryKey: ["admin"] });
          }
        }
        if ([...TICKET_MUTATING_TOOLS].some((name) => calledTools.has(name))) {
          queryClient.invalidateQueries({ queryKey: ["tickets"] });
          if (isManager) {
            queryClient.invalidateQueries({ queryKey: ["admin", "tickets"] });
          }
        }
      },
      onError: (err) => {
        setIsStreaming(false);
        setErrorMessage(err);
      },
    });
  };

  const handleApprovalDecision = async (decision: any) => {
    try {
      setErrorMessage(null);
      const res = await resumeChat(threadId, {
        approval: {
          action: ActionType.ISSUE_REFUND,
          ...decision,
        },
      });
      setMessages((prev) => [
        ...prev,
        {
          id: res.message_id,
          thread_id: threadId,
          role: MessageRole.ASSISTANT,
          content: res.content,
          tool_calls: res.tool_calls,
          hitl_action: null,
          created_at: new Date().toISOString(),
        },
      ]);
      queryClient.invalidateQueries({ queryKey: ["orders"] });
    } catch (e: any) {
      setErrorMessage(e.message || "Failed to process approval decision.");
    }
  };

  const handleFormSubmit = async (formData: any, orderId?: string) => {
    if (!orderId) {
      setErrorMessage("Missing order ID for return form submission.");
      return;
    }
    try {
      setErrorMessage(null);
      const res = await resumeChat(threadId, {
        form_submission: {
          widget: DeferredWidget.REFUND_DETAILS_FORM,
          order_id: orderId,
          data: formData,
        },
      });
      setMessages((prev) => [
        ...prev,
        {
          id: res.message_id,
          thread_id: threadId,
          role: MessageRole.ASSISTANT,
          content: res.content,
          tool_calls: res.tool_calls,
          hitl_action: null,
          created_at: new Date().toISOString(),
        },
      ]);
      queryClient.invalidateQueries({ queryKey: ["orders"] });
    } catch (e: any) {
      setErrorMessage(e.message || "Failed to submit return form.");
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-background/50 overflow-hidden">
      {/* Scrollable Message Feed */}
      <div
        ref={containerRef}
        className="flex-1 overflow-y-auto px-4 py-3 space-y-2"
      >
        {/* Top Sentinel for Infinite Scroll */}
        <div ref={topSentinelRef} className="h-6 flex items-center justify-center">
          {isLoadingOlder && (
            <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <Loader2 className="w-3.5 h-3.5 animate-spin text-primary" /> Loading older messages...
            </div>
          )}
          {!hasMore && messages.length > 5 && (
            <span className="text-[10px] text-muted-foreground/60 uppercase tracking-widest">
              Beginning of thread
            </span>
          )}
        </div>

        {/* Initial Loading State */}
        {isLoadingInitial && messages.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-center p-8 space-y-3 text-muted-foreground">
            <Loader2 className="w-6 h-6 animate-spin text-primary" />
            <p className="text-xs">Loading conversation history...</p>
          </div>
        )}

        {/* Initial Load Error State */}
        {!isLoadingInitial && loadError && messages.length === 0 && !isStreaming && (
          <div className="h-full flex flex-col items-center justify-center text-center p-8 space-y-3">
            <div className="p-3 rounded-xl bg-destructive/10 border border-destructive/30 text-destructive text-xs max-w-sm space-y-2">
              <div className="flex items-center justify-center gap-2 font-semibold">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>Could not load messages</span>
              </div>
              <p className="text-[11px]">{loadError}</p>
              <Button variant="outline" size="sm" onClick={retryInitial} className="text-xs h-7">
                Retry
              </Button>
            </div>
          </div>
        )}

        {/* Welcome Empty State */}
        {!isLoadingInitial && !loadError && messages.length === 0 && !isStreaming && (
          <div className="h-full flex flex-col items-center justify-center text-center p-8 space-y-3">
            <div className="p-3 rounded-2xl bg-primary/10 text-primary border border-primary/20">
              <Bot className="w-8 h-8" />
            </div>
            <h3 className="font-semibold text-lg tracking-tight">E-Commerce Customer Support Copilot</h3>
            <p className="text-xs text-muted-foreground max-w-sm leading-relaxed">
              Ask about active orders, shipping tracking, return &amp; refund requests, or store policies.
            </p>
          </div>
        )}

        {/* Persisted Messages */}
        {messages.map((msg) => (
          <ChatMessageBubble
            key={msg.id}
            message={msg}
            currentUser={currentUser}
            onDecideApproval={handleApprovalDecision}
            onSubmitForm={handleFormSubmit}
          />
        ))}

        {/* Real-time Streaming Bubble */}
        {isStreaming && (
          <ChatMessageBubble
            message={{
              id: "streaming_temp",
              thread_id: threadId,
              role: MessageRole.ASSISTANT,
              content: streamContent,
              tool_calls: streamTools,
              hitl_action: streamHITL,
              created_at: new Date().toISOString(),
            }}
            currentUser={currentUser}
            onDecideApproval={handleApprovalDecision}
            onSubmitForm={handleFormSubmit}
            isStreaming={true}
          />
        )}

        {/* Error Alert */}
        {errorMessage && (
          <div className="p-3 rounded-lg bg-destructive/10 border border-destructive/30 text-destructive text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}

        <div ref={bottomRef} className="h-2" />
      </div>

      {/* Quick Actions Bar */}
      <div className="px-4 border-t border-border/50 bg-background/60">
        <QuickActions
          onSelectPrompt={(p) => handleSend(p)}
          disabled={isStreaming}
          userRole={currentUser.role}
        />
      </div>

      {/* Chat Input Bar */}
      <div className="p-4 border-t border-border bg-card/60 backdrop-blur-sm">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="flex items-center gap-2"
        >
          <input
            type="text"
            placeholder={`Ask as ${currentUser.first_name || currentUser.username} (e.g. Where is my latest order?)...`}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isStreaming}
            className="flex-1 rounded-xl border border-input bg-background px-4 py-2.5 text-sm text-foreground shadow-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/40 disabled:opacity-50"
          />
          <Button
            type="submit"
            disabled={!input.trim() || isStreaming}
            className="h-10 px-4 rounded-xl shadow-sm"
          >
            {isStreaming ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
          </Button>
        </form>
      </div>
    </div>
  );
}

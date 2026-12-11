import React, { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const THINKING_STEPS = [
  "Thinking...",
  "Checking store tools...",
  "Drafting response...",
];
import { Message, AuthUser, MessageRole, ToolName, HITLType, HITLStatus } from "@/lib/types";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { OrderCard } from "@/features/orders/OrderCard";
import { RefundApprovalCard } from "@/features/orders/RefundApprovalCard";
import { RefundDetailsForm } from "@/features/support/RefundDetailsForm";

interface ChatMessageBubbleProps {
  message: Message;
  currentUser: AuthUser;
  onDecideApproval: (decision: any) => void;
  onSubmitForm: (formData: any, orderId?: string) => void;
  isStreaming?: boolean;
}

export function ChatMessageBubble({
  message,
  currentUser,
  onDecideApproval,
  onSubmitForm,
  isStreaming = false,
}: ChatMessageBubbleProps) {
  const isUser = message.role === MessageRole.USER;
  const displayName = `${currentUser.first_name} ${currentUser.last_name}`.trim() || currentUser.username;
  const isWaitingForFirstToken = !isUser && isStreaming && !message.content;
  const [thinkingStep, setThinkingStep] = useState(0);

  useEffect(() => {
    if (!isWaitingForFirstToken) {
      setThinkingStep(0);
      return;
    }
    const timer = setInterval(() => {
      setThinkingStep((prev) => (prev + 1) % THINKING_STEPS.length);
    }, 1500);
    return () => clearInterval(timer);
  }, [isWaitingForFirstToken]);

  return (
    <div className={`flex gap-3 my-4 ${isUser ? "justify-end" : "justify-start"}`}>
      {/* Assistant Avatar */}
      {!isUser && (
        <Avatar className="w-8 h-8 rounded-lg bg-primary/10 text-primary border border-primary/20 shrink-0 mt-0.5">
          <AvatarFallback className="bg-primary text-primary-foreground font-bold text-xs">
            AI
          </AvatarFallback>
        </Avatar>
      )}

      <div className={`max-w-[85%] space-y-2 ${isUser ? "items-end" : "items-start"}`}>
        {/* User / Agent Header */}
        <div className="flex items-center gap-2 text-[11px] text-muted-foreground px-1">
          <span className="font-semibold">{isUser ? displayName : "Support Copilot"}</span>
          <span>•</span>
          <span>{message.created_at ? new Date(message.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : "Just now"}</span>
        </div>

        {/* Message Bubble Content */}
        <div
          className={`p-4 rounded-2xl text-sm leading-relaxed ${
            isUser
              ? "bg-primary text-primary-foreground rounded-tr-none shadow-sm"
              : "bg-card text-card-foreground border border-border/80 rounded-tl-none shadow-sm"
          }`}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : isWaitingForFirstToken ? (
            <div className="flex items-center gap-2.5 py-0.5 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-1" aria-hidden="true">
                <span className="w-1.5 h-1.5 rounded-full bg-primary/80 animate-bounce [animation-delay:0ms]" />
                <span className="w-1.5 h-1.5 rounded-full bg-primary/80 animate-bounce [animation-delay:150ms]" />
                <span className="w-1.5 h-1.5 rounded-full bg-primary/80 animate-bounce [animation-delay:300ms]" />
              </span>
              <span className="animate-pulse font-medium">
                {THINKING_STEPS[thinkingStep]}
              </span>
            </div>
          ) : (
            <div className="max-w-none text-xs sm:text-sm leading-relaxed space-y-2.5 [&_a]:text-primary [&_a]:underline [&_code]:rounded [&_code]:bg-muted [&_code]:px-1 [&_code]:py-0.5 [&_code]:font-mono [&_code]:text-[11px] [&_pre]:rounded-lg [&_pre]:bg-muted/80 [&_pre]:p-3 [&_pre]:border [&_pre]:border-border [&_pre]:overflow-x-auto">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  p: ({ children }) => (
                    <p className="whitespace-pre-line leading-relaxed">{children}</p>
                  ),
                  ul: ({ children }) => (
                    <ul className="list-disc pl-5 space-y-1">{children}</ul>
                  ),
                  ol: ({ children }) => (
                    <ol className="list-decimal pl-5 space-y-1">{children}</ol>
                  ),
                  h1: ({ children }) => (
                    <h1 className="text-base font-semibold tracking-tight">{children}</h1>
                  ),
                  h2: ({ children }) => (
                    <h2 className="text-sm font-semibold tracking-tight">{children}</h2>
                  ),
                  h3: ({ children }) => (
                    <h3 className="text-xs sm:text-sm font-semibold tracking-tight">{children}</h3>
                  ),
                  table: ({ children }) => (
                    <div className="my-2 overflow-x-auto rounded-lg border border-border">
                      <table className="w-full border-collapse text-left text-xs">
                        {children}
                      </table>
                    </div>
                  ),
                  thead: ({ children }) => (
                    <thead className="bg-muted/60 border-b border-border">{children}</thead>
                  ),
                  tbody: ({ children }) => (
                    <tbody className="divide-y divide-border/60">{children}</tbody>
                  ),
                  tr: ({ children }) => (
                    <tr className="border-b border-border/50 last:border-b-0">{children}</tr>
                  ),
                  th: ({ children }) => (
                    <th className="px-3 py-2 font-semibold text-foreground whitespace-nowrap border-r border-border/50 last:border-r-0">
                      {children}
                    </th>
                  ),
                  td: ({ children }) => (
                    <td className="px-3 py-2 text-muted-foreground align-top border-r border-border/50 last:border-r-0">
                      {children}
                    </td>
                  ),
                }}
              >
                {message.content}
              </ReactMarkdown>
              {isStreaming && (
                <span
                  className="inline-block w-1.5 h-3.5 bg-primary/70 animate-pulse rounded-sm align-middle mt-1"
                  aria-hidden="true"
                />
              )}
            </div>
          )}
        </div>

        {/* GenUI Tool Cards: Orders */}
        {!isUser &&
          message.tool_calls?.map((tc, idx) => {
            if (tc.tool_name.toLowerCase() === ToolName.LOOKUP_ORDER && tc.output && tc.output.id) {
              return <OrderCard key={`ord_${idx}`} order={tc.output} />;
            }
            return null;
          })}

        {/* HITL Action Gate: ApprovalRequired */}
        {!isUser && message.hitl_action?.type === HITLType.APPROVAL_REQUIRED && (
          <RefundApprovalCard
            metadata={message.hitl_action.metadata as any}
            currentUser={currentUser}
            onDecide={onDecideApproval}
            disabled={message.hitl_action.status !== HITLStatus.PENDING}
          />
        )}

        {/* HITL Action Gate: CallDeferred */}
        {!isUser && message.hitl_action?.type === HITLType.CALL_DEFERRED && (
          <RefundDetailsForm
            metadata={message.hitl_action.metadata as any}
            onSubmit={(data) => onSubmitForm(data, (message.hitl_action?.metadata as any)?.order_id)}
            disabled={message.hitl_action.status !== HITLStatus.PENDING}
          />
        )}
      </div>

      {/* User Avatar */}
      {isUser && (
        <Avatar className="w-8 h-8 rounded-lg bg-secondary border border-border shrink-0 mt-0.5">
          <AvatarFallback className="bg-secondary text-secondary-foreground font-semibold text-xs">
            {displayName.slice(0, 2).toUpperCase()}
          </AvatarFallback>
        </Avatar>
      )}
    </div>
  );
}

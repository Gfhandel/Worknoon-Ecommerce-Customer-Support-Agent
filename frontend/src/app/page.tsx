"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { AuthUser, UserRole } from "@/lib/types";
import { clearTokens, getAccessToken, getCurrentUser, logout } from "@/lib/api";
import { AuthScreen } from "@/features/auth/AuthScreen";
import { CustomerContextSidebar } from "@/features/support/CustomerContextSidebar";
import { ChatThread } from "@/features/chat/ChatThread";
import { EscalationBanner } from "@/features/support/EscalationBanner";
import { DocumentUploadModal } from "@/features/knowledge-base/DocumentUploadModal";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Bot, ShieldCheck, LogOut, Plus, Loader2 } from "lucide-react";

function getOrCreateUserThreadId(userId: string): string {
  const key = `ecommerce_thread_${userId}`;
  const existing = typeof window !== "undefined" ? localStorage.getItem(key) : null;
  if (existing) return existing;
  const created =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : `th_${userId}_${Date.now()}`;
  if (typeof window !== "undefined") {
    localStorage.setItem(key, created);
  }
  return created;
}

export default function Home() {
  const queryClient = useQueryClient();

  const [currentUser, setCurrentUser] = useState<AuthUser | null>(null);
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);
  const [threadId, setThreadId] = useState<string>("");
  const [isEscalated, setIsEscalated] = useState(false);
  const [escalatedTicketId, setEscalatedTicketId] = useState<string | undefined>();
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);

  useEffect(() => {
    let active = true;

    async function restoreSession() {
      const token = getAccessToken();
      if (!token) {
        if (active) setIsCheckingAuth(false);
        return;
      }

      try {
        const user = await getCurrentUser();
        if (!active) return;
        setCurrentUser(user);
        setThreadId(getOrCreateUserThreadId(user.id));
      } catch {
        clearTokens();
        if (active) setCurrentUser(null);
      } finally {
        if (active) setIsCheckingAuth(false);
      }
    }

    restoreSession();
    return () => {
      active = false;
    };
  }, []);

  const handleAuthSuccess = (user: AuthUser) => {
    setCurrentUser(user);
    setThreadId(getOrCreateUserThreadId(user.id));
    setIsEscalated(false);
    setEscalatedTicketId(undefined);
    queryClient.clear();
  };

  const handleLogout = async () => {
    await logout();
    queryClient.clear();
    setCurrentUser(null);
    setThreadId("");
    setIsEscalated(false);
    setEscalatedTicketId(undefined);
  };

  const handleNewThread = () => {
    if (!currentUser) return;
    const nextId =
      typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
        ? crypto.randomUUID()
        : `th_${currentUser.id}_${Date.now()}`;
    localStorage.setItem(`ecommerce_thread_${currentUser.id}`, nextId);
    setThreadId(nextId);
    setIsEscalated(false);
    setEscalatedTicketId(undefined);
  };

  if (isCheckingAuth) {
    return (
      <div className="min-h-screen w-full flex flex-col items-center justify-center bg-background gap-3 text-muted-foreground">
        <Loader2 className="w-6 h-6 animate-spin text-primary" />
        <span className="text-xs">Checking session...</span>
      </div>
    );
  }

  if (!currentUser) {
    return <AuthScreen onAuthSuccess={handleAuthSuccess} />;
  }

  const displayName = `${currentUser.first_name} ${currentUser.last_name}`.trim() || currentUser.username;

  return (
    <div className="flex h-screen w-full overflow-hidden bg-background">
      {/* Left Sidebar: Account Context */}
      <CustomerContextSidebar
        currentUser={currentUser}
        onOpenUploadModal={() => setIsUploadModalOpen(true)}
        onSelectPrompt={(prompt) => {
          console.log("Selected prompt:", prompt);
        }}
      />

      {/* Main Content Area: Header, Escalation Banner, Chat Thread */}
      <main className="flex-1 flex flex-col h-full overflow-hidden">
        {/* Top Copilot Header */}
        <header className="h-14 border-b border-border bg-card/60 backdrop-blur-sm px-5 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-3">
            <div className="p-1.5 rounded-lg bg-primary/10 text-primary border border-primary/20">
              <Bot className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-sm font-bold tracking-tight flex items-center gap-2">
                E-Commerce Support Copilot
                <Badge variant="outline" className="text-[10px] font-mono bg-background">
                  {currentUser.role}
                </Badge>
              </h1>
              <p className="text-[11px] text-muted-foreground">
                Signed in as <span className="font-medium text-foreground">{displayName}</span>
                {" · "}Thread: <span className="font-mono">{threadId.slice(0, 8)}</span>
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {currentUser.role === UserRole.MANAGER && (
              <Link href="/admin">
                <Button
                  size="sm"
                  className="text-xs h-8 gap-1.5 bg-amber-600 hover:bg-amber-700 text-white font-semibold shadow-sm"
                >
                  <ShieldCheck className="w-3.5 h-3.5" />
                  Admin Panel
                </Button>
              </Link>
            )}
            <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border border-emerald-500/20 text-[11px] font-medium">
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>Authenticated</span>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={handleNewThread}
              className="text-xs h-8 gap-1.5"
              title="Start a new conversation thread"
            >
              <Plus className="w-3.5 h-3.5" />
              New Chat
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={handleLogout}
              className="text-xs h-8 gap-1.5 text-muted-foreground hover:text-foreground"
            >
              <LogOut className="w-3.5 h-3.5" />
              Sign Out
            </Button>
          </div>
        </header>

        {/* Escalation Alert Banner */}
        {isEscalated && (
          <div className="px-4 pt-3">
            <EscalationBanner
              ticketId={escalatedTicketId}
              onDismiss={() => setIsEscalated(false)}
            />
          </div>
        )}

        {/* Interactive Streaming Chat Thread */}
        <ChatThread
          key={threadId}
          threadId={threadId}
          currentUser={currentUser}
          onEscalationStateChange={(escalated, tId) => {
            setIsEscalated(escalated);
            setEscalatedTicketId(tId);
          }}
        />
      </main>

      {/* Knowledge Base RAG Upload Modal */}
      <DocumentUploadModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
      />
    </div>
  );
}

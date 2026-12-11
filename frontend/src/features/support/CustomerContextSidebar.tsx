import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  UserCheck,
  Package,
  Ticket,
  UploadCloud,
  Loader2,
  AlertCircle,
} from "lucide-react";
import { AuthUser, TicketStatus, UserRole } from "@/lib/types";
import { fetchOrders, fetchTickets } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";

interface CustomerContextSidebarProps {
  currentUser: AuthUser;
  onOpenUploadModal: () => void;
  onSelectPrompt: (prompt: string) => void;
}

export function CustomerContextSidebar({
  currentUser,
  onOpenUploadModal,
  onSelectPrompt,
}: CustomerContextSidebarProps) {
  const isManager = currentUser.role === UserRole.MANAGER;
  const fullName = `${currentUser.first_name} ${currentUser.last_name}`.trim() || currentUser.username;

  const {
    data: orders = [],
    isLoading: isLoadingOrders,
    isError: isOrdersError,
    error: ordersError,
    refetch: refetchOrders,
  } = useQuery({
    queryKey: ["orders", currentUser.id],
    queryFn: () => fetchOrders(),
    enabled: !isManager,
  });

  const {
    data: tickets = [],
    isLoading: isLoadingTickets,
    isError: isTicketsError,
    error: ticketsError,
    refetch: refetchTickets,
  } = useQuery({
    queryKey: ["tickets", currentUser.id],
    queryFn: () => fetchTickets(),
    enabled: !isManager,
  });

  return (
    <aside className="w-80 border-r border-border bg-card/40 flex flex-col h-full overflow-hidden select-none">
      {/* Header */}
      <div className="p-4 border-b border-border bg-card/70 space-y-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <UserCheck className="w-4 h-4 text-primary" />
            <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Account Context
            </span>
          </div>
          <Badge variant={isManager ? "default" : "secondary"} className="text-[10px]">
            {currentUser.role}
          </Badge>
        </div>
        <p className="text-[11px] text-muted-foreground">
          {isManager
            ? "Manager permissions enabled - can approve high-value refunds."
            : "Customer workspace - orders and tickets are scoped to your account."}
        </p>
      </div>

      {/* Scrollable Context Panels */}
      <div className="flex-1 overflow-y-auto p-4 space-y-5 text-xs">
        {/* Profile Details */}
        <div className="space-y-2">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider">
            Profile
          </span>
          <div className="rounded-lg bg-background/80 p-3 border border-border/60 space-y-1.5">
            <div className="flex justify-between gap-2">
              <span className="text-muted-foreground">Name:</span>
              <span className="font-medium text-foreground truncate">{fullName}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted-foreground">Username:</span>
              <span className="font-mono text-[11px] truncate">@{currentUser.username}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted-foreground">Email:</span>
              <span className="font-mono text-[11px] truncate">{currentUser.email}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted-foreground">Role:</span>
              <span className="font-mono font-semibold text-primary">{currentUser.role}</span>
            </div>
          </div>
        </div>

        {!isManager && (
          <>
            <Separator />

            {/* Recent Orders */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
              <Package className="w-3.5 h-3.5 text-primary" /> Recent Orders ({orders.length})
            </span>
            {isLoadingOrders && <Loader2 className="w-3 h-3 animate-spin text-muted-foreground" />}
          </div>
          {isLoadingOrders ? (
            <div className="flex items-center gap-2 py-2 text-[11px] text-muted-foreground">
              <Loader2 className="w-3.5 h-3.5 animate-spin text-primary" />
              <span>Loading orders...</span>
            </div>
          ) : isOrdersError ? (
            <div className="rounded-lg bg-destructive/10 border border-destructive/30 p-2.5 text-[11px] text-destructive space-y-1.5">
              <div className="flex items-center gap-1.5 font-medium">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                <span>{(ordersError as Error)?.message || "Failed to load orders."}</span>
              </div>
              <button
                type="button"
                onClick={() => refetchOrders()}
                className="underline font-medium hover:opacity-80"
              >
                Retry
              </button>
            </div>
          ) : orders.length === 0 ? (
            <p className="text-[11px] text-muted-foreground italic">No orders found for your account.</p>
          ) : (
            <div className="space-y-2">
              {orders.map((order) => {
                const displayId = order.order_number || order.id;
                return (
                  <div
                    key={order.id}
                    onClick={() => onSelectPrompt(`Where is my order ${displayId}?`)}
                    className="rounded-lg bg-background/80 p-2.5 border border-border/60 hover:border-primary/50 transition-colors cursor-pointer space-y-1"
                  >
                    <div className="flex justify-between items-center">
                      <span className="font-semibold text-foreground font-mono">{displayId}</span>
                      <span className="font-mono font-bold text-foreground">
                        ${order.total_amount.toFixed(2)} {order.currency}
                      </span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-[11px] text-muted-foreground truncate max-w-[150px]">
                        {order.items
                          .map((i) => (typeof i === "string" ? i : `${i.quantity}x ${i.product_name}`))
                          .join(", ")}
                      </span>
                      <Badge variant="outline" className="text-[10px] py-0">
                        {order.status}
                      </Badge>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <Separator />

        {/* Support Tickets */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
              <Ticket className="w-3.5 h-3.5 text-primary" /> Support Tickets ({tickets.length})
            </span>
            {isLoadingTickets && <Loader2 className="w-3 h-3 animate-spin text-muted-foreground" />}
          </div>
          {isLoadingTickets ? (
            <div className="flex items-center gap-2 py-2 text-[11px] text-muted-foreground">
              <Loader2 className="w-3.5 h-3.5 animate-spin text-primary" />
              <span>Loading tickets...</span>
            </div>
          ) : isTicketsError ? (
            <div className="rounded-lg bg-destructive/10 border border-destructive/30 p-2.5 text-[11px] text-destructive space-y-1.5">
              <div className="flex items-center gap-1.5 font-medium">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                <span>{(ticketsError as Error)?.message || "Failed to load tickets."}</span>
              </div>
              <button
                type="button"
                onClick={() => refetchTickets()}
                className="underline font-medium hover:opacity-80"
              >
                Retry
              </button>
            </div>
          ) : tickets.length === 0 ? (
            <p className="text-[11px] text-muted-foreground italic">No open tickets.</p>
          ) : (
            <div className="space-y-2">
              {tickets.map((t) => (
                <div
                  key={t.id}
                  className="rounded-lg bg-background/80 p-2.5 border border-border/60 space-y-1"
                >
                  <div className="flex justify-between items-center">
                    <span className="font-semibold font-mono text-foreground">{t.ticket_number || t.id}</span>
                    <Badge variant={t.status === TicketStatus.RESOLVED ? "success" : "secondary"} className="text-[10px] py-0">
                      {t.status}
                    </Badge>
                  </div>
                  <div className="text-[11px] text-foreground font-medium truncate">{t.subject}</div>
                </div>
              ))}
            </div>
          )}
        </div>
          </>
        )}
      </div>

      {/* Footer Action: RAG Document Upload (Managers only) */}
      {isManager && (
        <div className="p-3 border-t border-border bg-card/60">
          <Button
            variant="outline"
            size="sm"
            onClick={onOpenUploadModal}
            className="w-full text-xs flex items-center justify-center gap-2"
          >
            <UploadCloud className="w-3.5 h-3.5 text-primary" /> Ingest Knowledge Base Doc
          </Button>
        </div>
      )}
    </aside>
  );
}

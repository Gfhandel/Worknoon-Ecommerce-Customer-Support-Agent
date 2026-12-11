"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Check,
  Loader2,
  LogOut,
  Package,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Ticket as TicketIcon,
  Truck,
  X,
} from "lucide-react";
import {
  AdminTab,
  AuthUser,
  Order,
  OrderStatus,
  RefundRecord,
  Ticket,
  TicketCategory,
  TicketStatus,
  UserRole,
} from "@/lib/types";
import {
  advanceOrderStatus,
  approveRefund,
  clearTokens,
  fetchAllTickets,
  fetchOrders,
  fetchPendingRefunds,
  getAccessToken,
  getCurrentUser,
  logout,
  rejectRefund,
  updateOrderStatus,
  updateTicketStatus,
} from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

function groupBy<T, K extends string>(items: T[], getKey: (item: T) => K): Record<K, T[]> {
  return items.reduce((acc, item) => {
    const key = getKey(item);
    if (!acc[key]) acc[key] = [];
    acc[key].push(item);
    return acc;
  }, {} as Record<K, T[]>);
}

export default function AdminPage() {
  const router = useRouter();
  const queryClient = useQueryClient();

  const [currentUser, setCurrentUser] = useState<AuthUser | null>(null);
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);
  const [activeTab, setActiveTab] = useState<AdminTab>(AdminTab.PENDING_REFUNDS);

  const [actionError, setActionError] = useState<string | null>(null);
  const [busyRefundId, setBusyRefundId] = useState<string | null>(null);
  const [rejectingId, setRejectingId] = useState<string | null>(null);
  const [denialReason, setDenialReason] = useState("");
  const [busyTicketId, setBusyTicketId] = useState<string | null>(null);
  const [busyOrderId, setBusyOrderId] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function verifyAdmin() {
      const token = getAccessToken();
      if (!token) {
        if (active) router.replace("/");
        return;
      }
      try {
        const user = await getCurrentUser();
        if (!active) return;
        setCurrentUser(user);
      } catch {
        clearTokens();
        if (active) router.replace("/");
      } finally {
        if (active) setIsCheckingAuth(false);
      }
    }
    verifyAdmin();
    return () => {
      active = false;
    };
  }, [router]);

  const isManager = currentUser?.role === UserRole.MANAGER;

  const {
    data: pendingRefunds = [],
    isLoading: isLoadingRefunds,
    refetch: refetchRefunds,
  } = useQuery({
    queryKey: ["admin", "pending-refunds"],
    queryFn: fetchPendingRefunds,
    enabled: Boolean(isManager),
  });

  const {
    data: orders = [],
    isLoading: isLoadingOrders,
    refetch: refetchOrders,
  } = useQuery({
    queryKey: ["admin", "orders"],
    queryFn: fetchOrders,
    enabled: Boolean(isManager),
  });

  const {
    data: tickets = [],
    isLoading: isLoadingTickets,
    refetch: refetchTickets,
  } = useQuery({
    queryKey: ["admin", "tickets"],
    queryFn: fetchAllTickets,
    enabled: Boolean(isManager),
  });

  const ordersByStatus = useMemo(
    () => groupBy(orders, (o) => o.status),
    [orders]
  );

  const ticketsByCategory = useMemo(
    () => groupBy(tickets, (t) => t.category),
    [tickets]
  );

  const handleApprove = async (refund: RefundRecord) => {
    setActionError(null);
    setBusyRefundId(refund.id);
    try {
      await approveRefund(refund.id);
      await queryClient.invalidateQueries({ queryKey: ["admin"] });
      await queryClient.invalidateQueries({ queryKey: ["orders"] });
    } catch (err: any) {
      setActionError(err?.message || "Failed to approve refund.");
    } finally {
      setBusyRefundId(null);
    }
  };

  const handleReject = async (refund: RefundRecord) => {
    const reason = denialReason.trim() || "Rejected by manager in Admin Panel";
    setActionError(null);
    setBusyRefundId(refund.id);
    try {
      await rejectRefund(refund.id, reason);
      setRejectingId(null);
      setDenialReason("");
      await queryClient.invalidateQueries({ queryKey: ["admin"] });
      await queryClient.invalidateQueries({ queryKey: ["orders"] });
    } catch (err: any) {
      setActionError(err?.message || "Failed to reject refund.");
    } finally {
      setBusyRefundId(null);
    }
  };

  const handleTicketStatusChange = async (ticket: Ticket, status: TicketStatus) => {
    setActionError(null);
    setBusyTicketId(ticket.id);
    try {
      await updateTicketStatus(ticket.id, status);
      await queryClient.invalidateQueries({ queryKey: ["admin", "tickets"] });
      await queryClient.invalidateQueries({ queryKey: ["tickets"] });
    } catch (err: any) {
      setActionError(err?.message || "Failed to update ticket status.");
    } finally {
      setBusyTicketId(null);
    }
  };

  const handleOrderStatusChange = async (order: Order, status: OrderStatus) => {
    setActionError(null);
    setBusyOrderId(order.id);
    try {
      await updateOrderStatus(order.id, status);
      await queryClient.invalidateQueries({ queryKey: ["admin", "orders"] });
      await queryClient.invalidateQueries({ queryKey: ["orders"] });
    } catch (err: any) {
      setActionError(err?.message || "Failed to update order status.");
    } finally {
      setBusyOrderId(null);
    }
  };

  const handleAdvanceOrder = async (order: Order) => {
    setActionError(null);
    setBusyOrderId(order.id);
    try {
      await advanceOrderStatus(order.id);
      await queryClient.invalidateQueries({ queryKey: ["admin", "orders"] });
      await queryClient.invalidateQueries({ queryKey: ["orders"] });
    } catch (err: any) {
      setActionError(err?.message || "Failed to simulate next carrier scan.");
    } finally {
      setBusyOrderId(null);
    }
  };

  const handleLogout = async () => {
    await logout();
    queryClient.clear();
    router.replace("/");
  };

  if (isCheckingAuth) {
    return (
      <div className="min-h-screen w-full flex flex-col items-center justify-center bg-background gap-3 text-muted-foreground">
        <Loader2 className="w-6 h-6 animate-spin text-primary" />
        <span className="text-xs">Verifying admin access...</span>
      </div>
    );
  }

  if (!currentUser || !isManager) {
    return (
      <div className="min-h-screen w-full flex items-center justify-center bg-background p-4">
        <Card className="max-w-md w-full border-destructive/40">
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2 text-destructive">
              <ShieldAlert className="w-5 h-5" />
              Admin Access Required
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-xs text-muted-foreground">
            <p>
              Only seeded <strong>MANAGER</strong> accounts can access the Admin Panel.
            </p>
            <Link href="/">
              <Button size="sm" variant="outline" className="gap-1.5">
                <ArrowLeft className="w-3.5 h-3.5" />
                Back to Support Chat
              </Button>
            </Link>
          </CardContent>
        </Card>
      </div>
    );
  }

  const displayName =
    `${currentUser.first_name} ${currentUser.last_name}`.trim() || currentUser.username;

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Header */}
      <header className="h-14 border-b border-border bg-card/60 backdrop-blur-sm px-6 flex items-center justify-between sticky top-0 z-10">
        <div className="flex items-center gap-3">
          <Link href="/">
            <Button variant="ghost" size="sm" className="text-xs h-8 gap-1.5">
              <ArrowLeft className="w-3.5 h-3.5" />
              Back to Chat
            </Button>
          </Link>
          <div className="h-5 w-[1px] bg-border" />
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-primary" />
            <h1 className="text-sm font-bold tracking-tight">Admin &amp; Manager Panel</h1>
            <Badge variant="default" className="text-[10px]">
              {currentUser.role}
            </Badge>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span className="hidden sm:inline text-xs text-muted-foreground">
            Signed in as <strong className="text-foreground">{displayName}</strong>
          </span>
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              refetchRefunds();
              refetchOrders();
              refetchTickets();
            }}
            className="text-xs h-8 gap-1.5"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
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

      {/* Main Content */}
      <main className="flex-1 max-w-6xl w-full mx-auto p-6 space-y-6">
        {/* Tabs */}
        <div className="flex flex-wrap items-center gap-2 border-b border-border pb-3">
          <Button
            variant={activeTab === AdminTab.PENDING_REFUNDS ? "default" : "outline"}
            size="sm"
            onClick={() => setActiveTab(AdminTab.PENDING_REFUNDS)}
            className="text-xs gap-2"
          >
            <ShieldAlert className="w-3.5 h-3.5" />
            Pending Refunds ({pendingRefunds.length})
          </Button>
          <Button
            variant={activeTab === AdminTab.ORDERS ? "default" : "outline"}
            size="sm"
            onClick={() => setActiveTab(AdminTab.ORDERS)}
            className="text-xs gap-2"
          >
            <Package className="w-3.5 h-3.5" />
            All Orders ({orders.length})
          </Button>
          <Button
            variant={activeTab === AdminTab.TICKETS ? "default" : "outline"}
            size="sm"
            onClick={() => setActiveTab(AdminTab.TICKETS)}
            className="text-xs gap-2"
          >
            <TicketIcon className="w-3.5 h-3.5" />
            All Tickets ({tickets.length})
          </Button>
        </div>

        {actionError && (
          <div className="p-3 rounded-lg bg-destructive/10 border border-destructive/30 text-destructive text-xs">
            {actionError}
          </div>
        )}

        {/* Tab 1: Pending Refunds */}
        {activeTab === AdminTab.PENDING_REFUNDS && (
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-base">
                Refund Requests Pending Manager Approval
              </CardTitle>
            </CardHeader>
            <CardContent>
              {isLoadingRefunds ? (
                <div className="flex items-center gap-2 py-6 text-xs text-muted-foreground">
                  <Loader2 className="w-4 h-4 animate-spin text-primary" />
                  Loading pending refunds...
                </div>
              ) : pendingRefunds.length === 0 ? (
                <p className="text-xs text-muted-foreground py-6 italic">
                  No refund requests are currently awaiting approval.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-border text-left text-muted-foreground">
                        <th className="py-2.5 pr-4 font-semibold">Order</th>
                        <th className="py-2.5 pr-4 font-semibold">Amount</th>
                        <th className="py-2.5 pr-4 font-semibold">Reason</th>
                        <th className="py-2.5 pr-4 font-semibold">Requested</th>
                        <th className="py-2.5 text-right font-semibold">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border/60">
                      {pendingRefunds.map((refund) => {
                        const isBusy = busyRefundId === refund.id;
                        const isRejecting = rejectingId === refund.id;
                        return (
                          <tr key={refund.id} className="align-top">
                            <td className="py-3 pr-4 font-mono font-semibold">
                              {refund.order_number || refund.order_id}
                            </td>
                            <td className="py-3 pr-4 font-mono font-bold">
                              {typeof refund.amount === "number"
                                ? `$${refund.amount.toFixed(2)}`
                                : "—"}
                            </td>
                            <td className="py-3 pr-4 max-w-md text-muted-foreground">
                              {refund.reason}
                            </td>
                            <td className="py-3 pr-4 text-muted-foreground whitespace-nowrap">
                              {new Date(refund.created_at).toLocaleString()}
                            </td>
                            <td className="py-3 text-right">
                              {isRejecting ? (
                                <div className="flex items-center justify-end gap-1.5">
                                  <Input
                                    value={denialReason}
                                    onChange={(e) => setDenialReason(e.target.value)}
                                    placeholder="Rejection reason..."
                                    className="h-7 w-48 text-xs"
                                    disabled={isBusy}
                                  />
                                  <Button
                                    size="sm"
                                    variant="destructive"
                                    className="h-7 text-xs"
                                    disabled={isBusy}
                                    onClick={() => handleReject(refund)}
                                  >
                                    Confirm
                                  </Button>
                                  <Button
                                    size="sm"
                                    variant="ghost"
                                    className="h-7 text-xs"
                                    disabled={isBusy}
                                    onClick={() => {
                                      setRejectingId(null);
                                      setDenialReason("");
                                    }}
                                  >
                                    Cancel
                                  </Button>
                                </div>
                              ) : (
                                <div className="flex items-center justify-end gap-2">
                                  <Button
                                    size="sm"
                                    className="h-7 text-xs gap-1 bg-emerald-600 hover:bg-emerald-700 text-white"
                                    disabled={isBusy}
                                    onClick={() => handleApprove(refund)}
                                  >
                                    {isBusy ? (
                                      <Loader2 className="w-3 h-3 animate-spin" />
                                    ) : (
                                      <Check className="w-3 h-3" />
                                    )}
                                    Approve
                                  </Button>
                                  <Button
                                    size="sm"
                                    variant="destructive"
                                    className="h-7 text-xs gap-1"
                                    disabled={isBusy}
                                    onClick={() => setRejectingId(refund.id)}
                                  >
                                    <X className="w-3 h-3" />
                                    Reject
                                  </Button>
                                </div>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {/* Tab 2: Orders Grouped by Status */}
        {activeTab === AdminTab.ORDERS && (
          <div className="space-y-5">
            {isLoadingOrders ? (
              <div className="flex items-center gap-2 py-6 text-xs text-muted-foreground">
                <Loader2 className="w-4 h-4 animate-spin text-primary" />
                Loading orders...
              </div>
            ) : orders.length === 0 ? (
              <p className="text-xs text-muted-foreground italic">No orders found.</p>
            ) : (
              Object.values(OrderStatus).map((statusKey) => {
                const group = ordersByStatus[statusKey] || [];
                if (group.length === 0) return null;
                return (
                  <Card key={statusKey}>
                    <CardHeader className="pb-3 flex flex-row items-center justify-between">
                      <CardTitle className="text-sm flex items-center gap-2">
                        <Badge variant="outline">{statusKey}</Badge>
                        <span className="text-xs text-muted-foreground font-normal">
                          {group.length} order{group.length === 1 ? "" : "s"}
                        </span>
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="overflow-x-auto rounded-lg border border-border/70">
                        <table className="w-full text-xs border-collapse">
                          <thead>
                            <tr className="border-b border-border bg-muted/50 text-left text-muted-foreground">
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Order #</th>
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Customer</th>
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Items</th>
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Tracking</th>
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Total</th>
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Date</th>
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Refund</th>
                              <th className="py-2 px-3 text-right font-semibold">Fulfillment</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-border/60">
                            {group.map((order: Order) => (
                              <tr key={order.id} className="hover:bg-muted/20">
                                <td className="py-2.5 px-3 font-mono font-semibold border-r border-border/50 whitespace-nowrap">
                                  {order.order_number || order.id}
                                </td>
                                <td className="py-2.5 px-3 font-medium text-foreground border-r border-border/50 whitespace-nowrap">
                                  {order.customer_name || order.customer_id || "—"}
                                </td>
                                <td className="py-2.5 px-3 text-muted-foreground border-r border-border/50">
                                  {order.items
                                    .map((i) => `${i.quantity}x ${i.product_name}`)
                                    .join(", ")}
                                </td>
                                <td className="py-2.5 px-3 font-mono text-[11px] border-r border-border/50 whitespace-nowrap">
                                  {order.carrier} · {order.tracking_number}
                                </td>
                                <td className="py-2.5 px-3 font-mono font-bold border-r border-border/50 whitespace-nowrap">
                                  ${order.total_amount.toFixed(2)} {order.currency}
                                </td>
                                <td className="py-2.5 px-3 text-muted-foreground border-r border-border/50 whitespace-nowrap">
                                  {new Date(order.created_at).toLocaleDateString()}
                                </td>
                                <td className="py-2.5 px-3 border-r border-border/50 whitespace-nowrap">
                                  {order.refunds && order.refunds.length > 0 ? (
                                    <Badge variant="secondary" className="text-[10px]">
                                      {order.refunds[0].status}
                                    </Badge>
                                  ) : (
                                    <span className="text-muted-foreground">—</span>
                                  )}
                                </td>
                                <td className="py-2.5 px-3 text-right whitespace-nowrap">
                                  <div className="inline-flex items-center gap-1.5">
                                    <select
                                      value={order.status}
                                      disabled={busyOrderId === order.id}
                                      onChange={(e) =>
                                        handleOrderStatusChange(
                                          order,
                                          e.target.value as OrderStatus
                                        )
                                      }
                                      className="rounded-md border border-input bg-background px-2 py-1 text-xs font-medium"
                                    >
                                      {Object.values(OrderStatus).map((st) => (
                                        <option key={st} value={st}>
                                          {st}
                                        </option>
                                      ))}
                                    </select>
                                    {(order.status === OrderStatus.PROCESSING ||
                                      order.status === OrderStatus.SHIPPED ||
                                      order.status === OrderStatus.IN_TRANSIT) && (
                                      <Button
                                        size="sm"
                                        variant="outline"
                                        disabled={busyOrderId === order.id}
                                        onClick={() => handleAdvanceOrder(order)}
                                        className="h-7 px-2 text-[11px] gap-1"
                                        title="Simulate next courier scan"
                                      >
                                        <Truck className="w-3 h-3" />
                                        Next Scan
                                      </Button>
                                    )}
                                  </div>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </CardContent>
                  </Card>
                );
              })
            )}
          </div>
        )}

        {/* Tab 3: Support Tickets Grouped by Category */}
        {activeTab === AdminTab.TICKETS && (
          <div className="space-y-5">
            {isLoadingTickets ? (
              <div className="flex items-center gap-2 py-6 text-xs text-muted-foreground">
                <Loader2 className="w-4 h-4 animate-spin text-primary" />
                Loading tickets...
              </div>
            ) : tickets.length === 0 ? (
              <p className="text-xs text-muted-foreground italic">No support tickets found.</p>
            ) : (
              Object.values(TicketCategory).map((categoryKey) => {
                const group = ticketsByCategory[categoryKey] || [];
                if (group.length === 0) return null;
                return (
                  <Card key={categoryKey}>
                    <CardHeader className="pb-3 flex flex-row items-center justify-between">
                      <CardTitle className="text-sm flex items-center gap-2">
                        <Badge variant="outline">{categoryKey}</Badge>
                        <span className="text-xs text-muted-foreground font-normal">
                          {group.length} ticket{group.length === 1 ? "" : "s"}
                        </span>
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="overflow-x-auto rounded-lg border border-border/70">
                        <table className="w-full text-xs border-collapse">
                          <thead>
                            <tr className="border-b border-border bg-muted/40 text-left text-muted-foreground">
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Ticket #</th>
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Customer</th>
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Subject</th>
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Urgency</th>
                              <th className="py-2 px-3 font-semibold border-r border-border/50">Date</th>
                              <th className="py-2 px-3 text-right font-semibold">Status</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-border/60">
                            {group.map((ticket: Ticket) => (
                              <tr key={ticket.id} className="hover:bg-muted/20">
                                <td className="py-2.5 px-3 font-mono font-semibold border-r border-border/50 whitespace-nowrap">
                                  {ticket.ticket_number}
                                </td>
                                <td className="py-2.5 px-3 text-muted-foreground border-r border-border/50 whitespace-nowrap">
                                  {ticket.customer_name || ticket.customer_id || "—"}
                                </td>
                                <td className="py-2.5 px-3 border-r border-border/50">
                                  <div className="font-medium text-foreground">
                                    {ticket.subject}
                                  </div>
                                  <div className="text-[11px] text-muted-foreground truncate max-w-md">
                                    {ticket.description}
                                  </div>
                                </td>
                                <td className="py-2.5 px-3 border-r border-border/50 whitespace-nowrap">
                                  <Badge variant="secondary" className="text-[10px]">
                                    {ticket.urgency}
                                  </Badge>
                                </td>
                                <td className="py-2.5 px-3 text-muted-foreground border-r border-border/50 whitespace-nowrap">
                                  {new Date(ticket.created_at).toLocaleDateString()}
                                </td>
                                <td className="py-2.5 px-3 text-right whitespace-nowrap">
                                  <select
                                    value={ticket.status}
                                    disabled={busyTicketId === ticket.id}
                                    onChange={(e) =>
                                      handleTicketStatusChange(
                                        ticket,
                                        e.target.value as TicketStatus
                                      )
                                    }
                                    className="rounded-md border border-input bg-background px-2 py-1 text-xs font-medium"
                                  >
                                    {Object.values(TicketStatus).map((st) => (
                                      <option key={st} value={st}>
                                        {st}
                                      </option>
                                    ))}
                                  </select>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </CardContent>
                  </Card>
                );
              })
            )}
          </div>
        )}
      </main>
    </div>
  );
}

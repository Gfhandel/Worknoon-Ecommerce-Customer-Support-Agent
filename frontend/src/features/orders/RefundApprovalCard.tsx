import React, { useState } from "react";
import { ShieldAlert, Check, X, Edit3, Lock } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { AuthUser, UserRole } from "@/lib/types";

interface RefundApprovalCardProps {
  metadata: {
    action: string;
    order_id: string;
    amount: number;
    reason: string;
    required_role?: string;
    customer_id?: string;
  };
  currentUser: AuthUser;
  onDecide: (decision: { approved: boolean; override_args?: Record<string, any>; denial_reason?: string }) => void;
  disabled?: boolean;
}

export function RefundApprovalCard({
  metadata,
  currentUser,
  onDecide,
  disabled = false,
}: RefundApprovalCardProps) {
  const isManager = currentUser.role === UserRole.MANAGER;
  const [isEditing, setIsEditing] = useState(false);
  const [editedAmount, setEditedAmount] = useState<number>(metadata.amount);
  const [denialReason, setDenialReason] = useState("");
  const [showDenyInput, setShowDenyInput] = useState(false);

  const handleApprove = () => {
    onDecide({
      approved: true,
      override_args: {
        order_id: metadata.order_id,
        amount: editedAmount,
        reason: metadata.reason,
      },
    });
  };

  const handleDeny = () => {
    onDecide({
      approved: false,
      denial_reason: denialReason || "Denied by Manager",
    });
  };

  return (
    <Card className="my-3 border-amber-500/40 bg-amber-500/5 dark:bg-amber-950/20 shadow-md max-w-lg">
      <CardHeader className="p-4 pb-2 border-b border-amber-500/20">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="p-1.5 rounded-md bg-amber-500/20 text-amber-600 dark:text-amber-400">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <div>
              <CardTitle className="text-sm font-semibold text-amber-900 dark:text-amber-200">
                Manager Approval Required
              </CardTitle>
              <span className="text-[11px] text-amber-700/80 dark:text-amber-400/80">
                Action: {metadata.action} ({metadata.order_id})
              </span>
            </div>
          </div>
          <Badge variant="warning">HITL Gate</Badge>
        </div>
      </CardHeader>
      <CardContent className="p-4 space-y-3 text-xs">
        <div className="rounded bg-background/80 p-3 space-y-2 border border-border/50">
          <div className="flex justify-between items-center">
            <span className="text-muted-foreground">Order ID:</span>
            <span className="font-mono font-semibold">{metadata.order_id}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-muted-foreground">Requested Refund:</span>
            {isEditing ? (
              <div className="flex items-center gap-1">
                <span className="text-muted-foreground">$</span>
                <Input
                  type="number"
                  value={editedAmount}
                  onChange={(e) => setEditedAmount(parseFloat(e.target.value) || 0)}
                  className="h-7 w-24 text-xs font-mono"
                  step="0.01"
                />
              </div>
            ) : (
              <span className="font-mono font-bold text-sm text-foreground">
                ${editedAmount.toFixed(2)} USD
              </span>
            )}
          </div>
          <div className="flex justify-between items-start pt-1 border-t border-border/40">
            <span className="text-muted-foreground">Reason:</span>
            <span className="text-right text-foreground max-w-[240px] italic">
              &ldquo;{metadata.reason}&rdquo;
            </span>
          </div>
        </div>

        {!isManager && (
          <div className="flex items-center gap-2 p-2.5 rounded bg-amber-500/10 text-amber-800 dark:text-amber-300 border border-amber-500/20 text-[11px]">
            <Lock className="w-4 h-4 shrink-0 text-amber-600" />
            <span>
              Your current account role is <strong>{currentUser.role}</strong>. Sign in as a <strong>MANAGER</strong> to review and approve this request.
            </span>
          </div>
        )}

        {isManager && showDenyInput && (
          <div className="space-y-1.5 pt-1">
            <span className="text-[11px] text-muted-foreground">Specify reason for denial:</span>
            <Input
              placeholder="e.g., Return window expired, policy exception not granted"
              value={denialReason}
              onChange={(e) => setDenialReason(e.target.value)}
              className="text-xs h-8"
            />
          </div>
        )}
      </CardContent>

      {isManager && (
        <CardFooter className="p-3 pt-2 bg-muted/20 border-t border-amber-500/20 flex flex-wrap gap-2 justify-end">
          {!showDenyInput ? (
            <>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setIsEditing(!isEditing)}
                disabled={disabled}
                className="h-8 text-xs gap-1"
              >
                <Edit3 className="w-3.5 h-3.5" />
                {isEditing ? "Save Amount" : "Edit Amount"}
              </Button>
              <Button
                variant="destructive"
                size="sm"
                onClick={() => setShowDenyInput(true)}
                disabled={disabled}
                className="h-8 text-xs gap-1"
              >
                <X className="w-3.5 h-3.5" />
                Deny
              </Button>
              <Button
                variant="default"
                size="sm"
                onClick={handleApprove}
                disabled={disabled}
                className="h-8 text-xs gap-1 bg-emerald-600 hover:bg-emerald-700 text-white"
              >
                <Check className="w-3.5 h-3.5" />
                Approve Refund
              </Button>
            </>
          ) : (
            <>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowDenyInput(false)}
                disabled={disabled}
                className="h-8 text-xs"
              >
                Cancel
              </Button>
              <Button
                variant="destructive"
                size="sm"
                onClick={handleDeny}
                disabled={disabled}
                className="h-8 text-xs gap-1"
              >
                Confirm Denial
              </Button>
            </>
          )}
        </CardFooter>
      )}
    </Card>
  );
}

import React from "react";
import { UserCheck, Clock, ShieldCheck, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";

interface EscalationBannerProps {
  ticketId?: string;
  queuePosition?: number;
  estMinutes?: number;
  onDismiss?: () => void;
}

export function EscalationBanner({
  ticketId = "TK-102",
  queuePosition = 2,
  estMinutes = 15,
  onDismiss,
}: EscalationBannerProps) {
  return (
    <div className="relative flex items-center justify-between gap-3 px-4 py-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-900 dark:text-emerald-200 text-xs shadow-sm mb-3">
      <div className="flex items-center gap-2.5">
        <div className="p-1 rounded-full bg-emerald-500/20 text-emerald-600 dark:text-emerald-400">
          <UserCheck className="w-4 h-4" />
        </div>
        <div className="space-y-0.5">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-xs">Human Specialist Assigned</span>
            <Badge variant="success" className="text-[10px] py-0 px-1.5 h-4">
              Ticket {ticketId}
            </Badge>
          </div>
          <div className="flex items-center gap-3 text-[11px] text-emerald-700/80 dark:text-emerald-400/80">
            <span className="flex items-center gap-1">
              <Clock className="w-3 h-3" /> Queue Position: #{queuePosition}
            </span>
            <span>•</span>
            <span>Est. Response: ~{estMinutes} mins</span>
          </div>
        </div>
      </div>
      {onDismiss && (
        <button
          onClick={onDismiss}
          className="text-emerald-700/60 hover:text-emerald-900 dark:hover:text-emerald-200"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      )}
    </div>
  );
}

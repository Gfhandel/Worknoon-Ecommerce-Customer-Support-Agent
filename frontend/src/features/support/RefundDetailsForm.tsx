import React, { useState } from "react";
import { ClipboardList, Send, CheckCircle2 } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

interface RefundDetailsFormProps {
  metadata: {
    widget: string;
    order_id: string;
    fields?: string[];
    instructions?: string;
  };
  onSubmit: (formData: Record<string, any>) => void;
  disabled?: boolean;
}

export function RefundDetailsForm({
  metadata,
  onSubmit,
  disabled = false,
}: RefundDetailsFormProps) {
  const [itemCondition, setItemCondition] = useState("Damaged in transit");
  const [reason, setReason] = useState("");
  const [photosAttached, setPhotosAttached] = useState(true);
  const [isSubmitted, setIsSubmitted] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!reason.trim()) return;
    setIsSubmitted(true);
    onSubmit({
      item_condition: itemCondition,
      damage_reason: reason,
      photos_attached: photosAttached,
    });
  };

  if (isSubmitted) {
    return (
      <Card className="my-3 border-emerald-500/30 bg-emerald-500/5 shadow-sm max-w-md p-4">
        <div className="flex items-center gap-2 text-emerald-700 dark:text-emerald-400 text-xs">
          <CheckCircle2 className="w-4 h-4" />
          <span>Return details submitted for <strong>{metadata.order_id}</strong>.</span>
        </div>
      </Card>
    );
  }

  return (
    <Card className="my-3 border-primary/30 bg-primary/5 shadow-md max-w-md">
      <CardHeader className="p-4 pb-2 border-b border-primary/20">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="p-1.5 rounded-md bg-primary/20 text-primary">
              <ClipboardList className="w-4 h-4" />
            </div>
            <div>
              <CardTitle className="text-sm font-semibold">
                Return Information Required
              </CardTitle>
              <span className="text-[11px] text-muted-foreground">
                Target Order: {metadata.order_id}
              </span>
            </div>
          </div>
          <Badge variant="outline" className="text-[10px]">
            CallDeferred
          </Badge>
        </div>
      </CardHeader>
      <form onSubmit={handleSubmit}>
        <CardContent className="p-4 space-y-3 text-xs">
          {metadata.instructions && (
            <p className="text-muted-foreground text-[11px] leading-relaxed">
              {metadata.instructions}
            </p>
          )}

          <div className="space-y-1">
            <label className="font-medium text-foreground">Condition of Item:</label>
            <select
              value={itemCondition}
              onChange={(e) => setItemCondition(e.target.value)}
              className="w-full rounded-md border border-input bg-background px-3 py-1.5 text-xs text-foreground shadow-sm focus:outline-none focus:ring-1 focus:ring-ring"
              disabled={disabled}
            >
              <option value="Damaged in transit">Damaged in transit</option>
              <option value="Defective / does not power on">Defective / does not power on</option>
              <option value="Wrong item received">Wrong item received</option>
              <option value="Unopened / no longer needed">Unopened / no longer needed</option>
            </select>
          </div>

          <div className="space-y-1">
            <label className="font-medium text-foreground">Detailed Problem Description:</label>
            <textarea
              placeholder="Describe visible damage, cracked glass, or missing components..."
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="w-full rounded-md border border-input bg-background p-2 text-xs text-foreground shadow-sm focus:outline-none focus:ring-1 focus:ring-ring min-h-[60px]"
              required
              disabled={disabled}
            />
          </div>

          <div className="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="photos"
              checked={photosAttached}
              onChange={(e) => setPhotosAttached(e.target.checked)}
              className="rounded border-input text-primary focus:ring-ring h-3.5 w-3.5"
              disabled={disabled}
            />
            <label htmlFor="photos" className="text-muted-foreground text-[11px] cursor-pointer">
              I have photos of the packaging and damage ready for verification
            </label>
          </div>
        </CardContent>

        <CardFooter className="p-3 pt-0 flex justify-end border-t border-primary/20 bg-background/20">
          <Button
            type="submit"
            size="sm"
            className="text-xs h-8"
            disabled={disabled || !reason.trim()}
          >
            <Send className="w-3.5 h-3.5 mr-1" /> Submit Return Claim
          </Button>
        </CardFooter>
      </form>
    </Card>
  );
}

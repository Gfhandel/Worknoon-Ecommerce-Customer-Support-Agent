import React from "react";
import { Package, Truck, ExternalLink, Calendar, MapPin } from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { OrderStatus } from "@/lib/types";

interface OrderItemDisplay {
  id?: string;
  product_name: string;
  quantity: number;
  unit_price?: number;
  subtotal?: number;
}

interface OrderCardProps {
  order: {
    id: string;
    carrier: string;
    tracking_number: string;
    status: string;
    items?: Array<OrderItemDisplay | string>;
    estimated_delivery?: string;
    tracking_url?: string;
  };
}

export function OrderCard({ order }: OrderCardProps) {
  const isDelivered = order.status === OrderStatus.DELIVERED;
  const isInTransit = order.status === OrderStatus.IN_TRANSIT || order.status === OrderStatus.SHIPPED;

  return (
    <Card className="my-2 border-border/80 shadow-sm bg-card/60 backdrop-blur-sm max-w-md">
      <CardHeader className="p-4 pb-2 border-b border-border/40">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="p-1.5 rounded-md bg-blue-500/10 text-blue-600 dark:text-blue-400">
              <Package className="w-4 h-4" />
            </div>
            <div>
              <CardTitle className="text-sm font-semibold tracking-tight">{order.id}</CardTitle>
              <span className="text-[11px] text-muted-foreground flex items-center gap-1">
                <Truck className="w-3 h-3" /> {order.carrier}
              </span>
            </div>
          </div>
          <Badge
            variant={
              isDelivered
                ? "success"
                : isInTransit
                ? "default"
                : "secondary"
            }
          >
            {order.status}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="p-4 pt-3 space-y-3 text-xs">
        <div className="rounded bg-muted/40 p-2.5 space-y-1.5 border border-border/30">
          <div className="flex justify-between items-center">
            <span className="text-muted-foreground">Tracking Number:</span>
            <span className="font-mono font-medium">{order.tracking_number}</span>
          </div>
          {order.estimated_delivery && (
            <div className="flex justify-between items-center">
              <span className="text-muted-foreground flex items-center gap-1">
                <Calendar className="w-3 h-3" /> Estimated Delivery:
              </span>
              <span className="font-semibold text-foreground">{order.estimated_delivery}</span>
            </div>
          )}
        </div>

        {order.items && order.items.length > 0 && (
          <div className="space-y-1">
            <span className="text-[11px] text-muted-foreground font-medium">Shipped Items:</span>
            <ul className="list-disc list-inside text-muted-foreground space-y-0.5">
              {order.items.map((item, idx) => (
                <li key={idx} className="truncate">
                  {typeof item === "string"
                    ? item
                    : `${item.quantity}x ${item.product_name}`}
                </li>
              ))}
            </ul>
          </div>
        )}

        {order.tracking_url && (
          <a
            href={order.tracking_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 text-xs text-primary hover:underline font-medium pt-1"
          >
            View Live Tracking Carrier Update <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </CardContent>
    </Card>
  );
}

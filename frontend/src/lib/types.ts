export enum UserRole {
  CUSTOMER = "CUSTOMER",
  MANAGER = "MANAGER",
  SUPPORT_AGENT = "SUPPORT_AGENT",
}

export enum AuthMode {
  LOGIN = "LOGIN",
  SIGNUP = "SIGNUP",
}

export enum SeparatorOrientation {
  HORIZONTAL = "horizontal",
  VERTICAL = "vertical",
}

export interface AuthUser {
  id: string;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: UserRole;
  verified_at?: string | null;
  suspended_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface SignupPayload {
  first_name: string;
  last_name: string;
  username: string;
  email: string;
  password: string;
}

export interface LoginResponse {
  message: string;
  access_token: string;
  refresh_token: string;
  user: AuthUser;
}

export interface SignupResponse {
  message: string;
  data: {
    email: string;
  };
}

export enum MessageRole {
  USER = "USER",
  ASSISTANT = "ASSISTANT",
  SYSTEM = "SYSTEM",
}

export enum ToolExecutionStatus {
  COMPLETED = "COMPLETED",
  APPROVAL_REQUIRED = "APPROVAL_REQUIRED",
  CALL_DEFERRED = "CALL_DEFERRED",
  FAILED = "FAILED",
}

export enum HITLType {
  APPROVAL_REQUIRED = "APPROVAL_REQUIRED",
  CALL_DEFERRED = "CALL_DEFERRED",
}

export enum HITLStatus {
  PENDING = "PENDING",
  APPROVED = "APPROVED",
  DENIED = "DENIED",
  COMPLETED = "COMPLETED",
}

export enum SSEEventType {
  THREAD_INIT = "THREAD_INIT",
  TOOL_CALL = "TOOL_CALL",
  HITL_REQUIRED = "HITL_REQUIRED",
  TEXT_DELTA = "TEXT_DELTA",
  DONE = "DONE",
  ERROR = "ERROR",
}

export enum ActionType {
  ISSUE_REFUND = "ISSUE_REFUND",
}

export enum DeferredWidget {
  REFUND_DETAILS_FORM = "REFUND_DETAILS_FORM",
}

export enum ToolName {
  LOOKUP_ORDER = "lookup_order",
  REQUEST_HUMAN_ESCALATION = "request_human_escalation",
}

export interface ToolExecutionBadge {
  tool_name: string;
  args: Record<string, any>;
  output?: any;
  status: ToolExecutionStatus;
}

export interface HITLAction {
  type: HITLType;
  metadata: Record<string, any>;
  status: HITLStatus;
}

export interface Message {
  id: string;
  thread_id: string;
  role: MessageRole;
  content: string;
  tool_calls: ToolExecutionBadge[];
  hitl_action?: HITLAction | null;
  created_at: string;
}

export interface OrderItem {
  id: string;
  product_id: string;
  product_name: string;
  quantity: number;
  unit_price: number;
  subtotal: number;
}

export enum OrderStatus {
  PROCESSING = "PROCESSING",
  SHIPPED = "SHIPPED",
  IN_TRANSIT = "IN_TRANSIT",
  DELIVERED = "DELIVERED",
  REFUNDED = "REFUNDED",
}

export interface Order {
  id: string;
  order_number: string;
  user_id: string;
  status: OrderStatus;
  total_amount: number;
  currency: string;
  carrier: string;
  tracking_number: string;
  tracking_url?: string;
  estimated_delivery?: string;
  items: OrderItem[];
  refunds?: RefundRecord[];
  customer_id?: string;
  customer_name?: string | null;
  created_at: string;
}

export enum RefundStatus {
  PENDING_APPROVAL = "PENDING_APPROVAL",
  PROCESSED = "PROCESSED",
  REJECTED = "REJECTED",
}

export interface RefundRecord {
  id: string;
  order_id: string;
  order_number?: string | null;
  amount?: number | null;
  reason: string;
  status: RefundStatus;
  approved_by?: string | null;
  rejection_reason?: string | null;
  auto_approved: boolean;
  stripe_refund_id?: string | null;
  created_at: string;
}

export enum AdminTab {
  PENDING_REFUNDS = "PENDING_REFUNDS",
  ORDERS = "ORDERS",
  TICKETS = "TICKETS",
}

export enum UploadMode {
  FILE = "file",
  TEXT = "text",
}

export enum TicketCategory {
  GENERAL_SUPPORT = "GENERAL_SUPPORT",
  REFUNDS = "REFUNDS",
  HARDWARE = "HARDWARE",
  SHIPPING = "SHIPPING",
  ACCOUNT = "ACCOUNT",
  HUMAN_ESCALATION = "HUMAN_ESCALATION",
}

export enum TicketStatus {
  OPEN = "OPEN",
  IN_PROGRESS = "IN_PROGRESS",
  ESCALATED = "ESCALATED",
  RESOLVED = "RESOLVED",
}

export enum TicketUrgency {
  LOW = "LOW",
  MEDIUM = "MEDIUM",
  HIGH = "HIGH",
  CRITICAL = "CRITICAL",
}

export interface Ticket {
  id: string;
  ticket_number: string;
  user_id?: string;
  customer_id?: string;
  customer_name?: string | null;
  order_id?: string;
  subject: string;
  category: TicketCategory;
  description: string;
  urgency: TicketUrgency;
  status: TicketStatus;
  assigned_agent?: string;
  created_at: string;
}

from typing import Any, Dict, List, Optional, Sequence, Union
from pydantic_ai import Agent, DeferredToolRequests, UsageLimits
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)

from app.core.config import settings
from app.core.database import get_session
from app.core.deps import SupportDeps
from app.modules.copilot.enums import ToolName
from app.modules.copilot.schemas import (
    ApprovalDecision,
    FormSubmission,
)
from app.modules.threads.enums import HITLStatus, HITLType, MessageRole, ToolExecutionStatus
from app.modules.threads.schemas import MessageDTO
from app.modules.knowledge_base.toolset import kb_toolset
from app.modules.orders.repository import OrderRepository
from app.modules.orders.service import OrderService
from app.modules.orders.toolset import orders_toolset
from app.modules.products.toolset import products_toolset
from app.modules.refunds.repository import RefundRepository
from app.modules.refunds.service import RefundService
from app.modules.refunds.toolset import refunds_toolset
from app.modules.support.toolset import support_toolset
from app.modules.copilot.system_prompt import SYSTEM_PROMPT


def create_agent() -> Agent[SupportDeps, Union[str, DeferredToolRequests]]:
    """Build the Pydantic AI agent with all e-commerce domain toolsets attached."""
    # Allow both normal text replies (str) and paused HITL gates (DeferredToolRequests)
    return Agent(
        settings.active_model,
        deps_type=SupportDeps,
        output_type=[str, DeferredToolRequests],
        system_prompt=SYSTEM_PROMPT,
        toolsets=[
            products_toolset,
            orders_toolset,
            refunds_toolset,
            kb_toolset,
            support_toolset,
        ],
    )

support_copilot_agent = create_agent()

def _extract_tool_calls(messages: Sequence[ModelMessage]) -> List[Dict[str, Any]]:
    """Build UI tool-badge records by pairing each tool call with its return output."""
    calls_by_id: Dict[str, Dict[str, Any]] = {}
    tool_calls: List[Dict[str, Any]] = []

    for msg in messages:
        for part in msg.parts:
            if isinstance(part, ToolCallPart):
                badge = {
                    "tool_name": part.tool_name,
                    "args": part.args_as_dict(),
                    "output": None,
                    "status": ToolExecutionStatus.COMPLETED.value,
                }
                if part.tool_call_id:
                    calls_by_id[part.tool_call_id] = badge
                tool_calls.append(badge)
            elif isinstance(part, ToolReturnPart) and part.tool_call_id in calls_by_id:
                calls_by_id[part.tool_call_id]["output"] = part.content

    return tool_calls


def _build_hitl_pause(
    deferred: DeferredToolRequests,
    tool_calls: List[Dict[str, Any]],
) -> tuple[Dict[str, Any], str]:
    """Convert a paused Pydantic AI gate into an HITL payload and message for the UI."""
    if deferred.approvals:
        call = deferred.approvals[0]
        hitl_type = HITLType.APPROVAL_REQUIRED.value
        tool_status = ToolExecutionStatus.APPROVAL_REQUIRED.value
    elif deferred.calls:
        call = deferred.calls[0]
        hitl_type = HITLType.CALL_DEFERRED.value
        tool_status = ToolExecutionStatus.CALL_DEFERRED.value
    else:
        raise ValueError("DeferredToolRequests contained neither approvals nor deferred calls.")

    for tc in tool_calls:
        if tc["tool_name"] == call.tool_name:
            tc["status"] = tool_status

    metadata = dict(deferred.metadata.get(call.tool_call_id, {}))
    hitl_action = {
        "type": hitl_type,
        "metadata": metadata,
        "status": HITLStatus.PENDING.value,
    }

    order_id = metadata.get("order_id", "")
    if hitl_type == HITLType.APPROVAL_REQUIRED.value:
        amount = metadata.get("amount")
        amount_str = f"${float(amount):.2f}" if isinstance(amount, (int, float)) else "the requested amount"
        message = (
            f"### Refund Request Pending Approval\n\n"
            f"The requested refund of **{amount_str}** for order **{order_id}** exceeds the "
            f"**${settings.AUTO_APPROVE_REFUND_LIMIT:.2f} auto-approval threshold**. "
            f"It has been submitted for **Manager Review**."
        )
    else:
        message = (
            f"To process your return request for **{order_id}**, "
            f"please fill out the interactive return details form below."
        )

    return hitl_action, message


async def _handle_pre_approved_refund(
    decision: ApprovalDecision,
    deps: SupportDeps,
) -> Dict[str, Any]:
    """Execute an order refund after a manager approves it via POST /copilot/resume."""
    deps.assert_active_verified_account("issue refunds")
    override_args = decision.override_args or {}

    order_id = decision.order_id or override_args.get("order_id")
    if not order_id:
        raise ValueError("Missing required 'order_id' in approval decision.")

    reason = decision.reason or override_args.get("reason")
    if not reason:
        raise ValueError("Missing required 'reason' in approval decision.")

    async with get_session() as session:
        svc = RefundService(RefundRepository(session))
        refund = await svc.execute_refund(
            order_id=order_id,
            reason=reason,
            approved_by=deps.user_id,
            auto_approved=False,
        )

    stripe_info = (
        f"\n- **Stripe Refund ID**: `{refund.stripe_refund_id}` ({refund.stripe_status})"
        if refund.stripe_refund_id
        else ""
    )
    return {
        "content": (
            f"### Refund Approved and Processed\n\n"
            f"A refund of **${refund.amount:.2f}** has been processed for order **{order_id}**.\n\n"
            f"- **New Status**: `{refund.new_status.value}`\n"
            f"- **Approval**: Approved by Manager `{deps.user_id}`{stripe_info}"
        ),
        "tool_calls": [
            {
                "tool_name": ToolName.ISSUE_REFUND.value,
                "args": {"order_id": order_id, "reason": reason},
                "output": refund.model_dump(),
                "status": ToolExecutionStatus.COMPLETED.value,
            }
        ],
        "hitl_action": None,
    }


async def _handle_deferred_form(
    form_data: FormSubmission,
    deps: SupportDeps,
) -> Dict[str, Any]:
    """Confirm and record a customer's return form submitted via POST /copilot/resume."""
    if not form_data.data:
        raise ValueError("Submitted form_data.data cannot be empty.")

    async with get_session() as session:
        svc = OrderService(OrderRepository(session))
        order = await svc.get_order_by_id(order_id=form_data.order_id)

    submitted_lines = "\n".join(f"- **{k}**: {v}" for k, v in form_data.data.items())

    return {
        "content": (
            f"### Return Details Received for **{order.order_number}**\n\n"
            f"Thank you for submitting the required details:\n\n"
            f"{submitted_lines}\n\n"
            f"Your return claim for order **{order.order_number}** (${order.total_amount:.2f} {order.currency.value}) is now queued for review."
        ),
        "tool_calls": [
            {
                "tool_name": ToolName.REQUEST_REFUND_DETAILS_FORM.value,
                "args": {
                    "widget": form_data.widget.value,
                    "order_id": order.id,
                    "data": form_data.data,
                },
                "output": {"submitted": True, "order_id": order.id},
                "status": ToolExecutionStatus.COMPLETED.value,
            }
        ],
        "hitl_action": None,
    }


def _build_message_history(history: Optional[Sequence[MessageDTO]]) -> List[ModelMessage]:
    """Convert persisted thread messages into Pydantic AI ModelMessage history."""
    if not history:
        return []
        
    model_messages: List[ModelMessage] = []
    for msg in history:
        if not msg.content:
            continue
        if msg.role == MessageRole.USER:
            model_messages.append(ModelRequest(parts=[UserPromptPart(content=msg.content)]))
        elif msg.role == MessageRole.ASSISTANT:
            model_messages.append(ModelResponse(parts=[TextPart(content=msg.content)]))
    return model_messages


async def execute_agent_turn(
    prompt: str,
    deps: SupportDeps,
    pre_approved_action: Optional[ApprovalDecision] = None,
    form_data: Optional[FormSubmission] = None,
    message_history: Optional[Sequence[MessageDTO]] = None,
) -> Dict[str, Any]:
    """Run one copilot turn: either resume a paused HITL step or ask the AI agent."""
    if pre_approved_action is not None:
        return await _handle_pre_approved_refund(pre_approved_action, deps)
    if form_data is not None:
        return await _handle_deferred_form(form_data, deps)

    result = await support_copilot_agent.run(
        prompt,
        deps=deps,
        message_history=_build_message_history(message_history),
        usage_limits=UsageLimits(request_limit=10),
    )
    tool_calls = _extract_tool_calls(result.new_messages())

    if isinstance(result.output, DeferredToolRequests):
        hitl_action, content = _build_hitl_pause(result.output, tool_calls)
        return {
            "content": content,
            "tool_calls": tool_calls,
            "hitl_action": hitl_action,
        }

    return {
        "content": str(result.output),
        "tool_calls": tool_calls,
        "hitl_action": None,
    }

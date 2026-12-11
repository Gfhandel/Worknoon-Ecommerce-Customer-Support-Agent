import logging
from pydantic import BaseModel
from pydantic_ai import Agent

from app.core.config import settings
from app.modules.copilot.guardrails import validate_input_guardrails
from app.modules.copilot.system_prompt import CLASSIFIER_PROMPT
from app.modules.support.enums import TicketCategory, TicketUrgency

logger = logging.getLogger(__name__)


class TicketClassification(BaseModel):
    category: TicketCategory
    urgency: TicketUrgency
    is_prompt_injection: bool = False


def create_ticket_classifier_agent() -> Agent[None, TicketClassification]:
    return Agent(
        settings.active_model,
        output_type=TicketClassification,
        system_prompt=CLASSIFIER_PROMPT,
    )


ticket_classifier_agent = create_ticket_classifier_agent()


async def classify_ticket_with_agent(subject: str, description: str) -> TicketClassification:
    """Classify ticket category and urgency with deterministic + LLM prompt-injection checks."""
    clean_subject = subject.strip()
    clean_description = description.strip()

    # Deterministic guardrail check before calling the LLM
    is_safe, reason = validate_input_guardrails(f"{clean_subject}\n{clean_description}")
    if not is_safe:
        logger.warning("Prompt injection detected in ticket input (guardrail): %s", reason)
        return TicketClassification(
            category=TicketCategory.GENERAL_SUPPORT,
            urgency=TicketUrgency.LOW,
            is_prompt_injection=True,
        )

    # Wrap untrusted fields in explicit data tags and enforce safe fallback if flagged
    prompt = (
        f"<ticket_subject>{clean_subject}</ticket_subject>\n"
        f"<ticket_description>{clean_description}</ticket_description>"
    )
    result = await ticket_classifier_agent.run(prompt)
    classification = result.output

    if classification.is_prompt_injection:
        logger.warning("Prompt injection flagged by classifier for ticket subject: %s", clean_subject[:80])
        return TicketClassification(
            category=TicketCategory.GENERAL_SUPPORT,
            urgency=TicketUrgency.LOW,
            is_prompt_injection=True,
        )

    return classification

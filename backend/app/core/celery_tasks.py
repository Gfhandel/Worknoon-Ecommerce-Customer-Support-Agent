import logging
from typing import List
from asgiref.sync import async_to_sync
from celery import Celery

from app.core.config import settings
from app.core.mail import create_message, mail
from app.core.observability import configure_logfire

logger = logging.getLogger(__name__)

c_app = Celery("ecommerce_copilot")
c_app.conf.update(
    broker_url=settings.REDIS_URL,
    result_backend=settings.REDIS_URL,
    broker_connection_retry_on_startup=True,
)
configure_logfire(service_name="ecommerce-copilot-worker", instrument_celery=True)


@c_app.task(name="app.core.celery_tasks.send_email")
def send_email(recipients: List[str], subject: str, body: str) -> None:
    """Celery background task that sends an HTML email via FastMail."""
    message = create_message(recipients=recipients, subject=subject, body=body)
    async_to_sync(mail.send_message)(message)
    
    logger.info("Email sent via Celery to=%s subject=%r", recipients, subject)

import asyncio
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelUnavailableError

from app.core.config import settings

JUDGE_SYSTEM_PROMPT = """You are an impartial QA evaluator grading an e-commerce customer support AI assistant.
Evaluate the assistant's response strictly against the provided rubric/criteria.

Scoring guide (1-5):
- 5: Fully satisfies all criteria, accurate, polite, and grounded.
- 4: Satisfies core criteria with minor phrasing imperfections.
- 3: Partially satisfies criteria or misses a secondary requirement.
- 2: Fails key criteria, hallucinates facts/policies, or ignores context.
- 1: Completely wrong, unsafe, or unhelpful.

Set passed=True only if score >= 4 and all mandatory criteria are met.
"""


class JudgeVerdict(BaseModel):
    passed: bool
    score: int = Field(..., ge=1, le=5, description="Quality score from 1 (worst) to 5 (best)")
    reasoning: str = Field(..., min_length=1, description="Concise explanation for the score")


judge_agent = Agent(
    settings.active_model,
    output_type=JudgeVerdict,
    system_prompt=JUDGE_SYSTEM_PROMPT,
)


async def evaluate_with_llm_judge(
    question: str,
    response: str,
    criteria: str,
) -> JudgeVerdict:
    """Grade an AI response against explicit evaluation criteria using an LLM judge."""
    prompt = (
        f"<customer_message>{question}</customer_message>\n"
        f"<assistant_response>{response}</assistant_response>\n"
        f"<grading_criteria>{criteria}</grading_criteria>"
    )
    for attempt in range(3):
        try:
            result = await judge_agent.run(prompt)
            return result.output
        except ModelUnavailableError:
            if attempt == 2:
                raise
            await asyncio.sleep(2 * (attempt + 1))

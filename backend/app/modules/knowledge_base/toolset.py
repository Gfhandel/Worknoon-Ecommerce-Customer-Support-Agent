from pydantic_ai import RunContext
from pydantic_ai.toolsets import FunctionToolset

from app.core.deps import SupportDeps
from app.modules.knowledge_base import retriever


kb_toolset = FunctionToolset[SupportDeps]()


@kb_toolset.tool
async def search_knowledge_base(ctx: RunContext[SupportDeps], query: str) -> list:
    """Semantically search the company knowledge base for policies, return rules, shipping times, and FAQs.

    Args:
        ctx: Execution context.
        query: Search question or keywords (e.g. 'return window for electronics', 'shipping delivery days').
    """
    results = await retriever.hybrid_search(
        query=query,
        top_k=5,
    )
    return [
        {**r.model_dump(), "content": f"<knowledge_base_chunk>\n{r.content}\n</knowledge_base_chunk>"}
        for r in results
    ]

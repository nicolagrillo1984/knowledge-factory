"""Shared construction for every agent in the crew: a LangChain/LangGraph
tool-calling agent, given a role system prompt and a tool set. Keeping this in
one place means every agent (knowledge-loop or SDLC role) behaves the same way
under the hood and can be retargeted to a different model in a single spot."""
from __future__ import annotations

from langchain.agents import create_agent
from langchain_core.tools import BaseTool

from knowledge_factory.llm import model_id


def build_agent(
    system_prompt: str,
    tools: list[BaseTool],
    *,
    provider: str | None = None,
    model: str | None = None,
    name: str | None = None,
):
    return create_agent(
        model=model_id(provider=provider, model=model),
        tools=tools,
        system_prompt=system_prompt,
        name=name,
    )


def run_agent(agent, input_text: str) -> str:
    """Invoke a `create_agent` graph with a single user message and return the
    final assistant message's text content."""
    result = agent.invoke({"messages": [{"role": "user", "content": input_text}]})
    final = result["messages"][-1]
    return final.content if isinstance(final.content, str) else str(final.content)

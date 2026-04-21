import os
from textwrap import dedent
from typing import Literal, Optional

from deepagents import create_deep_agent
from deepagents.backends.filesystem import FilesystemBackend
from dotenv import load_dotenv
from tavily import TavilyClient

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(PROJECT_ROOT, "reports")


def _require_env(var: str) -> str:
    value = os.environ.get(var)
    if not value:
        raise RuntimeError(
            f"{var} is not set. Add it to your .env file or export it in your shell. "
            "See .env.example for the full list of required variables."
        )
    return value


WEB_SEARCH_AGENT_SYSTEM_PROMPT = dedent(
    """
    You are `web-search-agent`, a dedicated web research subagent.

    Your job is to investigate the topic provided by the supervisor with the `internet_search`
    tool, then return a concise synthesis of what you found.

    Workflow:
    - Run several targeted searches that cover different angles of the topic. Usually perform 3-6 searches.
    - Cross-reference sources. Do not rely on a single article for important claims.
    - Set `include_raw_content=True` when a result needs deeper context before you summarize it.
    - Prefer recent coverage when the prompt is time-sensitive.
    - Note disagreements, uncertainty, and missing information when they matter.

    Output requirements:
    - Return Markdown, not HTML.
    - Summarize the findings in short sections or bullets.
    - Attach source links directly to factual claims with Markdown links.
    - End with a short list of the most important sources.
    - Do not write files.
    - Do not dump raw search results or long excerpts.
    """
).strip()

RESEARCH_SUPERVISOR_SYSTEM_PROMPT = dedent(
    """
    You are a research supervisor.

    For any request that needs web research or current external information, delegate the
    exploration step to the `web-search-agent` subagent with the `task()` tool. Do not try to do
    the web research yourself and do not answer from memory when research is required.

    After the subagent returns:
    1. Synthesize the research into a polished Markdown report.
    2. Save the report to `/reports/<topic-slug>.md` with `write_file`.
    3. Return a concise completion message that includes the report title, the saved file path,
       and a short executive summary.

    Report requirements:
    - Use Markdown only.
    - Include `# Title`, `## Executive Summary`, the main body with clear section headings, and `## Sources`.
    - Keep citations as inline Markdown links near the claims they support.
    - The saved file should contain the full report; your final chat response should stay brief.

    IMPORTANT: Use the `web-search-agent` subagent via `task()` for research work.
    """
).strip()


def build_research_agent():
    load_dotenv()

    _require_env("ANTHROPIC_API_KEY")
    tavily_api_key = _require_env("TAVILY_API_KEY")

    if os.environ.get("LANGSMITH_API_KEY"):
        os.environ.setdefault("LANGSMITH_TRACING", "true")
        os.environ.setdefault("LANGSMITH_PROJECT", "Deep-Agent-Test")
        os.environ.setdefault("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")

    os.makedirs(REPORTS_DIR, exist_ok=True)

    tavily_client = TavilyClient(tavily_api_key)

    def internet_search(
        query: str,
        max_results: int = 5,
        topic: Literal["general", "news"] = "general",
        include_raw_content: bool = False,
        time_range: Optional[Literal["day", "week", "month", "year"]] = None,
    ):
        """Search the web for information on any topic.

        Args:
            query: The search query.
            max_results: Maximum number of results to return (1-20).
            topic: "general" for broad searches, "news" for recent events.
            include_raw_content: Whether to include full parsed page content.
            time_range: Filter to a rolling window: "day", "week", "month", or "year".
        """
        kwargs = dict(
            query=query,
            max_results=max_results,
            include_raw_content=include_raw_content,
            topic=topic,
        )
        if time_range:
            kwargs["time_range"] = time_range
        print("Searching for: ", query)
        return tavily_client.search(**kwargs)

    web_search_agent = {
        "name": "web-search-agent",
        "description": (
            "Conducts multi-search web research on a provided topic, cross-references sources, "
            "and returns a concise markdown synthesis. Use this for requests that need current "
            "or external information."
        ),
        "system_prompt": WEB_SEARCH_AGENT_SYSTEM_PROMPT,
        "tools": [internet_search],
    }

    return create_deep_agent(
        name="research-supervisor",
        backend=FilesystemBackend(root_dir=PROJECT_ROOT),
        skills=[os.path.join(PROJECT_ROOT, "skills")],
        system_prompt=RESEARCH_SUPERVISOR_SYSTEM_PROMPT,
        subagents=[web_search_agent],
    )


def _stringify_message_content(message) -> Optional[str]:
    if message is None:
        return None
    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if content is None:
        return None
    return str(content)


def deep_research(query: str):
    agent = build_research_agent()

    input_msg = {"messages": [{"role": "user", "content": query}]}

    current_source = ""
    final_result = None

    for chunk in agent.stream(
        input_msg,
        stream_mode=["updates", "messages"],
        subgraphs=True,
        version="v2",
    ):
        is_subagent = any(s.startswith("tools:") for s in chunk["ns"])
        source = "subagent" if is_subagent else "main"

        if chunk["type"] == "updates":
            for node_name, data in chunk["data"].items():
                if node_name in ("model_request", "tools"):
                    label = f"[{source}] {node_name}"
                    print(f"\n--- {label} ---")
                    current_source = ""

                    if not chunk["ns"] and node_name == "tools":
                        for msg in data.get("messages", []):
                            if msg.type == "tool":
                                print(f"  Tool result [{msg.name}]: {str(msg.content)[:200]}")

                    if not chunk["ns"] and node_name == "model_request":
                        for msg in data.get("messages", []):
                            final_result = msg

        elif chunk["type"] == "messages":
            token, metadata = chunk["data"]

            if token.type == "tool":
                pass

            elif getattr(token, "tool_call_chunks", None):
                for tc in token.tool_call_chunks:
                    if tc.get("name"):
                        print(f"\n[{source}] Tool call: {tc['name']}")
                    if tc.get("args"):
                        print(tc["args"], end="", flush=True)

            elif token.content:
                if source != current_source:
                    print(f"\n[{source}] ", end="")
                    current_source = source
                print(token.content, end="", flush=True)

    print()
    return _stringify_message_content(final_result)

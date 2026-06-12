import functools
from pathlib import Path

from langgraph.graph import END, StateGraph

from app.agents.analyst import analyst_node
from app.agents.planner import planner_node
from app.agents.report_builder import report_builder_node
from app.agents.retriever import retriever_node
from app.agents.state import ResearchState
from app.agents.synthesizer import synthesizer_node
from app.agents.verifier import verifier_node
from app.agents.web_scout import web_scout_node
from app.clients.openrouter import OpenRouterClient
from app.clients.tavily import TavilyClient
from app.wiki.index import WikiIndex
from app.wiki.log import WikiLog
from app.wiki.registry import CompetitorRegistry
from app.wiki.store import WikiStore


def build_graph(
    llm: OpenRouterClient,
    tavily: TavilyClient,
    wiki_store: WikiStore,
    wiki_index: WikiIndex,
    wiki_log: WikiLog,
    registry: CompetitorRegistry,
    curated_dir: Path,
    raw_tavily_dir: Path,
    reports_dir: Path,
):
    graph = StateGraph(ResearchState)

    graph.add_node(
        "planner", functools.partial(planner_node, llm=llm, wiki_index=wiki_index)
    )
    graph.add_node(
        "retriever",
        functools.partial(
            retriever_node,
            wiki_store=wiki_store,
            wiki_index=wiki_index,
            curated_dir=curated_dir,
        ),
    )
    graph.add_node("web_scout", functools.partial(web_scout_node, tavily=tavily))
    graph.add_node("verifier", functools.partial(verifier_node, llm=llm))
    graph.add_node(
        "synthesizer",
        functools.partial(
            synthesizer_node,
            llm=llm,
            wiki_store=wiki_store,
            wiki_index=wiki_index,
            wiki_log=wiki_log,
            registry=registry,
        ),
    )
    graph.add_node("analyst", functools.partial(analyst_node, llm=llm))
    graph.add_node(
        "report_builder",
        functools.partial(report_builder_node, llm=llm, reports_dir=reports_dir),
    )

    graph.set_entry_point("planner")
    graph.add_edge("planner", "retriever")
    graph.add_edge("planner", "web_scout")
    graph.add_edge("retriever", "verifier")
    graph.add_edge("web_scout", "verifier")
    graph.add_edge("verifier", "synthesizer")
    graph.add_edge("synthesizer", "analyst")
    graph.add_edge("analyst", "report_builder")
    graph.add_edge("report_builder", END)

    return graph.compile()

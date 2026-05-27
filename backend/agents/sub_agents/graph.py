import time
import logging
from langgraph.graph import StateGraph,START,END
from langgraph.types import Send
from backend.agents.models.state import ResearchState,default_state
from config import get_pipline_config
from backend.agents.sub_agents.planner import planner
from backend.agents.sub_agents.researcher import researcher
from backend.agents.sub_agents.quality_gate import quality_gate
from backend.agents.sub_agents.analyst import analyst
from backend.agents.sub_agents.synthesizer import synthesizer
from backend.agents.sub_agents.writer import writer
from backend.agents.sub_agents.reviewer import reviewer
from gaurdrails import cancellable_agent
logger = logging.getLogger(__name__)

def route_to_researcher(state:ResearchState):
    "send all the sub topics at once for parallel execution "

    sub_quries = state.get("sub_topics",[])
    send = []
    for q in sub_quries:
        send.append(Send("researcher",{
            "query":q,
            "token_count":state.get("token_count",0)
        }))
    logger.info(f"Fan-out:dispatching {len(send)} parallel researchers")
    return send

def route_after_quality(state:ResearchState):
    "check the quality if quality passed it proceed to analyst"

    if state.get("quality_passed",False):
        return "analyst"
    
    query_used = state.get("search_query_used",[])
    if len(query_used) > len(state.get("sub_topics",[])):
        logger.info(f"Quality gate:Already retrired so proceed to analyst")
        return "analyst"
    logger.info(f"Quality gate: routing to retry researcher")
    return "retry_reseacher"

def route_afetr_review(state:ResearchState):
    "decide weather to end or need the improvements in report"

    review = state.get("review")
    if state.get("cancelled",False):
        return END
    if review.get("passed",False):
        return END
    cfg = get_pipline_config()
    max_revision = cfg.get("max_revisions",2)
    revision_count = state.get("revision_count")
    if revision_count>=max_revision:
        logger.info(f"Max revision {max_revision} reached,ending")
        return END
    logger.info(f"review failed, redirecting to writer")
    return "writer"

def retry_reseacher(state:ResearchState):
    "research with broader query when quality gate fails"
    query = state.get("query")
    broder_query = f"{query} comprehensive overwiew analysis"
    logger.info(f"Retry researcher : Broaden query {query[:60]}")

    result = researcher({
        "query":broder_query,
        "token_count":state.get("token_count",0)
    })

    for trace in result.get("pipline_trace",[]):
        trace["agent"] = 'Retry Researcher'

    return result

def build_graph():

    graph = StateGraph(ResearchState)

    graph.add_node("planner",cancellable_agent(planner,40))
    graph.add_node("researcher",cancellable_agent(researcher,20))
    graph.add_node("quality_gate",cancellable_agent(quality_gate,20))
    graph.add_node("retry_reseacher",cancellable_agent(retry_reseacher,20))
    graph.add_node("analyst",cancellable_agent(analyst,60))
    graph.add_node("synthesizer",cancellable_agent(synthesizer,60))
    graph.add_node("writer",cancellable_agent(writer,60))
    graph.add_node("reviewer",cancellable_agent(reviewer,60))
    
    graph.set_entry_point("planner")
    graph.add_conditional_edges("planner",route_to_researcher,["researcher"])
    graph.add_edge("researcher","quality_gate")
    graph.add_conditional_edges("quality_gate",route_after_quality,
                                {"analyst":"analyst","retry_reseacher":"retry_reseacher"})
    graph.add_edge("retry_reseacher","analyst")
    graph.add_edge("analyst","synthesizer")
    graph.add_edge("synthesizer","writer")
    graph.add_edge("writer","reviewer")
    graph.add_conditional_edges("reviewer",route_afetr_review,{
        "writer":"writer",
        END:END
    })

    return graph.compile()
    
def run_pipline(query:str):

    app = build_graph()
    initial = default_state(query)
    result = app.invoke(initial)
    return result

# print(run_pipline("what is machine learning")["final_report"])

    

import time 
import logging
from backend.agents.tools.search import web_search
from backend.agents.tools.wikipedia import wiki_search
from backend.agents.tools.tools_selector import select_tools
from gaurdrails import check_budget
from backend.agents.models.state import ResearchState

logger = logging.getLogger(__name__)

async def researcher(state:ResearchState)->ResearchState:
    "find the sources for query"
    start_time = time.time()
    query = state.get("query","")

    if not check_budget(state.get("token_count",0)):
        return{
            "sources":[],
            "search_query_used":[query],
            "errors":["token budget exceeded before executing research"],
            "pipline_trace":[{
                "agent":"research",
                "status":"skipped",
                "resaon":"token budget exceeded"
            }]
        }
    try:
        tools = select_tools(query)
        all_sources=[]

        for tool_name in tools:
            if tool_name == "tavily":
                result = web_search(query)
                all_sources.extend(result)
            elif tool_name == "wikipedia":
                result = wiki_search(query)
                all_sources.extend(result)
        
        # removing the duplicate sources
        seens_url = set()
        unique_sources = []

        for s in all_sources:
            url = s.get("url","")
            if url and url not in seens_url:
                seens_url.add(url)
                unique_sources.append(s)
        duration = ((time.time()-start_time)*1000)
        logger.info(f"Researcher : {query[:50]} - {len(unique_sources)}"
                    f"from {tools} in {duration} duration")
        return{
            "sources":unique_sources,
            "search_query_used":[query],
            "token_count":300,
            "pipline_trace":[{
                "agent":"Researcher",
                "duration":duration,
                "token_count":300,
                "summary":f"Found {len(unique_sources)} - sources for {query[:40]}",
                "tools":tools
            }]
        }
    except Exception as e:
        logger.error(f"Researcher error for query - {query} : {e}" )
        return{
            "sources":[],
            "search_query_used":query,
            "token_count":300,
            "pipline_trace":[{
                "agent":"Research",
                "duration_ms":((time.time()-start_time)*1000),
                "token_count":0,
                "summary":f"Research error : {e}"
            }]
        }
    

        



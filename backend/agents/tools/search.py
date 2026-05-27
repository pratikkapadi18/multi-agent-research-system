import logging
from typing import List
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

_search = None

def get_search():
    "Lazy intilization fuction for tavily search" 
    global _search
    if _search is None:
        from langchain_tavily import TavilySearch
        _search = TavilySearch(max_results=5)
    return _search

def web_search(query:str,max_result:int=5)->List[dict]:
    "Search web for the query"
    try:
        raw = get_search().invoke(query)
        results = raw.get("results",[]) if isinstance(raw,dict) else raw
        sources = [ {
                    "title": r.get("title", "Untitled"),
                    "url": r.get("url", ""),
                    "snippet": r.get("content", "")[:500],
                    "date": r.get("date", ""),
                    "tool": "tavily",
                    }
                    for r in results[:max_result]
                ]
        logger.info(f"Tavily search : {query[:50]} returned {len(sources)} results")
        return sources
    except Exception as e:
        logger.error(f"Tavily search error : {e}")
        return []

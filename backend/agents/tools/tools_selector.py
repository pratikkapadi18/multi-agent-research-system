import logging
from typing import List

logger = logging.getLogger(__name__)

WIKI_KEYWORDS = [
    "what is", "define", "definition", "history of", "overview",
    "explain", "introduction to", "basics of", "concept of",
    "who is", "when was", "where is",
]

WEB_KEYWORDS = [
    "latest", "recent", "2024", "2025", "2026", "new", "current",
    "trending", "update", "breakthrough", "release", "announce",
]

def select_tools(query:str)->List[str]:
    "Select the tools based on the query"
    lower_query = query.lower()

    tools = []

    has_Wiki_KY = any(ky in lower_query for ky in WIKI_KEYWORDS)

    has_WEB_KY = any(ky in lower_query for ky in WEB_KEYWORDS)

    tools.append("tavily")

    if has_Wiki_KY:
        tools.append("wikipedia")
    
    logger.info(f"Tools selection for {query[:50]} : {tools}")
    return tools


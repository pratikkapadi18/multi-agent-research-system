import logging
import time
import re
from backend.agents.models.state import ResearchState
from config import get_pipline_config

logger = logging.getLogger(__name__)

DOMAINS_TRUST = {
    "wikipedia.org": 0.9,
    "arxiv.org": 0.95,
    "github.com": 0.7,
    "nature.com": 0.95,
    "ieee.org": 0.9,
    "acm.org": 0.9,
    "scholar.google.com": 0.85,
    "medium.com": 0.5,
    "reddit.com": 0.3,
    "quora.com": 0.3,
}

def domain_score(url):
    "score the domain"
    for domain,score in DOMAINS_TRUST.items():
        if domain in url:
            return score
    return 0.4
    
def snippet_score(snippet:str):
    "Score the snippet"
    if not snippet:
        return 0.0
    
    score = 0.0
    lenght = len(snippet)

    if lenght>200:
        score += 0.3
    elif lenght>100:
        score += 0.2
    elif lenght > 50:
        score += 0.1
    
    # if snippet has number or percentage(factual data) 
    if re.search(r'\d+\.?\d*%|\$\d+|\d{4}',snippet):
        score += 0.2

    techincal_terms = ["algorithm", "model", "data", "research", "study", "analysis",
                  "performance", "accuracy", "training", "network", "learning"]
    tech_score = sum(1 for t in techincal_terms if t.lower() in snippet.lower())
    score += min(tech_score*0.05,0.3)

    if lenght < 20:
        score -= 0.2

    return min(max(score,0.0),1.0)

async def quality_gate(state:ResearchState)->ResearchState:
    "score the sources quality"

    start_time = time.time()
    sources = state.get("sources",[])
    cfg = get_pipline_config()
    threeshold = cfg.get("quality_threshold",0.4)

    if not sources:
        return{
            "quality_score":0.0,
            "quality_passed":False,
            "source_rankings":[],
            "pipline_trace":[{
                "agent":"Quality Gate",
                "duration":0,
                "tokens":0,
                "summary":f"Source is empty"
            }]
        }
    scored = []
    for i,src in enumerate(sources):
        domain_sc = domain_score(src.get("url",""))
        snippet_sc = snippet_score(src.get("snippet",""))
        combined = domain_sc*0.4 + snippet_sc*0.6
        scored.append({
            "index": i,
            "title":src.get("title",""),
            "url":src.get("url",""),
            "domain_score":round(domain_sc,2),
            "sniipet_score":round(snippet_sc,2),
            "combined":round(combined,2)
        })

    scored.sort(key=lambda x:x["combined"],reverse= True)

    top_score = [s["combined"] for s in scored[:5]]
    quality_score = sum(top_score) / len(top_score) if top_score else 0.0
    quality_passed = quality_score >= threeshold
    
    duration = ((time.time()-start_time)*1000)
    logger.info(f"Quality Gate : score - {quality_score}, quality_passed - {quality_passed}"
                f"sources ranking - {scored}, sources - {len(sources)}")
    return{
        "quality_score":round(quality_score,3),
        "quality_passed":quality_passed,
        "source_rankings":scored,
        "pipline_trace":[{
            "agent":"Quality Gate",
            "token":0,
            "duration_ms":duration,
            "summary":f"Quality score - {quality_score} and quality pass - {quality_passed}"
        }]
    }

    

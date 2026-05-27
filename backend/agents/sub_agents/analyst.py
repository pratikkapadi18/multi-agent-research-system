import time
import logging
from backend.agents.models.state import ResearchState,AnalystOutPut
from gaurdrails import check_budget
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from config import get_model
from dotenv import load_dotenv
import asyncio

load_dotenv()

logger = logging.getLogger(__name__)

async def analyst(state:ResearchState)->ResearchState:
    "extract structured claims from source with evidance and confidence"
    start_time = time.time()

    if not check_budget(state.get("token_count",0)):
        return{
            "key_claims":[],
            "conflicts":[],
            "errors":["token budget exceeded"],
            "pipline_trace":[{
                "agent":"Analyst",
                "status":"skipped",
                "reason":"token budget exceeded before executing analyst"
            }]
        }
    sources = state.get("source_rankings",[])[:10]

    if not sources:
        return{
            "key_claims":[],
            "conflicts":[],
            "errors":["source is empty"],
            "pipline_trace":[{
                "agent":"Analyst",
                "duration_ms":0,
                "token":0,
                "summary":"Source is empty to analyze"
            }]
        }
    try:
        source_txt = "\n".join(
        [f"[{i+1}] {src.get('title','')} : {src.get('snippet','')[:300]}" 
         for i,src in enumerate(sources)]
        )
        llm = get_model()
        llm_with_str = llm.with_structured_output(AnalystOutPut)
        prompt = PromptTemplate(
            template= """You are a research analyst. Extract 5-8 key claims from these sources.
                For each claim:
                - Provide the factual claim
                - Reference the source number (1-based index)
                - Rate confidence: high, medium, or low
                - Include a quote or paraphrase as evidence
                Also identify any contradictions between sources.
                Sources:\n{source_text}""",
            input_variables=["source_text"]
        )
        chain = prompt | llm_with_str
        result =await chain.ainvoke({"source_text":source_txt})

        claims = [{
            "claim":c.claim,
            "source_idx":c.source_idx,
            "confidence":c.confidence,
            "evidence":c.evidence
        }for c in result.key_claims]

        conflicts = [{"description":c} for c in result.conflicts]

        duration = ((time.time()-start_time)*1000)

        logger.info(f"Analyst : {len(claims)} claims and {len(conflicts)} conflicts in {duration} duration")
        return{
            "key_claims":claims,
            "conflicts":conflicts,
            "token_count":2000,
            "pipline_trace":[{
                "agent":"Analyst",
                "duration_ms":duration,
                "token":2000,
                "summary":f"Extrated : {len(claims)} claims and {len(conflicts)} conflicts"
            }]
        }
    except Exception as e:
        logger.error(f"Analyst error : {e}")
        return{
            "key_claims":[],
            "conflicts":[],
            "errors":[f"Analyst error : {e}"],
            "pipline_trace":[{
                "agent":"Analyst",
                "duration_ms":0,
                "token":0,
                "summary":f"Error : {e}"
            }]
        }




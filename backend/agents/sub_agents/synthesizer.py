import time
import logging
from gaurdrails import check_budget
from config import get_model
from backend.agents.models.state import ResearchState
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from dotenv import load_dotenv
from backend.agents.sub_agents.researcher import researcher
from backend.agents.sub_agents.analyst import analyst

load_dotenv()

logger = logging.getLogger(__name__)

async def synthesizer(state:ResearchState)->ResearchState:
    "build narrative with claims"
    start_time = time.time()

    if not check_budget(state.get("token_count",0)):
        return{
            "synthesis":"",
            "errors":["token budget exceeded"],
            "pipline_trace":[{
                "agent":"Synthesizer",
                "status":"skipped",
                "reason":"Token budget exceeded before executing"
            }]
        }
    claims = state.get("key_claims",[])
    sources = state.get("source_rankings",[])[:10]
    conflicts = state.get("conflicts",[])

    if not claims:
        return{
            "synthesis":"",
            "errors":["Claims is empty"],
            "pipline_trace":[{
                "agent":"Synthesizer",
                "token":0,
                "duration_ms":0,
                "summary":"Claims is empty"
            }]
        }
    try:
        claims_txt = "\n".join(
            [f"[{c.get("confidence","medium")} {c.get("claim","")}]"
             f"Source {c.get("source_idx")} : {c.get("evidence","")}"
             for c in claims]
        )
        conflicts_txt = ""
        if conflicts:
            conflicts_txt = "\n\nKnown conflicts:\n" + "\n".join([
                f"-{c.get("discription",c) if isinstance(dict,c) else c}"
                for c in conflicts
            ])

        source_list = "\n".join([
            f"[{i+1}] {s.get("title","untitled")} ({s.get("url","no url")})"
            f"- via {s.get("tool","unknown")}"
            for i,s in enumerate(sources)
        ])

        llm = get_model()
        prompt = PromptTemplate(
            template="""You are a research synthesizer. Given these claims and sources, 
            write a unified synthesis that:
            1. Groups related claims into themes
            2. Notes where sources agree and disagree
            3. Highlights the strongest findings (high-confidence, multiple sources)
            4. Flags any claims with weak evidence
            Claims:\n{claims_text}\n
            {conflicts_text}
            Sources:\n{source_list}
            Write 3-5 paragraphs of synthesis.""",
            input_variables=["claims_text","conflicts_text","source_list"]
        )
        chain = prompt | llm
        result =await chain.ainvoke({"claims_text":claims_txt,
                               "conflicts_text":conflicts_txt,
                               "source_list":source_list})
        
        synthesis = result.content
        
        token_count = result.usage_metadata.get(
            "total_tokens",800) if result.usage_metadata else 800

        duration = ((time.time()-start_time)*1000)

        logger.info(f"Synthesizer: {len(synthesis)} chars in duration {duration}")
        return{
            "synthesis":synthesis,
            "token_count":token_count,
            "pipline_trace":[{
                "agent":"Synthesizer",
                "tokens":token_count,
                "duration_ms":duration,
                "summary":f"Synthesize {len(claims)} claims in narrative"
            }]
        }
    except Exception as e:
        logger.error(f"Synthesizer error : {e}")
        return{
           "synthesis":"",
            "token_count":0,
            "error":[e],
            "pipline_trace":[{
                "agent":"Synthesizer",
                "tokens":0,
                "duration_ms":((time.time()-start_time)*1000),
                "summary":f"Synthesize error : {e}"
            }] 
        }
    
# sources = researcher({"query":"what is machine learning"})

# analys = analyst({"sources":sources.get("sources",[])})

# print(synthesizer({"sources":sources.get("sources",[]),
#                    "key_claims":analys.get("key_claims",[]),
#                    "conflicts":analys.get("conflicts",[])}))
import time
import logging
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from backend.agents.models.state import ResearchState
from gaurdrails import check_budget,srub_pii
from config import get_model
from dotenv import load_dotenv
from backend.agents.sub_agents.researcher import researcher
from backend.agents.sub_agents.analyst import analyst
from backend.agents.sub_agents.synthesizer import synthesizer

load_dotenv()

logger = logging.getLogger(__name__)

async def writer(state:ResearchState)->ResearchState:
    "write a structured report with claims and synthesis"
    start_time = time.time()

    if not check_budget(state.get("token_count",0)):
        return{
             "errors": ["Budget exceeded before writing"],
             "pipeline_trace": [{"agent": "writer", "status": "skipped", "reason": "budget"}],
        }
    
    revision_count = state.get("revision_count",0)
    review = state.get("review",{})
    existing_draft = state.get("drafts",[])

    
    try:
        llm = get_model()
        if revision_count == 0:
            promt = initial_prompt(state)
        else:
            promt = revision_prompt(state)
        result =await llm.ainvoke(promt)
        token_count = result.usage_metadata.get("total_tokens",1500) if result.usage_metadata else 1500
        draft_text,pii_found = srub_pii(result.content)

        # version
        version = revision_count + 1
        new_draft = {
            "version":version,
            "draft":draft_text,
            "char_count":len(draft_text),
            "pii_found":pii_found
        }
        
        duration = ((time.time()-start_time)*1000)
        logger.info({
            f"Writter : version-{version}, draft-{draft_text}"
            f"pii_found-{pii_found}, duration-{duration}" 
        })
        return{
            "drafts": existing_draft + [new_draft],
            "current_draft": draft_text,
            "revision_count": version,
            "token_count": token_count,
            "pipline_trace": [{
                "agent": "writer",
                "duration_ms": duration,
                "tokens": token_count,
                "summary": f"Draft v{version}: {len(draft_text)} chars"
                           + (f", {len(pii_found)} PII scrubbed" if pii_found else ""),
            }],
        }
    except Exception as e:
        logger.error(f"Writer error: {e}")
        return{
            "current_draft": state.get("current_draft", ""),
            "revision_count": revision_count + 1,
            "errors": [f"Writer error: {e}"],
            "token_count": 0,
            "pipline_trace": [{
                "agent": "writer",
                "duration_ms": int((time.time() - start_time) * 1000),
                "tokens": 0,
                "summary": f"Error: {e}",
            }],
        }



def initial_prompt(state:ResearchState):
    "inintial prompt if there is no revision draft"
    claims = state.get("key_claims",[])
    sources = state.get("source_rankings",[])[:10]

    claims_txt = "\n".join([
        f"[{c.get("confidence","medium").upper()}] {c.get("claim")}"
        f"Source {c.get("source_idx","?")}"
        for c in claims
    ])

    source_txt = "\n".join([
        f"[{i+1}] {s.get("title","untitiled")} {s.get("url","no url")}"
        for i,s in enumerate(sources)
    ])

    synthesis = state.get("synthesis")
    return(
         f"You are a technical writer. Write a structured research report.\n\n"
        f"Use ONLY these verified claims and sources. Do NOT invent citations.\n\n"
        f"Synthesis:\n{synthesis[:2000]}\n\n"
        f"Claims:\n{claims_txt}\n\n"
        f"Sources:\n{source_txt}\n\n"
        f"Format the report with these sections:\n"
        f"## Introduction\n## Key Findings\n## Analysis\n## Conclusion\n## Sources\n\n"
        f"Keep the report focused and cite sources as [Source N]."
    )

def revision_prompt(state:ResearchState):
    "Build the prompt for revision based on review feedback"
    current = state.get("current_drafts","")
    review = state.get("review",{})
    issues = review.get("issues",[])
    suggestions = review.get("suggestions",[])

    issues_txt = "\n".join([
        f"- {issue}"
        for issue in issues
    ])

    suggestions_txt ="\n".join([
        f"- {suggest}"
        for suggest in suggestions
    ])

    return(
         f"You are a technical writer revising a research report.\n\n"
        f"Current draft:\n{current[:3000]}\n\n"
        f"Reviewer issues to fix:\n{issues_txt}\n\n"
        f"Reviewer suggestions:\n{suggestions_txt}\n\n"
        f"Revise the report to address ALL issues and suggestions. "
        f"Keep the same structure but improve quality."
    )


# sources = researcher({"query":"what is machine learning"})

# analys = analyst({"sources":sources.get("sources",[])})

# syn = synthesizer({"sources":sources.get("sources",[]),
#                    "key_claims":analys.get("key_claims",[]),
#                    "conflicts":analys.get("conflicts",[])})
# print(writer(syn))
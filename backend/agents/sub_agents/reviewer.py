import logging
import time
import json
from config import get_pipline_config,get_model
from gaurdrails import check_budget
from backend.agents.models.state import ResearchState,ReviewerOutput
from langchain_core.prompts import PromptTemplate
from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger(__name__)

async def reviewer(state:ResearchState)->ResearchState:
    "review the draft and deciede weather to pass or need revision "
    start_time = time.time()
    cfg = get_pipline_config()
    max_revision = cfg.get("max_revisions",0)
    passed_score = cfg.get("review_pass_score",7)

    if not check_budget(state.get("token_count",0)):
        return{
            "review": {"score": 0, "issues": [], "suggestions": [], "passed": True},
            "final_report": state.get("current_draft", ""),
            "errors": ["Budget exceeded - accepting draft without review"],
            "pipeline_trace": [{"agent": "reviewer", "status": "skipped", "reason": "budget"}],
        }
    current_drafts = state.get("current_draft","")
    revision_count = state.get("revision_count",0)

    if not current_drafts:
        return{
             "review": {"score": 0, "issues": ["No draft to review"], "suggestions": [], "passed": False},
            "errors": ["No draft available for review"],
            "pipeline_trace": [{
                "agent": "reviewer",
                "duration_ms": 0,
                "tokens": 0,
                "summary": "No draft to review",
            }],
        }
        

    try:
        llm = get_model()
        llm_with_str = llm.with_structured_output(ReviewerOutput)
        claim_text = "\n".join([
            f"[{c['claim']} Source - {c.get('source_idx','?')}]"
            for c in state.get("key_claims",[])[:8]
        ])

        prompt = PromptTemplate(
            template= """You are a research report reviewer. Score this report 1-10.
            Scoring criteria:
            - Accuracy: Are claims supported by cited sources? (1-3 points)
            - Completeness: Are all major aspects covered? (1-3 points)
            - Structure: Is the report well-organized? (1-2 points)
            - Citations: Are sources properly referenced? (1-2 points)
            Report to review:\n{current_draft}
            Available claims:\n{claims_text}
            List specific issues to fix and concrete improvement suggestions.
            Set passed=true if score >= {pass_score}.""",
            input_variables=["current_draft","claims_text","pass_score"]
        )

        chain = prompt | llm_with_str
        result =await chain.ainvoke({"current_draft":current_drafts,
                                "claims_text":claim_text,
                                "pass_score":passed_score})
        
        force_passed = revision_count>=max_revision
        passed = result.passed or force_passed

        review = {
            "score":result.score,
            "issuies":result.issuies,
            "suggestions":result.suggestions,
            "passed":result.passed
        }
        duration = ((time.time()-start_time)*1000)
        status= "PASS" if passed else "REVISE (attempt {revision_count}/{max_revision})"
        logger.info(f"Reviewer: score - {result.score}/10, {status} in {duration}")
        output = {
            "review":review,
            "token_count":1800,
            "pipline_trace":[{
                "agent":"Reviewer",
                "duration_ms":duration,
                "token":1800,
                "summary":f"score {result.score}/10 - {status}"
            }]
        }

        if passed:
            output["final_report"] = current_drafts

        return output
    except Exception as e:
        logger.error(f"Reviewer error : {e}")
        return{
                "review": {"score": 0, "issues": [], "suggestions": [], "passed": True},
                "final_report": state.get("current_draft", ""),
                "errors": [f"Reviewer error (accepting draft): {e}"],
                "token_count": 0,
                "pipeline_trace": [{
                    "agent": "reviewer",
                    "duration_ms": int((time.time() - start_time) * 1000),
                    "tokens": 0,
                    "summary": f"Error (accepting draft): {e}",
            }],
        }

# sources = researcher({"query":"what is machine learning"})

# analys = analyst(sources)

# syn = synthesizer(analys)
# write = writer(syn)
# print(reviewer(write))

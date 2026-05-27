import time
import logging
from langchain_google_genai import ChatGoogleGenerativeAI
from backend.agents.models.state import ResearchState,PlannerOutput
from config import get_model,get_pipline_config
from gaurdrails import check_budget
from dotenv import load_dotenv
from langchain_core.prompts import PromptTemplate

load_dotenv()


logger = logging.getLogger(__name__)

async def planner(state:ResearchState)->dict:
    "decomposes the main query in 1-3 subtopics"
    start = time.time()

    if not check_budget(state.get("token_count",0)):
        return{
            "errors":["token budget exceeded before planning"],
            "sub_topics":[state["query"]],
            "research_plan":"Direct research (budget constraint)",
            "pipline_trace":[{
                "agent":"planner",
                "status":"skipped",
                "reason":"budget constrained"
            }]
        }
    
    try:
        cfg = get_pipline_config()
        max_topics = cfg.get("max_sub_topics",3)

        llm = get_model()
        llm_with_str = llm.with_structured_output(PlannerOutput)
        prompt = PromptTemplate(
            template="""You are a research planner. Break this research query into 
                1-{max_topics} focused sub-topics that can be researched independently.
                Each sub-topic should be a specific, searchable question.
                Query: {query}
                Return exactly 1-{max_topics} sub-topics and a brief research strategy.""",
            input_variables=["max_topics","query"]
        )
        chain = prompt | llm_with_str
        results =await chain.ainvoke({"query":state["query"],"max_topics":max_topics})

        sub_topics = results.sub_topics[:max_topics]
        duration = int((time.time() - start)*1000)
        logger.info(f"Planner : {len(sub_topics)} sub topics in ds {duration}")
        return{
            "sub_topics":sub_topics,
            "research_plan":results.research_plan,
            "token_count":500,
            "pipline_trace":[
                {
                "agent":"planner",
                "duration":duration,
                "token":500,
                "summary":f"Decomposed in {len(sub_topics)} subtopics"
            }]
            
        }
    except Exception as e:
        logger.error(f"Planner error : {e}")
        #Fallback:used original query as single sub topic 
        return{
            "errors":[f"Planner error : {e}"],
            "sub_topics":state["query"],
            "reasearch_plan":"Direct research",
            "token_count":0,
            "pipline_trace":[{
                "agent":"planner",
                "token":0,
                "duration_ms":int((time.time()-start)*1000),
                "summary":"Fallback to direct query"
            }]

        }
    

    


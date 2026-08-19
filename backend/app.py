import logging
from pydantic import BaseModel
from typing import Optional,Dict,List,Any
from backend.agents.sub_agents.graph import build_graph
from backend.agents.models.state import default_state
from fastapi import FastAPI,HTTPException
import asyncio
from gaurdrails import check_all_gaurdrails

logger = logging.getLogger(__file__)

app = FastAPI(
    title="MULTI AGENT RESEARCH SYSTEM",
    description="8 AGENT PIPELINE",
    version="1.0.0"
)


class ResearchRequest(BaseModel):
    query:str

class ResearchResponse(BaseModel):
    success:bool
    data:Optional[Dict[str,Any]] = None
    error:Optional[str] = None
    trace:Optional[List] = None

@app.get("/", tags=["Root"])
@app.head("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "message": "Multi-Agent Research System",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.post("/research",response_model=ResearchResponse,tags=["Research"])
async def run_research(request:ResearchRequest):

    try:
        logger.info("Reseacrh pipeline starts")

        if not request.query or len(request.query.strip())<3:
            raise HTTPException(
                status_code=400,
                detail="Query must be atleast 3 characyers"
            )
        
        graph = build_graph()
        trace = []
        initial_state = default_state(request.query)
        gaurdrails = check_all_gaurdrails(initial_state)
        if gaurdrails.get("pipline_trace",[])[0].get("issuies"):
            return ResearchResponse(
                success=False,
                error=f"Invalid prompt",
                trace= gaurdrails.get("pipline_trace",[])[0].get("issuies")
            )

        try:
            result = await asyncio.wait_for(
               graph.ainvoke(initial_state),timeout=240)

        except Exception as e:
            return ResearchResponse(
                success=False,
                error=f"Error in pipeline - {e}",
                trace= trace
            )
        return ResearchResponse(
            success=True,
            data=result,
            trace=trace
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Research error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


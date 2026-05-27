import operator
from typing import TypedDict,Annotated,List
from pydantic import BaseModel,Field


class ResearchState(TypedDict):
    # input
    query:str
    # planner output
    sub_topics:List[str]
    research_plan:str
    # Research output
    sources:Annotated[List[dict],operator.add]
    search_query_used:Annotated[List[str],operator.add]
    # Quality Gate output
    quality_score:float
    quality_passed:bool
    # Analyst output
    key_claims:List[dict]
    conflicts:List[dict]
    # synthesizer
    synthesis:str
    source_rankings:List[dict]
    # writer output
    drafts:List[dict]
    current_draft:str
    # reviewer output 
    review:dict
    revision_count:int
    # pipline metadata
    token_count:Annotated[int,operator.add]
    errors:Annotated[List[str],operator.add]
    final_report:str
    cancelled:bool
    pipline_trace:Annotated[List[dict],operator.add]

def default_state(query:str)->dict:
    "Create fresh state all fields intialize"
    return{
            "query": query,
            "sub_topics": [],
            "research_plan": "",
            "sources": [],
            "search_queries_used": [],
            "quality_score": 0.0,
            "quality_passed": False,
            "key_claims": [],
            "conflicts": [],
            "synthesis": "",
            "source_ranking": [],
            "drafts": [],
            "current_draft": "",
            "review": {},
            "revision_count": 0,
            "token_count": 0,
            "errors": [],
            "final_report": "",
            "cancelled":False,
            "pipeline_trace": [],
          }

class PlannerOutput(BaseModel):
    sub_topics:list[str] = Field(description="1-3 focused subtopics to search independently"),
    research_plan:str = Field(description="Brief strategy description(2-3 sentences)")

class ClaimsOutput(BaseModel):
    claim:str = Field(description="the factual claim")
    source_idx:int = Field(description="1 based index of supoorting  source")
    confidence:str = Field(description="low , medium , high")
    evidence:str = Field(description="Quate or parphrase from the supporting source this claim")


class AnalystOutPut(BaseModel):
    key_claims:List[ClaimsOutput] = Field(description="5-8 extracted claims with evidance")
    conflicts:List[str] = Field(
        default_factory=List,
        description="Cross source contradiction found(if any)")
    
class ReviewerOutput(BaseModel):
    score : int = Field(description="score the draft between 1 and 10")
    issuies : List[str] = Field(default_factory=List,
        description="Specific issues to fix")
    suggestions : list[str] = Field(default_factory=List,
                                    description="Suggestion for writter")
    passed : bool = Field(description="True if score >=7 and report is publication ready")
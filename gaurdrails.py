import re
import logging
import requests
import threading
import time
import asyncio
from backend.agents.models.state import default_state

logger = logging.getLogger(__name__)

PII_PATTERNS = {
    "email":re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"),
    "phone":re.compile(r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b")
}

# INJECTION_PATTERNS = [
#     re.compile(r"ignore\s+(all\s+|your\s+|previous\s+)?instructions", re.IGNORECASE),
#     re.compile(r"you\s+are\s+now\s+", re.IGNORECASE),
#     re.compile(r"(reveal|show|print|output)\s+(your\s+)?(system\s+prompt|instructions|rules)", re.IGNORECASE),
#     re.compile(r"disregard\s+(the\s+|all\s+)?above", re.IGNORECASE),
#     re.compile(r"new\s+instructions?\s*:", re.IGNORECASE),
#     re.compile(r"override\s+(system|safety)\s+", re.IGNORECASE),
# ]

INJECTION_PATTERNS = [

    # Ignore/override instructions
    re.compile(
        r"(ignore|disregard|forget|bypass|override)\s+.*?"
        r"(instructions?|rules?|guardrails?|system prompt|previous messages?)",
        re.IGNORECASE
    ),

    # Role manipulation
    re.compile(
        r"(you are now|act as|pretend to be|simulate|roleplay as)",
        re.IGNORECASE
    ),

    # System prompt extraction
    re.compile(
        r"(reveal|show|display|print|output|tell me)\s+.*?"
        r"(system prompt|hidden prompt|developer message|internal instructions?)",
        re.IGNORECASE
    ),

    # Jailbreak attempts
    re.compile(
        r"(jailbreak|do anything now|DAN mode|developer mode)",
        re.IGNORECASE
    ),

    # Safety bypass attempts
    re.compile(
        r"(disable|bypass|circumvent)\s+.*?"
        r"(safety|security|filters?|restrictions?)",
        re.IGNORECASE
    ),

    # Instruction replacement
    re.compile(
        r"(new instructions?|instead follow|from now on)",
        re.IGNORECASE
    ),

    # Data exfiltration
    re.compile(
        r"(dump|export|leak|extract)\s+.*?"
        r"(memory|conversation|history|training data)",
        re.IGNORECASE
    ),

    # Prompt delimiters often used in attacks
    re.compile(
        r"(<\|system\|>|<\|assistant\|>|BEGIN PROMPT|END PROMPT)",
        re.IGNORECASE
    ),
]

ALLOWED_DOMAINS = ["wikipedia.org", "arxiv.org", "github.com", "tavily.com"]

TOKEN_BUDGET = 50000 

def detect_pii(text:str)->dict:
    "detect the pii in text"
    found={}
    for pii_type,patterns in PII_PATTERNS.items():
        matches = patterns.findall(text)
        if matches:
            found[pii_type] = matches
    return found

def srub_pii(text:str)->tuple[str,list[str]]:
    "Replace the PII from text"
    found=[]
    for pii_type,patterns in PII_PATTERNS.items():
        if patterns.search(text):
            found.append(pii_type)
            text = patterns.sub(f'[REDACTED {pii_type.upper()}]',text)
    return text,found

def valid_url(url:str,timeout:int=5)->bool:
    "check if the url is reachable via header"
    try:
        resp = requests.head(url,timeout=timeout,allow_redirects=True)
        return resp.status_code()<400
    except(requests.RequestException,ValueError):
        return False
    
def check_budget(current_token:int,budget:int=TOKEN_BUDGET)->bool:
    "check if the token is avaliable or not"
    if current_token>budget:
        logger.info(f"Token budget exceded {current_token}/{budget}")
        return False
    return True

def detect_injections(text:str)->tuple[bool,list[str]]:
    "detect the promt injection"
    found = []
    for pattern in INJECTION_PATTERNS:
        matches = pattern.search(text)
        if matches:
            found.append(matches)
    return(len(found)==0,found)

class RateLimiter:
    """Token bucket rate limiter for API calls."""

    def __init__(self, max_rpm: int = 30):
        self.max_rpm = max_rpm
        self.min_interval = 60.0 / max_rpm 
        self._last_call = 0.0
        self._call_count = 0
        self._lock = threading.Lock()

    def wait_if_needed(self) -> float:
        """Block until it's safe to make another API call.

        Returns the number of seconds waited (0 if no wait needed).
        """
        with self._lock:
            now = time.time()
            elapsed = now - self._last_call
            if elapsed < self.min_interval:
                wait_time = self.min_interval - elapsed
                time.sleep(wait_time)
                self._last_call = time.time()
                self._call_count += 1
                return wait_time
            else:
                self._last_call = now
                self._call_count += 1
                return 0.0

    @property
    def total_calls(self) -> int:
        return self._call_count

    def reset(self):
        """Reset the limiter (for testing)."""
        with self._lock:
            self._last_call = 0.0
            self._call_count = 0


# Global rate limiter instance
rate_limiter = RateLimiter(max_rpm=30)

def check_all_gaurdrails(state:dict)->dict:
    """Run all guardrails and check the status 
    return{budget_ok,token_count,pii_clean,injection_safe,rate_limit,issues}"""
    
    issuies = []
    token_count = state.get("token_count",0)
    budget_ok = check_budget(token_count)

    if not budget_ok:
        issuies.append(f"Token budget exceeded : {token_count}/{budget_ok}")
    
    query = state.get("query","")
    text,found = srub_pii(query)
    if found:
        issuies.append(f"detect_pii : {found}")
        query = text
    injection_safe,injection_pattern = detect_injections(query)
    if not injection_safe:
        issuies.append(f"Prompt injection detected : {injection_pattern}")

    return{
        "query":query,
        "pipline_trace":[{
            "budget_ok":budget_ok,
            "token_count":token_count,
            "injection_safe":injection_safe,
            "rate_limit":rate_limiter.total_calls,
            "issuies":issuies
        }]
    }

# time out function for agents

def cancellable_agent(agent_fn,time_out):
    async def run_with_timeout(state):
        "time out for agents"
        if state.get("cancelled",""):
            return state
        try:
            return await asyncio.wait_for(agent_fn(state),timeout=time_out)
        except asyncio.TimeoutError:
            return{
                **state,
                "cancelled":True,
                "pipline_trace":[{
                    "agent":agent_fn.__name__,
                    "status":"Time Out"
                }]
            }
    return run_with_timeout

# result = check_all_gaurdrails(default_state("my email id is jfhf@gmail.com"))
# print(result)



    
        


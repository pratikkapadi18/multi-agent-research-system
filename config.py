import logging
import yaml
import os
from langchain_cohere import ChatCohere
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

_config = None
_CONFIG_PATH = os.path.join(os.path.dirname(__file__),"config","base.yaml")

def load_config(path:str = None)->dict:
    "Load the config"
    global _config
    if _config is not None and path is None:
        return _config
    config_path = path or _CONFIG_PATH
    try:
        with open(config_path,'r') as f:
            _config = yaml.safe_load(f)
            logger.info(f"Config loaded from {config_path}")
            return _config
    except FileNotFoundError:
        logger.warning(f"Config file did not found on {config_path} using default_config")
        return _default_config

def _default_config()->dict:
    "Fallback config wile yaml is missing"
    return{
        "model": {"name": "command-r", "provider": "cohere"},
        "budget": {"token_budget": 50000, "warn_at_percent": 80},
        "search": {"max_results": 5, "timeout_seconds": 10},
        "pipeline": {
            "max_sub_topics": 3,
            "max_revisions": 2,
            "quality_threshold": 0.4,
            "review_pass_score": 7,
        },
    }

def get_model()->str:
    "get the configured llm model name"
    cfg = load_config()
    llm = ChatCohere(temperature=0)
    return llm

def get_agent_config(agent_name:str)->dict:
    "get config of specific agent like (temp,max_tokens,etc)"
    cfg = load_config()
    return cfg.get("agents",{}).get(agent_name,{})

def get_pipline_config()->dict:
    "fetching the config of pipline"
    cfg = load_config()
    return cfg.get("pipeline",{
        "max_sub_topics": 3,
        "max_revisions": 2,
        "quality_threshold": 0.25,
        "review_pass_score": 7,
    })

def get_budget_config()->dict:
    "get token budget config"
    cfg = load_config()
    return cfg.get("budget",{"token_budget": 50000, "warn_at_percent": 80})

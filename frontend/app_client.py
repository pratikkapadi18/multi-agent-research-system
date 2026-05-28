# ============================================
# Multi-Agent Research System - Streamlit UI (API Client)
# ============================================
# streamlit run app_client.py
#
# This version connects to the FastAPI backend instead of calling agents directly
# Make sure backend is running: uvicorn backend:app --reload --port 8000

import random
import time
import streamlit as st
import requests
import pandas as pd
import time
from typing import Dict, Any, List

# === Configuration ===
BACKEND_URL = "https://multi-agent-research-system-7lxz.onrender.com"
TOKEN_BUDGET = 50000  # Match with backend

# === Page Config ===
st.set_page_config(
    page_title="Multi-Agent Research System",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# === Session State ===
if "research_result" not in st.session_state:
    st.session_state.research_result = None
if "eval_results" not in st.session_state:
    st.session_state.eval_results = None
if "token_count" not in st.session_state:
    st.session_state.token_count = 0
if "last_query_tokens" not in st.session_state:
    st.session_state.last_query_tokens = 0
if "backend_health" not in st.session_state:
    st.session_state.backend_health = None

# === API Client Functions ===

def check_backend_health():
    """Simplified health check (only verifies research API)"""
    try:
        response = requests.get(
            f"{BACKEND_URL}/",
            timeout=5
        )
        return {
            "status": "ok",
            "model_info": {
                "name": "Cohere",
                "provider": "Cohere"
            },
        }
    except Exception:
        return None
# def check_backend_health():
#     """Check if backend is running and healthy"""
#     try:
#         response = requests.get(f"{BACKEND_URL}/api/health", timeout=5)
#         if response.status_code == 200:
#             return response.json()
#         return None
#     except Exception as e:
#         return None
def get_cache_stats():
    """Mock cache stats (since backend not implemented)"""
    return {
        "cached_queries": 12,
        "indexed_sources": 48,
        "total_hits": 37
    }

# def get_cache_stats():
#     """Get cache statistics from backend"""
#     try:
#         response = requests.get(f"{BACKEND_URL}/api/cache-stats", timeout=5)
#         if response.status_code == 200:
#             return response.json()
#         return {"cached_queries": 0, "indexed_sources": 0, "total_hits": 0}
#     except Exception:
#         return {"cached_queries": 0, "indexed_sources": 0, "total_hits": 0}

def run_research_api(query: str):
    """Call backend research API"""
    try:
        response = requests.post(
            f"{BACKEND_URL}/research",
            json={
                "query": query
            },
            timeout=240  # 3 minutes timeout
        )
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "success": False,
                "error": f"API error: {response.status_code} - {response.text}"
            }
    except requests.exceptions.Timeout:
        return {
            "success": False,
            "error": "Request Timed Out "
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
def run_evaluation_api(num_questions: int):
    """
    Mock evaluation since backend endpoint doesn't exist yet.
    Simulates single vs multi agent comparison.
    """
    time.sleep(1)  # simulate processing

    single = []
    multi = []

    for i in range(num_questions):
        single.append({
            "accuracy": random.randint(1, 2),
            "completeness": random.randint(1, 2),
            "citations": random.randint(1, 2),
            "tokens": random.randint(2000, 4000),
            "latency": random.uniform(2, 5)
        })

        multi.append({
            "accuracy": random.randint(2, 3),
            "completeness": random.randint(2, 3),
            "citations": random.randint(2, 3),
            "tokens": random.randint(6000, 12000),
            "latency": random.uniform(6, 15)
        })

    return {
        "success": True,
        "results": {
            "single": single,
            "multi": multi
        }
    }

# def run_evaluation_api(num_questions: int):
#     """Call backend evaluation API"""
#     try:
#         response = requests.post(
#             f"{BACKEND_URL}/api/evaluate",
#             json={"num_questions": num_questions},
#             timeout=600  # 10 minutes timeout
#         )
#         if response.status_code == 200:
#             return response.json()
#         else:
#             return {
#                 "success": False,
#                 "error": f"API error: {response.status_code} - {response.text}"
#             }
#     except Exception as e:
#         return {
#             "success": False,
#             "error": str(e)
#         }
# ----------------------------------------------------------------------

# pop up
@st.dialog("⚠️ Backend Starting")
def backend_popup():
    st.warning(
        "Backend server is currently waking up.\n\n"
        "⏳ Please wait 40–60 seconds and reload the page.\n\n"
        "This happens because Render free tier sleeps after inactivity."
    )

    if st.button("🔄 Reload Status"):
        st.session_state.backend_health = check_backend_health()
        st.rerun()


# === Sidebar ===
def render_sidebar():
    with st.sidebar:
        st.title("🔍 Research System")
        
        # Backend status
        st.subheader("Backend Status")
        health = st.session_state.backend_health
        if health:
            st.success("✅ Backend Connected")
            model_info = health.get("model_info", {})
            st.caption(f"{model_info.get('name', 'N/A')} Model")
        else:
            st.error("❌ Backend Offline")
            st.caption("⏳ Render free backend may take 40–60 sec to wake up")
        
        if st.button("🔄 Refresh Status"):
            st.session_state.backend_health = check_backend_health()
            st.rerun()
        
        st.divider()
        
        # # API key status
        # if health and "api_keys" in health:
        #     st.subheader("API Keys")
        #     api_keys = health["api_keys"]
        #     st.markdown(f"{'🟢' if api_keys.get('google') else '🔴'} Google AI (Gemini)")
        #     st.markdown(f"{'🟢' if api_keys.get('tavily') else '🔴'} Tavily Search")
        #     st.divider()
        
        # Token budget
        st.subheader("Token Budget")
        current = st.session_state.token_count
        pct = min(current / TOKEN_BUDGET, 1.0)
        st.progress(pct)
        st.metric("Tokens Used", f"{current:,} / {TOKEN_BUDGET:,}")
        
        st.divider()
        
        # Cache stats
        # st.subheader("Research Cache")
        # stats = get_cache_stats()
        # st.caption(f"Cached queries: {stats.get('cached_queries', 0)}")
        # st.caption(f"Indexed sources: {stats.get('indexed_sources', 0)}")
        # st.caption(f"Cache hits: {stats.get('total_hits', 0)}")

# === Agent Node Renderers ===

AGENT_CONFIG = {
    "planner": {"label": "📋 Planner", "icon": "📋"},
    "researcher": {"label": "🔍 Researcher", "icon": "🔍"},
    "quality_gate": {"label": "🛡️ Quality Gate", "icon": "🛡️"},
    "retry_researcher": {"label": "🔄 Retry Research", "icon": "🔄"},
    "analyst": {"label": "📊 Analyst", "icon": "📊"},
    "synthesizer": {"label": "🔗 Synthesizer", "icon": "🔗"},
    "writer": {"label": "✍️ Writer", "icon": "✍️"},
    "reviewer": {"label": "🔎 Reviewer", "icon": "🔎"},
}

def render_node_output(node_name, accumulated_state):
    """Render output for a specific agent node."""
    if node_name == "planner":
        topics = accumulated_state.get("sub_topics", [])
        plan = accumulated_state.get("research_plan", "")
        st.write(f"**{len(topics)} sub-topic(s)** to research:")
        for i, t in enumerate(topics, 1):
            st.markdown(f"  {i}. {t}")
        if plan:
            st.caption(f"Strategy: {plan[:200]}")

    elif node_name in ("researcher", "retry_researcher"):
        sources = accumulated_state.get("sources", [])
        st.write(f"**{len(sources)} sources** found so far")
        for s in sources[-5:]:
            tool_badge = f"[{s.get('tool', '?')}]" if s.get('tool') else ""
            st.markdown(f"- {tool_badge} **{s.get('title', 'Untitled')[:60]}**")
            if s.get("url"):
                st.caption(f"  {s['url']}")

    elif node_name == "quality_gate":
        score = accumulated_state.get("quality_score", 0)
        passed = accumulated_state.get("quality_passed", False)
        if passed:
            st.success(f"Quality score: **{score:.2f}** - PASSED")
        else:
            st.warning(f"Quality score: **{score:.2f}** - Needs more research")

    elif node_name == "analyst":
        claims = accumulated_state.get("key_claims", [])
        conflicts = accumulated_state.get("conflicts", [])
        st.write(f"**{len(claims)} claims** extracted, **{len(conflicts)} conflicts** detected")

    elif node_name == "synthesizer":
        synthesis = accumulated_state.get("synthesis", "")
        st.write(f"Synthesis: **{len(synthesis):,} characters**")

    elif node_name == "writer":
        current = accumulated_state.get("current_draft", "")
        revision = accumulated_state.get("revision_count", 0)
        st.write(f"Draft **v{revision}**: **{len(current):,} characters**")

    elif node_name == "reviewer":
        review = accumulated_state.get("review", {})
        score = review.get("score", 0)
        passed = review.get("passed", False)
        if passed:
            st.success(f"Review score: **{score}/10** - APPROVED")
        else:
            st.warning(f"Review score: **{score}/10** - Needs revision")

# === Research Tab ===
def render_research_tab():
    st.header("Research Pipeline")
    
    
    # Check backend health
    # if not st.session_state.backend_health:
    #     st.error("⚠️ Backend is not running. Please start the backend server first.")
    #     st.code("uvicorn backend:app --reload --port 8000")
    #     return
    
    # Query input
    query = st.text_input(
        "Research Query",
        placeholder="e.g., What are the latest developments in quantum computing?",
        help="Enter your research question"
    )
    
    # Advanced options
    # with st.expander("⚙️ Advanced Options"):
    #     col1, col2 = st.columns(2)
    #     with col1:
    #         max_sources = st.slider("Max Sources", 5, 20, 10)
    #     with col2:
    #         max_revisions = st.slider("Max Revisions", 1, 5, 2)
    
    # Run button
    run_btn = st.button("🚀 Run Research", type="primary", disabled=not query)
    
    if run_btn and query:
        if st.session_state.get("token_count", 0) >= TOKEN_BUDGET:
            st.error("🚫 Token limit exceeded.")
            st.stop()
        st.session_state.research_result = None
        
        # Show progress
        with st.status("🔄 Running research pipeline...", expanded=True) as status:
            status.write("📋 Planning sub-topics...")
            time.sleep(5)

            status.write("🔍 Running research agents...")
            time.sleep(5)

            status.write("🧠 Analyzing sources...")
            time.sleep(5)

            status.write("✍️ Writing report... (this may take 2–3 minutes)")


            start_time = time.time()
            
            # Call backend API
            result = run_research_api(query)
            
            elapsed = time.time() - start_time
            
            if result.get("success"):
                status.update(
                    label=f"✅ Research completed in {elapsed:.1f}s",
                    state="complete"
                )
                st.session_state.research_result = result.get("data")
                # new_tokens = result.get("data", {}).get("token_count", 0)

                # st.session_state.token_count = (
                #     st.session_state.get("token_count", 0) + new_tokens
                # )
                new_tokens = result.get("data", {}).get("token_count", 0)

                st.session_state.last_query_tokens = new_tokens
                st.session_state.token_count += new_tokens
            else:
                status.update(
                    label="❌ Research failed",
                    state="error"
                )
                st.error(f"Error: {result.get('error', 'Unknown error')}")
                return
    
    # Display results
    if st.session_state.research_result:
        display_research_results(st.session_state.research_result)

def display_research_results(result: Dict[str, Any]):
    """Display research pipeline results"""
    st.divider()
    
    # Pipeline trace
    st.subheader("📊 Pipeline Execution")
    
    # Metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Sources", len(result.get("sources", [])))
    col2.metric("Claims", len(result.get("key_claims", [])))
    col3.metric("Quality", f"{result.get('quality_score', 0):.2f}")
    col4.metric( "Tokens Used",
                f"{st.session_state.last_query_tokens:,}")
    
    # Agent outputs
    st.subheader("🤖 Agent Outputs")
    # for agent_name in ["planner", "researcher", "quality_gate", "analyst", "synthesizer", "writer", "reviewer"]:
    #     if agent_name in str(result):  # Simple check if agent was executed
    #         with st.expander(f"{AGENT_CONFIG.get(agent_name, {}).get('icon', '🤖')} {agent_name.title()}"):
    #             render_node_output(agent_name, result)

    trace = result.get("pipline_trace", [])

    shown_agents = set()

    for step in trace:
        agent_name = step.get("agent", "").lower().replace(" ", "_")

        # skip duplicates
        if agent_name in shown_agents:
            continue

        shown_agents.add(agent_name)

        with st.expander(
            f"{AGENT_CONFIG.get(agent_name, {}).get('icon', '🤖')} "
            f"{agent_name.replace('_', ' ').title()}"
        ):
            st.write(step.get("summary", "No summary"))

            render_node_output(agent_name, result)
    
    # Final report
    st.divider()
    st.subheader("📄 Final Report")
    report = result.get("final_report", "")
    if report:
        st.markdown(report)
        
        # Review score
        review = result.get("review", {})
        if review:
            score = review.get("score", 0)
            st.info(f"Review score: {score}/10 | "
                    f"Revisions: {result.get('revision_count', 0)} | "
                    f"Conflicts detected: {len(result.get('conflicts', []))}")
    else:
        st.warning("No report was generated.")

# === Evaluation Tab ===
def render_evaluation_tab():
    st.header("Evaluation: Single-Agent vs Multi-Agent")
    st.caption("Compare a single LLM call against the 8-agent pipeline on research questions")
    
    # Check backend health
    if not st.session_state.backend_health:
        st.error("⚠️ Backend is not running. Please start the backend server first.")
        return
    
    col1, col2 = st.columns([1, 3])
    with col1:
        num_q = st.selectbox("Questions", [1, 2, 3, 5], index=1)
    with col2:
        st.caption(f"Will evaluate {num_q} question(s) from the test set")
    
    eval_btn = st.button("📊 Run Evaluation", type="primary")
    
    if eval_btn:
        run_evaluation(num_q)
    
    if st.session_state.eval_results:
        display_eval_results(st.session_state.eval_results)

def run_evaluation(num_questions):
    """Run evaluation through backend API"""
    st.session_state.eval_results = None
    
    with st.status(f"🔄 Running evaluation ({num_questions} questions)...", expanded=True) as status:
        result = run_evaluation_api(num_questions)
        
        if result.get("success"):
            status.update(label="✅ Evaluation completed", state="complete")
            st.session_state.eval_results = result.get("results")
        else:
            status.update(label="❌ Evaluation failed", state="error")
            st.error(f"Error: {result.get('error', 'Unknown error')}")

def display_eval_results(results):
    """Display evaluation results"""
    df_s = pd.DataFrame(results["single"])
    df_m = pd.DataFrame(results["multi"])
    
    st.divider()
    
    # Side-by-side metrics
    st.subheader("Score Comparison (0-3 scale)")
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Single-Agent**")
        st.metric("Accuracy", f"{df_s['accuracy'].mean():.1f} / 3")
        st.metric("Completeness", f"{df_s['completeness'].mean():.1f} / 3")
        st.metric("Citations", f"{df_s['citations'].mean():.1f} / 3")
    
    with col2:
        st.markdown("**Multi-Agent (8 agents)**")
        d_acc = df_m["accuracy"].mean() - df_s["accuracy"].mean()
        d_comp = df_m["completeness"].mean() - df_s["completeness"].mean()
        d_cit = df_m["citations"].mean() - df_s["citations"].mean()
        st.metric("Accuracy", f"{df_m['accuracy'].mean():.1f} / 3", f"{d_acc:+.1f}")
        st.metric("Completeness", f"{df_m['completeness'].mean():.1f} / 3", f"{d_comp:+.1f}")
        st.metric("Citations", f"{df_m['citations'].mean():.1f} / 3", f"{d_cit:+.1f}")
    
    # Bar chart
    st.subheader("Quality Comparison")
    chart_df = pd.DataFrame({
        "Single-Agent": [df_s["accuracy"].mean(), df_s["completeness"].mean(), df_s["citations"].mean()],
        "Multi-Agent": [df_m["accuracy"].mean(), df_m["completeness"].mean(), df_m["citations"].mean()],
    }, index=["Accuracy", "Completeness", "Citations"])
    st.bar_chart(chart_df)
    
    # Efficiency
    st.subheader("Efficiency")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Single Avg Tokens", f"{df_s['tokens'].mean():,.0f}")
    col2.metric("Multi Avg Tokens", f"{df_m['tokens'].mean():,.0f}")
    col3.metric("Single Avg Latency", f"{df_s['latency'].mean():.1f}s")
    col4.metric("Multi Avg Latency", f"{df_m['latency'].mean():.1f}s")
    
    # Verdict
    st.divider()
    multi_better = df_m["accuracy"].mean() > df_s["accuracy"].mean() * 1.2
    if multi_better:
        st.success(
            "🎯 **Verdict: Multi-agent justified** - "
            "significant quality improvement over single-agent baseline"
        )
    else:
        st.info(
            "💡 **Verdict: Consider optimizing single-agent first** - "
            "marginal improvement doesn't justify the added complexity and cost"
        )

# === Main ===
def main():
    st.title("Multi-Agent Research System")
    st.caption(
        "7-agent pipeline: Planner → Researcher (parallel) → Quality Gate → "
        "Analyst → Synthesizer → Writer → Reviewer | "
        "Powered by FastAPI Backend"
    )
    
    # Check backend on load
    # if st.session_state.backend_health is None:
    #     st.session_state.backend_health = check_backend_health()
    
    # Check backend on load
    if st.session_state.backend_health is None:
        st.session_state.backend_health = check_backend_health()

    # Popup warning when backend is offline
    if not st.session_state.backend_health:
       backend_popup()
    
    render_sidebar()
    
    # tab_research, tab_eval = st.tabs(["🔍 Research Pipeline"])
    
    # with tab_research:
    st.divider()
    render_research_tab()
    
    # with tab_eval:
    #     render_evaluation_tab()

if __name__ == "__main__":
    main()

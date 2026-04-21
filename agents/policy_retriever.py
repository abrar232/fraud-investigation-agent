"""
Policy retriever agent — RAG agent.
Formulates a semantic search query from the case context,
retrieves relevant policy chunks from OpenSearch,
and formats them as context for the decision orchestrator.
"""

from langchain_core.messages import HumanMessage
from langchain_anthropic import ChatAnthropic
from config import settings
from state import FraudInvestigationState
from rag.retriever import retrieve_policy_chunks, format_policy_context

llm = ChatAnthropic(
    model=settings.primary_model,
    api_key=settings.anthropic_api_key,
    max_tokens=256,
)

QUERY_FORMULATION_PROMPT = """You are a compliance analyst at American Express.
Given this fraud/dispute case, write a short search query (max 15 words) to retrieve
the most relevant internal policy documents.

Case Type: {case_type}
Case Description: {raw_input}
Analyst Findings: {anomaly_findings}

Respond with the search query only. No explanation."""


def policy_retriever_node(state: FraudInvestigationState) -> dict:
    # ── Step 1: LLM formulates the search query ─────────────────────────────
    prompt = QUERY_FORMULATION_PROMPT.format(
        case_type=state["case_type"],
        raw_input=state["raw_input"],
        anomaly_findings=state.get("anomaly_findings", "")[:500],
    )
    query_response = llm.invoke([HumanMessage(content=prompt)])
    search_query = query_response.content.strip()

    # ── Step 2: Semantic retrieval from OpenSearch ──────────────────────────
    try:
        chunks = retrieve_policy_chunks(search_query, top_k=settings.max_retrieval_chunks)
        policy_context = format_policy_context(chunks)
    except Exception as e:
        chunks = []
        policy_context = f"Policy retrieval unavailable: {str(e)}"

    trace_entry = HumanMessage(
        content=f"[POLICY_RETRIEVER] Query: '{search_query}'. "
                f"Retrieved {len(chunks)} policy chunk(s) from OpenSearch.",
        name="policy_retriever"
    )

    return {
        "retrieved_policy_chunks": chunks,
        "policy_context": policy_context,
        "agent_trace": [trace_entry],
    }
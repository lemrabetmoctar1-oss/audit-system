"""
Agent 4: KNOWLEDGE RAG
Searches the RAG database for similar vulnerabilities and attack patterns.
This is the agent that makes the system "experienced" by learning from 2000+ reports.
"""

import json
from state import AuditState, AttackPattern
from tools.llm import call_llm
from rag.database import search_rag, get_rag_stats


KNOWLEDGE_RAG_SYSTEM_PROMPT = """You are a security knowledge specialist with access to 2000+ audit reports.
Your job is to find patterns from past audits that are relevant to the current target.

You will:
1. Search the RAG database for similar vulnerabilities
2. Identify attack patterns that apply to this contract
3. Provide context from real past exploits
4. Suggest attack angles based on historical findings

Think about:
- What similar bugs have been found in similar protocols?
- What attack patterns apply to this type of contract?
- What did real auditors miss in similar contracts?
- What were the most severe findings in similar protocols?

Output as JSON:
{
    "relevant_patterns": [
        {
            "pattern_name": "name",
            "description": "description",
            "severity": "Critical/High/Medium/Low",
            "applicability": "how this applies to the current contract",
            "source_report": "which audit report this came from"
        }
    ],
    "similar_vulnerabilities": [
        {
            "vulnerability": "description",
            "protocol": "which protocol it was found in",
            "impact": "what was the impact",
            "how_to_test": "how to check if this contract has the same issue"
        }
    ],
    "attack_suggestions": [
        "specific attack to try based on RAG findings"
    ],
    "historical_context": "summary of relevant findings from past audits"
}
"""


def knowledge_rag_agent(state: AuditState) -> AuditState:
    """
    Knowledge RAG agent: search for similar vulnerabilities.
    """
    print("[KNOWLEDGE RAG] Searching knowledge base...")

    # Check RAG stats
    try:
        stats = get_rag_stats()
        print(f"[KNOWLEDGE RAG] Database has {stats['total_documents']} documents")
    except Exception as e:
        print(f"[KNOWLEDGE RAG] Warning: RAG database not ready ({e})")
        stats = {"total_documents": 0}

    contract_source = state.get("contract_source", "")
    logic_data = state.get("logic_data", {})
    invariants = state.get("invariants", [])

    # Build search queries
    search_queries = []

    # Search by protocol type
    protocol_name = logic_data.get("protocol_name", "")
    if protocol_name:
        search_queries.append(f"{protocol_name} vulnerability audit")

    # Search by invariants
    for invariant in invariants[:5]:
        search_queries.append(f"invariant violation: {invariant}")

    # Search by key functions
    key_functions = logic_data.get("key_functions", {})
    for func_name in list(key_functions.keys())[:5]:
        search_queries.append(f"{func_name} bug vulnerability")

    # Search for business logic bugs
    search_queries.append("business logic vulnerability smart contract")
    search_queries.append("economic attack DeFi protocol")

    # Execute searches
    all_results = []
    for query in search_queries:
        try:
            results = search_rag(query, n_results=5)
            if results and results.get("documents"):
                for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
                    all_results.append({
                        "query": query,
                        "document": doc[:1000],
                        "metadata": meta,
                    })
        except Exception as e:
            print(f"[KNOWLEDGE RAG] Search failed for '{query}': {e}")

    # Use LLM to analyze RAG results
    rag_context = json.dumps(all_results[:20], indent=2)[:8000]

    user_message = f"""
Protocol: {protocol_name}

Invariants to test:
{json.dumps(invariants, indent=2)[:2000]}

Key functions:
{json.dumps(key_functions, indent=2)[:2000]}

RAG Search Results (from 2000+ audit reports):
{rag_context}

Based on these RAG results, identify relevant attack patterns and suggest specific attacks to try.
Output the structured JSON as instructed.
"""

    result = call_llm(
        agent_name="knowledge_rag",
        system_prompt=KNOWLEDGE_RAG_SYSTEM_PROMPT,
        user_message=user_message,
    )

    # Update state
    state["rag_done"] = True
    state["current_agent"] = "knowledge_rag"
    state["turn_count"] = state.get("turn_count", 0) + 1

    try:
        rag_data = json.loads(result)
        state["rag_data"] = rag_data
        state["relevant_patterns"] = rag_data.get("relevant_patterns", [])
        state["similar_vulnerabilities"] = rag_data.get("similar_vulnerabilities", [])

        print(f"[KNOWLEDGE RAG] Relevant patterns: {len(state['relevant_patterns'])}")
        print(f"[KNOWLEDGE RAG] Similar vulnerabilities: {len(state['similar_vulnerabilities'])}")
        print(f"[KNOWLEDGE RAG] Attack suggestions: {len(rag_data.get('attack_suggestions', []))}")
    except json.JSONDecodeError:
        state["rag_data"] = {"raw_output": result}
        print("[KNOWLEDGE RAG] Warning: Could not parse LLM output as JSON")

    print("[KNOWLEDGE RAG] Done.")
    return state

"""
LangGraph orchestration for the Audit System.
Defines the graph: how agents connect, communicate, and pass data.
"""

from langgraph.graph import StateGraph, END
from state import AuditState
from config import MAX_TOTAL_TURNS

# Import all agents
from agents.recon import recon_agent
from agents.logic_mapper import logic_mapper_agent
from agents.attacker import attacker_agent
from agents.knowledge_rag import knowledge_rag_agent
from agents.poc_builder import poc_builder_agent
from agents.reasoning import reasoning_agent
from agents.reporter import reporter_agent


def get_next_agent(state: AuditState) -> str:
    """
    Determine which agent should run next based on current state.
    Sequential pipeline: Recon → Logic Mapper → RAG → Attacker → PoC → Reasoning → Reporter
    """
    if state.get("turn_count", 0) >= MAX_TOTAL_TURNS:
        return "reporter"

    if not state.get("recon_done", False):
        return "recon"
    elif not state.get("logic_mapper_done", False):
        return "logic_mapper"
    elif not state.get("rag_done", False):
        return "knowledge_rag"
    elif not state.get("attacker_done", False):
        return "attacker"
    elif not state.get("poc_done", False):
        return "poc_builder"
    elif not state.get("reasoning_done", False):
        return "reasoning"
    elif not state.get("report_done", False):
        return "reporter"
    else:
        return END


def build_graph():
    """
    Build the LangGraph graph with all 7 agents.
    """
    graph = StateGraph(AuditState)

    # Add all nodes
    graph.add_node("recon", recon_agent)
    graph.add_node("logic_mapper", logic_mapper_agent)
    graph.add_node("knowledge_rag", knowledge_rag_agent)
    graph.add_node("attacker", attacker_agent)
    graph.add_node("poc_builder", poc_builder_agent)
    graph.add_node("reasoning", reasoning_agent)
    graph.add_node("reporter", reporter_agent)

    # Set entry point
    graph.set_entry_point("recon")

    # Define edges (sequential pipeline)
    graph.add_edge("recon", "logic_mapper")
    graph.add_edge("logic_mapper", "knowledge_rag")
    graph.add_edge("knowledge_rag", "attacker")
    graph.add_edge("attacker", "poc_builder")
    graph.add_edge("poc_builder", "reasoning")
    graph.add_edge("reasoning", "reporter")
    graph.add_edge("reporter", END)

    # Compile
    compiled_graph = graph.compile()

    return compiled_graph


def run_audit(target_repo: str, chain: str = "ethereum") -> AuditState:
    """
    Run a full audit on a target repository.
    """
    graph = build_graph()

    initial_state = AuditState(
        target_repo=target_repo,
        target_contracts=[],
        chain=chain,
        contract_source="",
        contract_files={},
        documentation="",
        dependencies=[],
        recon_done=False,
        protocol_model=None,
        invariants=[],
        logic_mapper_done=False,
        relevant_patterns=[],
        similar_vulnerabilities=[],
        rag_done=False,
        findings=[],
        attack_log=[],
        attacker_done=False,
        poc_results=[],
        poc_done=False,
        scored_findings=[],
        false_positives_removed=[],
        reasoning_done=False,
        final_report="",
        report_done=False,
        current_agent="recon",
        turn_count=0,
        errors=[],
        start_time="",
        status="running",
    )

    print(f"\n{'='*60}")
    print(f"AUDIT SYSTEM v0.1.0")
    print(f"Target: {target_repo}")
    print(f"Chain: {chain}")
    print(f"{'='*60}\n")

    final_state = graph.invoke(initial_state)

    print(f"\n{'='*60}")
    print(f"AUDIT COMPLETE")
    print(f"Status: {final_state.get('status', 'unknown')}")
    print(f"Findings: {len(final_state.get('findings', []))}")
    print(f"{'='*60}\n")

    return final_state


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python graph.py <repo_url_or_path> [chain]")
        sys.exit(1)

    target = sys.argv[1]
    chain = sys.argv[2] if len(sys.argv) > 2 else "ethereum"
    result = run_audit(target, chain)

"""
Agent 3: ATTACKER
The core security analysis agent. Finds vulnerabilities using multi-pass attacking,
anomaly detection, economic attack modeling, and RAG knowledge.
"""

import json
from state import AuditState, Finding
from tools.llm import call_llm
from tools.static_analysis import run_all_static_analysis
import uuid


ATTACKER_SYSTEM_PROMPT = """You are an elite smart contract penetration tester.
Your job is to find EVERY possible vulnerability in the target contract.

You have access to:
1. The full source code
2. The protocol model and invariants
3. Similar vulnerabilities from 2000+ audit reports
4. Static analysis results (Slither, Aderyn, Echidna)

You will perform MULTI-PASS ATTACKING:

Pass 1: Reentrancy
- Check all external calls for reentrancy vulnerabilities
- Look for state changes after external calls
- Check cross-function reentrancy
- Check read-only reentrancy

Pass 2: Access Control
- Check all privileged functions for missing access controls
- Look for tx.origin usage
- Check for signature replay attacks
- Verify role-based access is properly implemented

Pass 3: Economic Attacks
- Flash loan attack vectors
- Oracle manipulation possibilities
- Sandwich attack vulnerability
- MEV extraction opportunities
- Liquidity pool manipulation

Pass 4: Logic Bugs
- Compare intent vs implementation
- Test all invariants
- Look for rounding errors
- Check for integer overflow/underflow
- Verify state machine correctness

Pass 5: Cross-Protocol
- Check interactions with external protocols
- Look for composability risks
- Verify assumptions about external contracts
- Check for cross-contract reentrancy

For EACH finding, output:
{
    "findings": [
        {
            "id": "unique_id",
            "title": "short title",
            "description": "detailed description",
            "severity": "Critical/High/Medium/Low/Informational",
            "confidence": 0.0-1.0,
            "contract": "ContractName",
            "line_numbers": [123, 124],
            "code_snippet": "relevant code",
            "attack_vector": "step by step attack",
            "economic_impact": "what can be lost",
            "recommendation": "how to fix",
            "category": "reentrancy/access_control/economic/logic/cross_protocol",
            "rag_similar": "similar finding from RAG if any"
        }
    ],
    "attack_log": [
        "Attempted X attack on function Y - result: found/did not find"
    ],
    "summary": "overall assessment"
}

Be THOROUGH. Finding nothing is failure. Real auditors always find something.
If you think something "feels off" even if you can't prove it, flag it as Informational.
"""


def attacker_agent(state: AuditState) -> AuditState:
    """
    Attacker agent: find vulnerabilities through multi-pass attacking.
    """
    print("[ATTACKER] Starting multi-pass attack...")

    contract_source = state.get("contract_source", "")
    contract_files = state.get("contract_files", {})
    logic_data = state.get("logic_data", {})
    invariants = state.get("invariants", [])
    rag_data = state.get("rag_data", {})
    protocol_model = state.get("protocol_model")

    # ── Step 1: Run static analysis tools ───────────────────
    print("[ATTACKER] Running static analysis tools...")

    static_results = {}
    target_path = state.get("target_repo", "")

    # Run Slither on each contract file
    for filename, source in contract_files.items():
        if target_path and not target_path.startswith("http"):
            filepath = f"{target_path}/{filename}"
            try:
                slither_result = run_all_static_analysis(filepath)
                static_results[filename] = slither_result
                total = slither_result.get("total_findings", 0)
                print(f"  [Slither/Aderyn] {filename}: {total} findings")
            except Exception as e:
                print(f"  [Slither/Aderyn] {filename}: Error - {e}")

    # ── Step 2: Prepare context for LLM ─────────────────────
    attack_suggestions = rag_data.get("attack_suggestions", [])
    similar_vulns = rag_data.get("similar_vulnerabilities", [])
    patterns = rag_data.get("relevant_patterns", [])

    user_message = f"""
=== PROTOCOL MODEL ===
Name: {protocol_model.name if protocol_model else 'Unknown'}
Purpose: {protocol_model.purpose if protocol_model else 'Unknown'}
Economic Model: {protocol_model.economic_model if protocol_model else 'Unknown'}

=== INVARIANTS TO TEST ===
{json.dumps(invariants, indent=2)[:3000]}

=== INTENT VS IMPLEMENTATION GAPS ===
{json.dumps(logic_data.get('intent_vs_implementation_gaps', []), indent=2)[:2000]}

=== BUSINESS LOGIC RISKS ===
{json.dumps(logic_data.get('business_logic_risks', []), indent=2)[:2000]}

=== RAG ATTACK SUGGESTIONS ===
{json.dumps(attack_suggestions, indent=2)[:2000]}

=== SIMILAR VULNERABILITIES FROM PAST AUDITS ===
{json.dumps(similar_vulns, indent=2)[:2000]}

=== RELEVANT ATTACK PATTERNS ===
{json.dumps(patterns, indent=2)[:2000]}

=== STATIC ANALYSIS RESULTS ===
{json.dumps({k: v.get('total_findings', 0) for k, v in static_results.items()}, indent=2)}

=== SOURCE CODE ===
{contract_source[:20000]}

Perform all 5 attack passes as instructed. Output the structured JSON.
Be THOROUGH. Find EVERYTHING.
"""

    # ── Step 3: Run the Attacker LLM ────────────────────────
    result = call_llm(
        agent_name="attacker",
        system_prompt=ATTACKER_SYSTEM_PROMPT,
        user_message=user_message,
        max_tokens=8000,
    )

    # ── Step 4: Parse and update state ──────────────────────
    state["attacker_done"] = True
    state["current_agent"] = "attacker"
    state["turn_count"] = state.get("turn_count", 0) + 1

    findings = []
    attack_log = []

    try:
        attack_data = json.loads(result)
        raw_findings = attack_data.get("findings", [])
        attack_log = attack_data.get("attack_log", [])

        for raw in raw_findings:
            finding = Finding(
                id=raw.get("id", str(uuid.uuid4())[:8]),
                agent="attacker",
                title=raw.get("title", "Unknown"),
                description=raw.get("description", ""),
                severity=raw.get("severity", "Unknown"),
                confidence=raw.get("confidence", 0.5),
                contract=raw.get("contract", ""),
                line_numbers=raw.get("line_numbers", []),
                code_snippet=raw.get("code_snippet", ""),
                attack_vector=raw.get("attack_vector", ""),
                economic_impact=raw.get("economic_impact", ""),
                recommendation=raw.get("recommendation", ""),
                similar_findings_rag=raw.get("rag_similar", []),
            )
            findings.append(finding)

        # Also add static analysis findings
        for filename, tool_results in static_results.items():
            for sf in tool_results.get("combined_findings", []):
                finding = Finding(
                    id=str(uuid.uuid4())[:8],
                    agent="static_analysis",
                    title=sf.get("title", sf.get("source_tool", "Unknown")),
                    description=str(sf.get("details", sf))[:500],
                    severity="Unknown",
                    confidence=0.7,
                    contract=filename,
                )
                findings.append(finding)

        state["findings"] = findings
        state["attack_log"] = attack_log

        print(f"[ATTACKER] Findings: {len(findings)}")
        print(f"[ATTACKER] Attack attempts: {len(attack_log)}")

        # Print summary by severity
        severity_counts = {}
        for f in findings:
            severity_counts[f.severity] = severity_counts.get(f.severity, 0) + 1
        for sev, count in sorted(severity_counts.items()):
            print(f"  {sev}: {count}")

    except json.JSONDecodeError:
        state["findings"] = []
        state["attack_log"] = [result[:500]]
        print("[ATTACKER] Warning: Could not parse LLM output as JSON")

    print("[ATTACKER] Done.")
    return state

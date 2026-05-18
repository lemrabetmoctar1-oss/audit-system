"""
Agent 6: REASONING
Scores severity, kills false positives, adds context.
This is the quality control agent.
"""

import json
from state import AuditState, Finding
from tools.llm import call_llm


REASONING_SYSTEM_PROMPT = """You are a senior audit reviewer. Your job is to review all findings
and determine which are real vulnerabilities and which are false positives.

For each finding, you will:
1. Verify the vulnerability is REAL (not a false positive)
2. Score severity accurately (Critical/High/Medium/Low/Informational)
3. Assess confidence (0.0 to 1.0)
4. Add business logic context
5. Assess economic impact
6. Kill false positives with explanation

Severity Guide:
- CRITICAL: Direct loss of funds, complete protocol compromise
- HIGH: Significant fund risk, major logic bugs
- MEDIUM: Limited fund risk, edge case vulnerabilities
- LOW: Minor issues, best practice violations
- INFORMATIONAL: Code quality, gas optimization, suggestions

False Positive Checks:
- Is the access control actually missing or just different than expected?
- Is the reentrancy actually possible given the call flow?
- Is the oracle manipulation realistic given the protocol's design?
- Are the pre-conditions for the attack actually achievable?

Output as JSON:
{
    "reviewed_findings": [
        {
            "id": "finding id",
            "is_real": true/false,
            "severity": "Critical/High/Medium/Low/Informational",
            "confidence": 0.0-1.0,
            "reasoning": "why this is real or false positive",
            "economic_impact": "what can be lost in USD terms",
            "business_logic_context": "how this fits into the protocol",
            "false_positive_reason": "if false positive, why"
        }
    ],
    "false_positives_removed": ["id1", "id2"],
    "summary": "overall quality assessment"
}
"""


def reasoning_agent(state: AuditState) -> AuditState:
    """
    Reasoning agent: review and score all findings.
    """
    print("[REASONING] Reviewing findings...")

    findings = state.get("findings", [])
    poc_results = state.get("poc_results", [])
    protocol_model = state.get("protocol_model")

    if not findings:
        print("[REASONING] No findings to review")
        state["reasoning_done"] = True
        state["scored_findings"] = []
        state["false_positives_removed"] = []
        return state

    # Prepare findings for review
    findings_data = []
    for f in findings:
        finding_dict = {
            "id": f.id,
            "title": f.title,
            "description": f.description,
            "severity": f.severity,
            "confidence": f.confidence,
            "contract": f.contract,
            "attack_vector": f.attack_vector,
            "code_snippet": f.code_snippet,
            "recommendation": f.recommendation,
        }

        # Add PoC result if available
        for poc in poc_results:
            if poc.get("finding_id") == f.id:
                finding_dict["poc_status"] = poc.get("status")
                finding_dict["poc_success"] = poc.get("success")
                finding_dict["poc_output"] = poc.get("output", "")[:500]
                break

        findings_data.append(finding_dict)

    user_message = f"""
Protocol: {protocol_model.name if protocol_model else 'Unknown'}
Purpose: {protocol_model.purpose if protocol_model else 'Unknown'}

Findings to review ({len(findings_data)}):
{json.dumps(findings_data, indent=2)[:15000]}

Review each finding. Determine if it's real or false positive.
Score severity accurately. Assess economic impact.
Output the structured JSON as instructed.
"""

    result = call_llm(
        agent_name="reasoning",
        system_prompt=REASONING_SYSTEM_PROMPT,
        user_message=user_message,
        max_tokens=6000,
    )

    # Update state
    state["reasoning_done"] = True
    state["current_agent"] = "reasoning"
    state["turn_count"] = state.get("turn_count", 0) + 1

    try:
        reasoning_data = json.loads(result)
        reviewed = reasoning_data.get("reviewed_findings", [])
        false_positives = reasoning_data.get("false_positives_removed", [])

        # Update findings with reviewed data
        scored_findings = []
        for f in findings:
            review = next((r for r in reviewed if r.get("id") == f.id), None)
            if review:
                f.severity = review.get("severity", f.severity)
                f.confidence = review.get("confidence", f.confidence)
                f.economic_impact = review.get("economic_impact", "")
                f.false_positive = not review.get("is_real", True)
            scored_findings.append(f)

        state["scored_findings"] = scored_findings
        state["false_positives_removed"] = false_positives

        real_findings = [f for f in scored_findings if not f.false_positive]
        print(f"[REASONING] Total findings: {len(findings)}")
        print(f"[REASONING] False positives removed: {len(false_positives)}")
        print(f"[REASONING] Real findings: {len(real_findings)}")

        severity_counts = {}
        for f in real_findings:
            severity_counts[f.severity] = severity_counts.get(f.severity, 0) + 1
        for sev, count in sorted(severity_counts.items()):
            print(f"  {sev}: {count}")

    except json.JSONDecodeError:
        state["scored_findings"] = findings
        state["false_positives_removed"] = []
        print("[REASONING] Warning: Could not parse LLM output as JSON")

    print("[REASONING] Done.")
    return state

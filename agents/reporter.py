"""
Agent 7: REPORTER
Formats the final audit report with all findings, evidence, and recommendations.
Produces a professional-grade audit report.
"""

from state import AuditState
from tools.llm import call_llm
from datetime import datetime


REPORTER_SYSTEM_PROMPT = """You are a professional audit report writer.
Your job is to produce a clean, professional audit report.

The report should include:
1. Executive Summary
2. Scope
3. Methodology
4. Findings (organized by severity)
5. Each finding should have:
   - Title
   - Severity
   - Description
   - Affected Code
   - Attack Vector
   - Economic Impact
   - Proof of Concept (if available)
   - Recommendation
6. Conclusion

Format in Markdown. Be professional and clear.
"""


def reporter_agent(state: AuditState) -> AuditState:
    """
    Reporter agent: format the final audit report.
    """
    print("[REPORTER] Generating final report...")

    scored_findings = state.get("scored_findings", state.get("findings", []))
    protocol_model = state.get("protocol_model")
    poc_results = state.get("poc_results", [])
    false_positives = state.get("false_positives_removed", [])
    attack_log = state.get("attack_log", [])

    # Filter out false positives
    real_findings = [f for f in scored_findings if not f.false_positive]

    # Sort by severity
    severity_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Informational": 4}
    real_findings.sort(key=lambda f: severity_order.get(f.severity, 5))

    # Prepare findings text
    findings_text = ""
    for i, f in enumerate(real_findings, 1):
        findings_text += f"""
### {i}. [{f.severity}] {f.title}

**Contract:** {f.contract}
**Confidence:** {f.confidence:.0%}

**Description:**
{f.description}

**Attack Vector:**
{f.attack_vector}

**Affected Code:**
```
{f.code_snippet[:500]}
```

**Economic Impact:**
{f.economic_impact}

**Recommendation:**
{f.recommendation}

---
"""

    # PoC results
    poc_text = ""
    for poc in poc_results:
        poc_text += f"""
### PoC: {poc.get('title', 'Unknown')}
Status: {poc.get('status', 'unknown')}
Success: {poc.get('success', 'N/A')}

```solidity
{poc.get('poc_code', '')[:1000]}
```

"""

    user_message = f"""
Protocol: {protocol_model.name if protocol_model else 'Unknown'}
Purpose: {protocol_model.purpose if protocol_model else 'Unknown'}
Audit Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}

Summary:
- Total findings: {len(scored_findings)}
- False positives removed: {len(false_positives)}
- Real findings: {len(real_findings)}
- Attack attempts: {len(attack_log)}

Findings:
{findings_text}

PoC Results:
{poc_text}

Format this into a professional audit report in Markdown.
"""

    result = call_llm(
        agent_name="reporter",
        system_prompt=REPORTER_SYSTEM_PROMPT,
        user_message=user_message,
        max_tokens=8000,
    )

    state["final_report"] = result
    state["report_done"] = True
    state["current_agent"] = "reporter"
    state["status"] = "completed"
    state["turn_count"] = state.get("turn_count", 0) + 1

    # Save report to file
    report_path = f"audit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    try:
        with open(report_path, "w") as f:
            f.write(result)
        print(f"[REPORTER] Report saved to: {report_path}")
    except Exception as e:
        print(f"[REPORTER] Could not save report file: {e}")

    print(f"[REPORTER] Report generated ({len(result)} chars)")
    print("[REPORTER] Done.")

    return state

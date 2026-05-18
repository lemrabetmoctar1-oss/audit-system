"""
Agent 2: LOGIC MAPPER
Understands the protocol's intent, builds a protocol model, maps invariants.
This is where business logic understanding happens.
"""

import json
from state import AuditState, ProtocolModel
from tools.llm import call_llm


LOGIC_MAPPER_SYSTEM_PROMPT = """You are a senior smart contract auditor specializing in business logic analysis.
Your job is to deeply understand WHAT the protocol is supposed to do and HOW it achieves it.

You will:
1. Read the source code and documentation
2. Understand the protocol's purpose and economic model
3. Identify all actors and their roles
4. Map all key functions and what they do
5. Identify invariants — things that should ALWAYS be true
6. Find gaps between INTENT and IMPLEMENTATION

Think like an economist AND a security researcher. Ask:
- Who earns what, when, and why?
- What assumptions does the protocol make?
- What happens if those assumptions break?
- Where does value flow? Can it be redirected?

Output as JSON:
{
    "protocol_name": "name",
    "purpose": "what does this protocol do",
    "economic_model": "who earns what, when, why",
    "actors": [
        {"name": "User", "role": "description", "permissions": ["action1", "action2"]}
    ],
    "key_functions": {
        "function_name": {
            "description": "what it does",
            "actor": "who can call it",
            "side_effects": "what changes",
            "risks": "what could go wrong"
        }
    },
    "invariants": [
        "Total supply should equal sum of all balances",
        "User cannot withdraw more than they deposited",
        "..."
    ],
    "intent_vs_implementation_gaps": [
        {
            "intent": "what the protocol should do",
            "implementation": "what it actually does",
            "gap": "the difference",
            "risk": "high/medium/low"
        }
    ],
    "external_dependencies": [
        {"protocol": "name", "risk": "what happens if this fails"}
    ],
    "business_logic_risks": [
        "description of potential business logic vulnerability"
    ]
}
"""


def logic_mapper_agent(state: AuditState) -> AuditState:
    """
    Logic Mapper agent: understand the protocol deeply.
    """
    print("[LOGIC MAPPER] Analyzing protocol logic...")

    contract_source = state.get("contract_source", "")
    documentation = state.get("documentation", "")
    recon_data = state.get("recon_data", {})

    user_message = f"""
Recon Data:
{json.dumps(recon_data, indent=2)[:3000]}

Documentation:
{documentation[:5000]}

Source Code:
{contract_source[:15000]}

Analyze this protocol deeply. Output the structured JSON as instructed.
Focus on business logic, economic model, invariants, and intent vs implementation gaps.
"""

    result = call_llm(
        agent_name="logic_mapper",
        system_prompt=LOGIC_MAPPER_SYSTEM_PROMPT,
        user_message=user_message,
    )

    # Update state
    state["logic_mapper_done"] = True
    state["current_agent"] = "logic_mapper"
    state["turn_count"] = state.get("turn_count", 0) + 1

    try:
        logic_data = json.loads(result)
        state["logic_data"] = logic_data

        # Extract invariants for the Attacker to test
        invariants = logic_data.get("invariants", [])
        state["invariants"] = invariants

        # Build protocol model
        protocol_model = ProtocolModel(
            name=logic_data.get("protocol_name", ""),
            description=logic_data.get("purpose", ""),
            purpose=logic_data.get("purpose", ""),
            economic_model=logic_data.get("economic_model", ""),
            invariants=invariants,
            actors=[a.get("name", "") for a in logic_data.get("actors", [])],
            key_functions=logic_data.get("key_functions", {}),
            external_dependencies=[d.get("protocol", "") for d in logic_data.get("external_dependencies", [])],
            risks_identified=logic_data.get("business_logic_risks", []),
            intent_vs_implementation_gaps=[g.get("gap", "") for g in logic_data.get("intent_vs_implementation_gaps", [])],
        )
        state["protocol_model"] = protocol_model

        print(f"[LOGIC MAPPER] Protocol: {protocol_model.name}")
        print(f"[LOGIC MAPPER] Invariants found: {len(invariants)}")
        print(f"[LOGIC MAPPER] Business logic risks: {len(protocol_model.risks_identified)}")
        print(f"[LOGIC MAPPER] Intent/impl gaps: {len(protocol_model.intent_vs_implementation_gaps)}")
    except json.JSONDecodeError:
        state["logic_data"] = {"raw_output": result}
        print("[LOGIC MAPPER] Warning: Could not parse LLM output as JSON")

    print("[LOGIC MAPPER] Done.")
    return state

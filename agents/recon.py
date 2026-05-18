"""
Agent 1: RECON
Fetches the target contract source code, documentation, and maps dependencies.
This is the foundation — every other agent depends on Recon's output.
"""

import os
import subprocess
import json
from state import AuditState
from tools.llm import call_llm


RECON_SYSTEM_PROMPT = """You are a smart contract security auditor specializing in reconnaissance.
Your job is to thoroughly understand a protocol before any analysis begins.

You will:
1. Read ALL source code files
2. Read ALL documentation (README, comments, whitepaper if available)
3. Map ALL external calls and dependencies
4. Identify ALL actors (users, admins, oracles, other protocols)
5. Understand the protocol's purpose and design

Be thorough. Missing something here means the entire audit could miss critical bugs.

Output your findings as a structured JSON with:
{
    "protocol_name": "name",
    "purpose": "what does this protocol do",
    "actors": ["user", "admin", "oracle", ...],
    "key_functions": {
        "function_name": "what it does"
    },
    "external_calls": [
        {
            "contract": "ContractName",
            "function": "functionName",
            "file": "File.sol",
            "line": 123,
            "risk": "high/medium/low"
        }
    ],
    "dependencies": ["protocol1", "protocol2"],
    "files_analyzed": ["file1.sol", "file2.sol"],
    "summary": "brief summary of the protocol"
}
"""


def recon_agent(state: AuditState) -> AuditState:
    """
    Recon agent: fetch and map the target contract.
    """
    print("[RECON] Starting reconnaissance...")

    target = state["target_repo"]

    # ── Step 1: Fetch source code ──────────────────────────
    contract_files = {}
    documentation = ""

    if target.startswith("http"):
        # Clone from GitHub
        import tempfile
        clone_dir = tempfile.mkdtemp(prefix="audit_")
        subprocess.run(["git", "clone", "--depth", "1", target, clone_dir], check=True)
        target_path = clone_dir
    else:
        target_path = target

    # Walk through all .sol files
    for root, dirs, files in os.walk(target_path):
        # Skip common non-project directories
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "lib", "venv")]

        for file in files:
            filepath = os.path.join(root, file)
            if file.endswith(".sol"):
                with open(filepath, "r", errors="replace") as f:
                    contract_files[file] = f.read()
            elif file.upper() in ("README.MD", "README.TXT", "WHITEPAPER.MD"):
                with open(filepath, "r", errors="replace") as f:
                    documentation += f"\n\n=== {file} ===\n" + f.read()

    print(f"[RECON] Found {len(contract_files)} contract files")

    # ── Step 2: Use LLM to analyze ─────────────────────────
    # Prepare context for the LLM
    source_summary = ""
    for filename, source in contract_files.items():
        source_summary += f"\n\n=== {filename} ===\n{source[:3000]}"  # First 3000 chars per file

    user_message = f"""
Target: {target}

Documentation:
{documentation[:5000]}

Source Code:
{source_summary[:15000]}

Analyze this protocol thoroughly and output the structured JSON as instructed.
"""

    result = call_llm(
        agent_name="recon",
        system_prompt=RECON_SYSTEM_PROMPT,
        user_message=user_message,
    )

    # ── Step 3: Update state ───────────────────────────────
    state["contract_source"] = "\n\n".join(contract_files.values())
    state["contract_files"] = contract_files
    state["documentation"] = documentation
    state["recon_done"] = True
    state["current_agent"] = "recon"
    state["turn_count"] = state.get("turn_count", 0) + 1

    # Try to parse the LLM output
    try:
        recon_data = json.loads(result)
        state["recon_data"] = recon_data
        print(f"[RECON] Protocol: {recon_data.get('protocol_name', 'Unknown')}")
        print(f"[RECON] Actors: {recon_data.get('actors', [])}")
        print(f"[RECON] External calls: {len(recon_data.get('external_calls', []))}")
    except json.JSONDecodeError:
        state["recon_data"] = {"raw_output": result}
        print("[RECON] Warning: Could not parse LLM output as JSON")

    print("[RECON] Done.")
    return state

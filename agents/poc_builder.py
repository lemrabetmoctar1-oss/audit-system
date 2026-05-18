"""
Agent 5: PoC BUILDER
Generates and executes Proof of Concept exploits on a mainnet fork.
Uses Foundry (Anvil + Forge) for real execution — no toy scenarios.
"""

import os
import subprocess
import json
import tempfile
from state import AuditState
from tools.llm import call_llm
from config import FORGE_PATH, ANVIL_PATH, MAINNET_FORK_URL


POC_BUILDER_SYSTEM_PROMPT = """You are a smart contract exploit developer.
Your job is to write Proof of Concept (PoC) code that demonstrates real vulnerabilities.

For each vulnerability found, you will:
1. Write a Solidity test contract that exploits the vulnerability
2. Use Foundry test framework (forge test)
3. The test will run against a mainnet fork (real state, real contracts)
4. The PoC must be REAL — no mock values, no magic numbers

PoC Contract Template:
```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "forge-std/Test.sol";

contract ExploitTest is Test {
    // Target contract address on mainnet
    address public target = 0x...;
    
    function setUp() public {
        // Fork is already set up by the test runner
    }
    
    function testExploit() public {
        // Step 1: Setup (if needed)
        // Step 2: Execute the attack
        // Step 3: Assert the exploit worked
        
        // Example for reentrancy:
        // 1. Deposit funds
        // 2. Trigger reentrant call
        // 3. Assert we drained funds
    }
}
```

Rules:
- Use REAL contract addresses from mainnet
- Use REAL values (real balances, real prices)
- The exploit must be executable, not theoretical
- Include assertions that prove the exploit worked
- If you need to interact with real protocols, use their actual addresses

Output as JSON:
{
    "pocs": [
        {
            "finding_id": "id of the finding this PoC is for",
            "title": "PoC title",
            "solidity_code": "full Solidity test contract",
            "description": "what this PoC demonstrates",
            "expected_result": "what should happen if the exploit works",
            "setup_requirements": "any special setup needed"
        }
    ]
}
"""


def generate_poc_code(finding: dict, contract_files: dict) -> str:
    """Generate Solidity PoC code for a finding."""
    title = finding.get("title", "Unknown")
    description = finding.get("description", "")
    attack_vector = finding.get("attack_vector", "")
    code_snippet = finding.get("code_snippet", "")
    contract_name = finding.get("contract", "Target")

    user_message = f"""
Finding: {title}
Description: {description}
Attack Vector: {attack_vector}
Vulnerable Code:
{code_snippet}

Contract Source (first 3000 chars):
{str(contract_files)[:3000]}

Write a Foundry Solidity test that exploits this vulnerability.
The test runs against a mainnet fork with real state.
Output the Solidity code.
"""

    result = call_llm(
        agent_name="poc_builder",
        system_prompt=POC_BUILDER_SYSTEM_PROMPT,
        user_message=user_message,
        max_tokens=4000,
    )

    return result


def execute_poc(poc_code: str, workdir: str) -> dict:
    """
    Execute a PoC on a mainnet fork using Foundry.
    """
    if not MAINNET_FORK_URL:
        return {
            "status": "skipped",
            "reason": "No MAINNET_FORK_URL configured. Set it in .env",
            "output": ""
        }

    try:
        # Write PoC to a temp file
        poc_file = os.path.join(workdir, "test/Exploit.t.sol")
        os.makedirs(os.path.dirname(poc_file), exist_ok=True)

        with open(poc_file, "w") as f:
            f.write(poc_code)

        # Run forge test with fork
        result = subprocess.run(
            [
                FORGE_PATH, "test",
                "--fork-url", MAINNET_FORK_URL,
                "--fork-block-number", "18000000",  # Recent block
                "-vvvv",  # Verbose output
            ],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=workdir,
        )

        return {
            "status": "executed",
            "success": result.returncode == 0,
            "output": result.stdout[-3000:] if result.stdout else "",
            "errors": result.stderr[-2000:] if result.stderr else "",
        }
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "output": "", "errors": "Execution timed out"}
    except Exception as e:
        return {"status": "error", "output": "", "errors": str(e)}


def poc_builder_agent(state: AuditState) -> AuditState:
    """
    PoC Builder agent: generate and execute exploit proofs.
    """
    print("[PoC BUILDER] Generating Proof of Concepts...")

    findings = state.get("findings", [])
    contract_files = state.get("contract_files", [])

    # Only generate PoCs for High/Critical findings
    serious_findings = [
        f for f in findings
        if f.severity in ("Critical", "High") and f.confidence >= 0.6
    ]

    print(f"[PoC BUILDER] {len(serious_findings)} serious findings to PoC")

    poc_results = []

    for finding in serious_findings:
        print(f"[PoC BUILDER] Generating PoC for: {finding.title}")

        # Generate PoC code
        poc_code = generate_poc_code(finding.__dict__, contract_files)

        poc_result = {
            "finding_id": finding.id,
            "title": finding.title,
            "poc_code": poc_code,
            "status": "generated",
        }

        # Try to execute if we have a fork URL
        if MAINNET_FORK_URL:
            print(f"[PoC BUILDER] Executing PoC on mainnet fork...")
            with tempfile.TemporaryDirectory(prefix="poc_") as tmpdir:
                # Initialize a Foundry project
                subprocess.run(
                    [FORGE_PATH, "init", "--no-git"],
                    capture_output=True,
                    cwd=tmpdir,
                )
                exec_result = execute_poc(poc_code, tmpdir)
                poc_result.update(exec_result)
        else:
            poc_result["status"] = "not_executed"
            poc_result["reason"] = "No MAINNET_FORK_URL set"

        poc_results.append(poc_result)

    state["poc_results"] = poc_results
    state["poc_done"] = True
    state["current_agent"] = "poc_builder"
    state["turn_count"] = state.get("turn_count", 0) + 1

    executed = sum(1 for p in poc_results if p.get("status") == "executed")
    print(f"[PoC BUILDER] Generated {len(poc_results)} PoCs, executed {executed}")
    print("[PoC BUILDER] Done.")

    return state

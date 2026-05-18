"""
Static Analysis Tools Integration.
Runs Slither, Aderyn (Cyfrin), and Echidna as part of the audit pipeline.
"""

import subprocess
import json
import os
from typing import Optional
from config import SLITHER_PATH, ADERYN_PATH, ECHIDNA_PATH


def run_slither(contract_path: str, output_format: str = "json") -> dict:
    """
    Run Slither static analysis on a contract or directory.
    Slither detects: reentrancy, unchecked transfers, shadowing, etc.
    """
    try:
        result = subprocess.run(
            [SLITHER_PATH, contract_path, "--json", "-"],
            capture_output=True,
            text=True,
            timeout=300
        )
        if result.stdout:
            return json.loads(result.stdout)
        return {"error": result.stderr, "findings": []}
    except subprocess.TimeoutExpired:
        return {"error": "Slither timed out after 5 minutes", "findings": []}
    except json.JSONDecodeError:
        return {"error": "Failed to parse Slither output", "raw": result.stdout[:1000]}
    except Exception as e:
        return {"error": str(e), "findings": []}


def run_aderyn(contract_path: str) -> dict:
    """
    Run Aderyn (Cyfrin) static analysis.
    Aderyn is built specifically for Solidity security auditing.
    Detects: access control issues, unsafe patterns, missing validations, etc.
    """
    try:
        # Aderyn needs to run from the project directory
        project_dir = os.path.dirname(contract_path) if os.path.isfile(contract_path) else contract_path

        result = subprocess.run(
            [ADERYN_PATH, "--output", "stdout"],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=project_dir
        )

        output = result.stdout + result.stderr

        # Parse Aderyn output
        findings = []
        current_finding = {}

        for line in output.split("\n"):
            if "Issue:" in line or "Finding:" in line:
                if current_finding:
                    findings.append(current_finding)
                current_finding = {"title": line.strip(), "details": ""}
            elif current_finding and line.strip():
                current_finding["details"] += line.strip() + "\n"

        if current_finding:
            findings.append(current_finding)

        return {
            "tool": "aderyn",
            "findings": findings,
            "raw_output": output[:5000]
        }
    except subprocess.TimeoutExpired:
        return {"tool": "aderyn", "error": "Timed out", "findings": []}
    except Exception as e:
        return {"tool": "aderyn", "error": str(e), "findings": []}


def run_echidna(contract_path: str, config_path: Optional[str] = None) -> dict:
    """
    Run Echidna symbolic execution on a contract.
    Echidna fuzzes the contract to find invariant violations.
    Requires a test contract with echidna_* properties.
    """
    try:
        cmd = [ECHIDNA_PATH, contract_path, "--format", "json"]
        if config_path:
            cmd.extend(["--config", config_path])

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # Echidna can take longer
        )

        if result.stdout:
            try:
                return json.loads(result.stdout)
            except json.JSONDecodeError:
                return {"raw": result.stdout[:5000], "findings": []}

        return {"error": result.stderr, "findings": []}
    except subprocess.TimeoutExpired:
        return {"error": "Echidna timed out after 10 minutes", "findings": []}
    except Exception as e:
        return {"error": str(e), "findings": []}


def run_all_static_analysis(contract_path: str) -> dict:
    """
    Run all static analysis tools and combine results.
    Returns combined findings from Slither + Aderyn + Echidna.
    """
    results = {
        "slither": run_slither(contract_path),
        "aderyn": run_aderyn(contract_path),
        "echidna": run_echidna(contract_path),
    }

    # Combine all findings
    all_findings = []
    for tool_name, tool_result in results.items():
        for finding in tool_result.get("findings", []):
            finding["source_tool"] = tool_name
            all_findings.append(finding)

    results["combined_findings"] = all_findings
    results["total_findings"] = len(all_findings)

    return results

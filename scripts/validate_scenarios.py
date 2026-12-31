#!/usr/bin/env python3
"""Validate scenario JSON files against Pydantic model."""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from agent_interop_lab.models import Scenario


def main() -> int:
    scenarios_dir = Path("examples/scenarios")
    if not scenarios_dir.exists():
        print(f"Scenarios directory not found: {scenarios_dir}")
        return 1

    scenario_files = list(scenarios_dir.glob("*.json"))
    if not scenario_files:
        print("No scenario files found")
        return 0

    for scenario_file in scenario_files:
        print(f"Validating {scenario_file}...")
        with open(scenario_file) as f:
            data = json.load(f)
        try:
            Scenario(**data)
            print("  Valid")
        except Exception as e:
            print(f"  Invalid: {e}")
            return 1

    print("All scenarios valid!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
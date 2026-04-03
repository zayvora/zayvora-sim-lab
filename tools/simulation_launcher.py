#!/usr/bin/env python3
"""Simulation Launcher - Launches simulations from Zayvora repositories."""

import json
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class SimulationRun:
    """Represents a simulation execution."""
    run_id: str
    simulation_type: str
    repository: str
    status: str = "queued"  # queued, running, completed, failed
    parameters: Dict = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    results: Optional[Dict] = None
    logs: List[str] = None

    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}
        if self.logs is None:
            self.logs = []
        if self.results is None:
            self.results = {}


class SimulationLauncher:
    """Manages simulation execution and tracking."""

    SIMULATION_TYPES = {
        "highway_v2i": {
            "repository": "zayvora-highway-v2i",
            "description": "Highway V2I simulation with RSU nodes",
            "parameters": ["duration", "vehicle_count", "rsu_count"],
        },
        "sensor_network": {
            "repository": "zayvora-sensor-net",
            "description": "Sensor network simulation",
            "parameters": ["num_sensors", "coverage_area", "sampling_rate"],
        },
        "protocol_test": {
            "repository": "zayvora-protocol-lab",
            "description": "V2I protocol communication test",
            "parameters": ["packet_size", "transmission_rate", "test_duration"],
        },
        "traffic_flow": {
            "repository": "zayvora-sim-lab",
            "description": "Traffic flow simulation",
            "parameters": ["num_vehicles", "road_length", "simulation_time"],
        },
    }

    def __init__(self, runs_dir: str = "simulation_runs"):
        self.runs_dir = Path(runs_dir)
        self.runs_dir.mkdir(exist_ok=True)
        self.runs: Dict[str, SimulationRun] = self._load_runs()

    def _load_runs(self) -> Dict[str, SimulationRun]:
        """Load simulation runs from directory."""
        runs = {}
        for run_file in self.runs_dir.glob("*.json"):
            with open(run_file) as f:
                data = json.load(f)
                run = SimulationRun(**data)
                runs[run.run_id] = run
        return runs

    def _save_run(self, run: SimulationRun):
        """Save simulation run to file."""
        run_file = self.runs_dir / f"{run.run_id}.json"
        with open(run_file, "w") as f:
            json.dump(asdict(run), f, indent=2)

    def launch_simulation(
        self,
        simulation_type: str,
        parameters: Optional[Dict] = None,
    ) -> SimulationRun:
        """Launch a simulation."""
        if simulation_type not in self.SIMULATION_TYPES:
            raise ValueError(f"Unknown simulation type: {simulation_type}")

        sim_info = self.SIMULATION_TYPES[simulation_type]
        run_id = f"run_{int(datetime.now().timestamp())}"

        run = SimulationRun(
            run_id=run_id,
            simulation_type=simulation_type,
            repository=sim_info["repository"],
            parameters=parameters or {},
        )
        self.runs[run_id] = run
        self._save_run(run)
        return run

    def start_run(self, run_id: str) -> SimulationRun:
        """Start a simulation run."""
        if run_id not in self.runs:
            raise ValueError(f"Run not found: {run_id}")

        run = self.runs[run_id]
        run.status = "running"
        run.started_at = datetime.now().isoformat()
        run.logs.append(f"[{datetime.now().isoformat()}] Simulation started")
        self._save_run(run)
        return run

    def add_log(self, run_id: str, log_message: str):
        """Add a log message to a simulation run."""
        if run_id not in self.runs:
            raise ValueError(f"Run not found: {run_id}")

        run = self.runs[run_id]
        run.logs.append(f"[{datetime.now().isoformat()}] {log_message}")
        self._save_run(run)

    def complete_run(self, run_id: str, results: Dict) -> SimulationRun:
        """Complete a simulation run."""
        if run_id not in self.runs:
            raise ValueError(f"Run not found: {run_id}")

        run = self.runs[run_id]
        run.status = "completed"
        run.completed_at = datetime.now().isoformat()
        run.results = results
        run.logs.append(f"[{datetime.now().isoformat()}] Simulation completed")
        self._save_run(run)
        return run

    def fail_run(self, run_id: str, error_message: str) -> SimulationRun:
        """Mark a simulation run as failed."""
        if run_id not in self.runs:
            raise ValueError(f"Run not found: {run_id}")

        run = self.runs[run_id]
        run.status = "failed"
        run.completed_at = datetime.now().isoformat()
        run.logs.append(f"[{datetime.now().isoformat()}] ERROR: {error_message}")
        self._save_run(run)
        return run

    def list_runs(
        self,
        simulation_type: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[SimulationRun]:
        """List simulation runs."""
        runs = self.runs.values()
        if simulation_type:
            runs = [r for r in runs if r.simulation_type == simulation_type]
        if status:
            runs = [r for r in runs if r.status == status]
        return sorted(runs, key=lambda x: x.started_at or x.run_id, reverse=True)

    def get_run(self, run_id: str) -> SimulationRun:
        """Get simulation run details."""
        if run_id not in self.runs:
            raise ValueError(f"Run not found: {run_id}")
        return self.runs[run_id]

    def list_simulation_types(self) -> Dict:
        """List available simulation types."""
        return {
            sim_type: {
                "description": info["description"],
                "repository": info["repository"],
            }
            for sim_type, info in self.SIMULATION_TYPES.items()
        }


def main():
    """CLI interface for simulation launching."""
    parser = argparse.ArgumentParser(description="Zayvora Simulation Launcher")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Launch simulation
    launch_parser = subparsers.add_parser("launch", help="Launch simulation")
    launch_parser.add_argument("type", help="Simulation type")
    launch_parser.add_argument("--params", help="Parameters as JSON string")

    # Start run
    start_parser = subparsers.add_parser("start", help="Start a queued run")
    start_parser.add_argument("run_id", help="Run ID")

    # List available simulations
    subparsers.add_parser("list-types", help="List available simulation types")

    # List runs
    list_parser = subparsers.add_parser("list", help="List simulation runs")
    list_parser.add_argument("--type", help="Filter by simulation type")
    list_parser.add_argument("--status", help="Filter by status")

    # Get run details
    get_parser = subparsers.add_parser("get", help="Get run details")
    get_parser.add_argument("run_id", help="Run ID")

    # View logs
    log_parser = subparsers.add_parser("logs", help="View run logs")
    log_parser.add_argument("run_id", help="Run ID")

    args = parser.parse_args()
    launcher = SimulationLauncher()

    try:
        if args.command == "launch":
            params = {}
            if args.params:
                params = json.loads(args.params)

            run = launcher.launch_simulation(args.type, params)
            print(f"✓ Simulation queued: {run.run_id}")
            print(f"  Type: {run.simulation_type}")
            print(f"  Repository: {run.repository}")

        elif args.command == "start":
            run = launcher.start_run(args.run_id)
            print(f"✓ Simulation started: {run.run_id}")

        elif args.command == "list-types":
            types = launcher.list_simulation_types()
            print("\nAvailable simulation types:")
            for sim_type, info in types.items():
                print(f"\n  {sim_type}")
                print(f"    Description: {info['description']}")
                print(f"    Repository: {info['repository']}")

        elif args.command == "list":
            runs = launcher.list_runs(args.type, args.status)
            print(f"\n{len(runs)} run(s):")
            for run in runs:
                print(
                    f"  {run.run_id} [{run.status}] {run.simulation_type}"
                )

        elif args.command == "get":
            run = launcher.get_run(args.run_id)
            print(f"\nRun: {run.run_id}")
            print(f"  Type: {run.simulation_type}")
            print(f"  Status: {run.status}")
            print(f"  Repository: {run.repository}")
            print(f"  Started: {run.started_at or 'Not started'}")

        elif args.command == "logs":
            run = launcher.get_run(args.run_id)
            print(f"\nLogs for {args.run_id}:")
            for log in run.logs:
                print(f"  {log}")

        else:
            parser.print_help()

    except Exception as e:
        print(f"✗ Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())

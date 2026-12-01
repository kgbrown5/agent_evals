"""Run the local SWE-bench Verified 100 Harbor task set."""

from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TASKS = PROJECT_ROOT / "datasets" / "swebench-verified-100"
DEFAULT_AGENT_PROJECT = PROJECT_ROOT.parent / "590_agents"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", default="krisj_starter")
    parser.add_argument("--package-path", type=Path, default=DEFAULT_AGENT_PROJECT)
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--model", help="Harbor model override, for example openai/your-deployment")
    parser.add_argument("--n-tasks", type=int, help="Run a random smoke subset")
    parser.add_argument("--n-concurrent", type=int, default=1)
    parser.add_argument("--docker-platform", help="Optional Docker platform, such as linux/amd64")
    args = parser.parse_args()

    task_dir = DEFAULT_TASKS.resolve()
    if not task_dir.is_dir() or not any(task_dir.iterdir()):
        parser.error(
            f"SWE-bench task folders are missing; run `make swebench-generate` first ({task_dir})"
        )
    package_path = args.package_path.expanduser().resolve()
    if not (package_path / "pyproject.toml").is_file():
        parser.error(f"Agent project not found: {package_path}")
    command = [
        "uv",
        "run",
        "--locked",
        "harbor",
        "run",
        "--path",
        str(task_dir),
        "--agent",
        "eval_adapters.local:LocalCliAgent",
        "--ak",
        f"agent={args.agent}",
        "--ak",
        f"package_path={package_path}",
        "--env",
        "docker",
        "--n-concurrent",
        str(args.n_concurrent),
    ]
    if args.env_file:
        env_file = args.env_file.expanduser().resolve()
        if not env_file.is_file():
            parser.error(f"Environment file not found: {env_file}")
        command.extend(("--ak", f"env_file={env_file}"))
    if args.model:
        command.extend(("--model", args.model))
    if args.n_tasks is not None:
        if args.n_tasks < 1:
            parser.error("--n-tasks must be positive")
        command.extend(("--n-tasks", str(args.n_tasks)))

    environment = os.environ.copy()
    if args.docker_platform:
        environment["DOCKER_DEFAULT_PLATFORM"] = args.docker_platform
    subprocess.run(command, cwd=PROJECT_ROOT, env=environment, check=True)


if __name__ == "__main__":
    main()

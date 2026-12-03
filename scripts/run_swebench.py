"""Run handwritten or SWE-bench Harbor tasks with a local 590 agent."""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SWEBENCH_TASKS = PROJECT_ROOT / "datasets" / "swebench-verified-100"
HANDWRITTEN_TASKS = PROJECT_ROOT / "tasks"
DIFFICULTY_MANIFEST = PROJECT_ROOT / "benchmarks" / "swebench-difficulty.json"
DEFAULT_AGENT_PROJECT = PROJECT_ROOT.parent / "590_agents"
DIFFICULTIES = ("easy", "medium", "hard")


def load_difficulty_groups(path: Path) -> dict[str, list[str]]:
    """Load the editable groups and check that each task appears once."""
    manifest = json.loads(path.read_text(encoding="utf-8"))
    groups = manifest["groups"]
    if set(groups) != set(DIFFICULTIES):
        raise ValueError(f"Difficulty manifest must define {', '.join(DIFFICULTIES)}")
    names = [name for group in groups.values() for name in group]
    if len(names) != len(set(names)):
        raise ValueError("Difficulty manifest assigns a task to multiple groups")
    return {level: sorted(groups[level]) for level in DIFFICULTIES}


def available_task_names(task_dir: Path) -> list[str]:
    """Return Harbor task folder names from a local dataset directory."""
    return sorted(
        path.name for path in task_dir.iterdir() if path.is_dir() and (path / "task.toml").is_file()
    )


def choose_task_names(names: list[str], count: int | None, seed: int) -> list[str]:
    """Select a seeded random subset, or return every available task."""
    if count is None:
        return names
    if count < 1:
        raise ValueError("--n-tasks must be positive")
    if count > len(names):
        raise ValueError(f"Requested {count} tasks, but only {len(names)} match")
    return sorted(random.Random(seed).sample(names, count))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=("swebench", "handwritten"), default="swebench")
    parser.add_argument("--difficulty", choices=DIFFICULTIES)
    parser.add_argument("--n-tasks", type=int, help="Randomly select this many matching tasks")
    parser.add_argument("--seed", type=int, default=590, help="Random sample seed (default: 590)")
    parser.add_argument("--agent", default="krisj_starter")
    parser.add_argument("--package-path", type=Path, default=DEFAULT_AGENT_PROJECT)
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--model", help="Harbor model override, for example openai/your-deployment")
    parser.add_argument("--n-concurrent", type=int, default=1)
    parser.add_argument("--docker-platform", help="Optional Docker platform, such as linux/amd64")
    parser.add_argument(
        "--print-config", action="store_true", help="Preview Harbor config without running trials"
    )
    parser.add_argument("--resume-job", type=Path, help="Resume an existing Harbor job directory")
    args = parser.parse_args()

    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    if args.resume_job:
        job_path = args.resume_job.expanduser().resolve()
        if not (job_path / "config.json").is_file():
            parser.error(f"Harbor job config not found in {job_path}")
        print(f"Resuming Harbor job at {job_path}")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "harbor.cli.main",
                "job",
                "resume",
                "--job-path",
                str(job_path),
            ],
            cwd=PROJECT_ROOT,
            env=environment,
            check=True,
        )
        return

    if args.source == "handwritten" and args.difficulty:
        parser.error("--difficulty applies only to the swebench source")
    task_dir = (SWEBENCH_TASKS if args.source == "swebench" else HANDWRITTEN_TASKS).resolve()
    if not task_dir.is_dir():
        parser.error(f"Task directory not found: {task_dir}")
    names = available_task_names(task_dir)
    if not names:
        if args.source == "swebench":
            parser.error(
                "SWE-bench task folders are missing; run `make swebench-generate` first "
                f"({task_dir})"
            )
        parser.error(f"No Harbor tasks found in {task_dir}")

    if args.difficulty:
        groups = load_difficulty_groups(DIFFICULTY_MANIFEST)
        categorized = {name for group in groups.values() for name in group}
        available = set(names)
        if categorized != available:
            missing = sorted(available - categorized)
            stale = sorted(categorized - available)
            parser.error(
                f"Difficulty groups do not match generated tasks; ungrouped={missing[:5]}, "
                f"missing task folders={stale[:5]}"
            )
        requested = set(groups[args.difficulty])
        names = [name for name in names if name in requested]
        if not names:
            parser.error(f"No {args.difficulty} tasks in {task_dir}")

    try:
        selected_names = choose_task_names(names, args.n_tasks, args.seed)
    except ValueError as error:
        parser.error(str(error))

    package_path = args.package_path.expanduser().resolve()
    if not (package_path / "pyproject.toml").is_file():
        parser.error(f"Agent project not found: {package_path}")
    command = [
        sys.executable,
        "-m",
        "harbor.cli.main",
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
    if args.n_tasks is not None or args.difficulty:
        for name in selected_names:
            command.extend(("--include-task-name", name))
    if args.env_file:
        env_file = args.env_file.expanduser().resolve()
        if not env_file.is_file():
            parser.error(f"Environment file not found: {env_file}")
        command.extend(("--ak", f"env_file={env_file}"))
    if args.model:
        command.extend(("--model", args.model))
    if args.print_config:
        command.append("--print-config")

    group_label = args.difficulty or args.source
    print(f"Running {len(selected_names)} {group_label} task(s); sample seed={args.seed}")
    if args.n_tasks is not None:
        print("Selected tasks: " + ", ".join(selected_names))
    # Generated SWE-bench issue descriptions are UTF-8. Without UTF-8 mode,
    # Python on Windows may decode them as cp1252 while Harbor loads tasks.
    if args.docker_platform:
        environment["DOCKER_DEFAULT_PLATFORM"] = args.docker_platform
    subprocess.run(command, cwd=PROJECT_ROOT, env=environment, check=True)


if __name__ == "__main__":
    main()

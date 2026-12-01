"""Generate the committed SWE-bench Verified 100 tasks with Harbor's adapter."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ADAPTERS = PROJECT_ROOT.parent / "harbor-adapters"
MANIFEST_PATH = PROJECT_ROOT / "benchmarks" / "swebench-verified-100.json"
OUTPUT_PATH = PROJECT_ROOT / "datasets" / "swebench-verified-100"


def selected_task_ids(path: Path) -> list[str]:
    """Read and validate the repository-stratified task selection."""
    manifest = json.loads(path.read_text(encoding="utf-8"))
    task_ids = [
        task_id for repository in manifest["repositories"] for task_id in repository["selected"]
    ]
    if len(task_ids) != manifest["count"]:
        raise ValueError(
            f"Manifest declares {manifest['count']} tasks but contains {len(task_ids)}"
        )
    if len(set(task_ids)) != len(task_ids):
        raise ValueError("Manifest contains duplicate task IDs")
    return task_ids


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapters-project", type=Path, default=DEFAULT_ADAPTERS)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()

    adapters_project = args.adapters_project.expanduser().resolve()
    manifest = args.manifest.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    adapter_project = adapters_project / "src" / "swebench"
    if not (adapter_project / "pyproject.toml").is_file():
        parser.error(f"Harbor SWE-bench adapter not found: {adapter_project}")
    task_ids = selected_task_ids(manifest)
    output_dir.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "uv",
        "run",
        "--project",
        str(adapter_project),
        "swebench",
        "--no-all",
        "--task-ids",
        *task_ids,
        "--task-dir",
        str(output_dir),
    ]
    if output_dir == OUTPUT_PATH.resolve():
        command.append("--overwrite")
    print(f"Generating {len(task_ids)} tasks at {output_dir}")
    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    environment.pop("VIRTUAL_ENV", None)
    if sys.platform == "win32":
        # swebench imports `resource` at module load time, although this adapter
        # only reads dataset records and image names. The POSIX-only module is
        # not used by task generation, so provide an empty import shim on Windows.
        with TemporaryDirectory(prefix="swebench-resource-shim-") as shim_dir:
            Path(shim_dir, "resource.py").write_text('"""Unused POSIX resource shim."""\n')
            existing_pythonpath = environment.get("PYTHONPATH")
            environment["PYTHONPATH"] = os.pathsep.join(
                part for part in (shim_dir, existing_pythonpath) if part
            )
            subprocess.run(command, cwd=adapters_project, env=environment, check=True)
    else:
        subprocess.run(command, cwd=adapters_project, env=environment, check=True)
    missing = [
        task_id for task_id in task_ids if not (output_dir / task_id / "task.toml").is_file()
    ]
    if missing:
        preview = ", ".join(missing[:5])
        raise RuntimeError(f"Adapter did not generate {len(missing)} selected tasks: {preview}")
    print(f"Generated and verified all {len(task_ids)} SWE-bench Verified 100 task folders")


if __name__ == "__main__":
    main()

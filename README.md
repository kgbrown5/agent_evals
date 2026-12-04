# Agent evaluations

Harbor tasks and evaluation adapters for COMP 590. Standalone agent implementations,
CLIs, and model configuration live in the sibling `590_agents` project, checked
out at `../590_agents/`. This repository contains no model/tool loop or provider
configuration.

## Setup and checks

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and
[Docker Desktop](https://docs.docker.com/desktop/), then start Docker Desktop.
From `evals/`:

```sh
uv sync --locked
make check
make test
make oracle
make baseline
```

`make check` runs Ruff and Pyright. `make test` runs the host pytest suite without
Docker or model requests. GitHub Actions runs both checks on pull requests and
pushes to `main` and does not require the sibling agent checkout.

`make oracle` and `make baseline` run every task under `tasks/` in Docker. Reference
solutions should earn **1** and unchanged starters should earn **0**. These checks
need no API credentials or model. Task images install pytest, and verifiers run
`python -m pytest` inside the sandbox.

`make agent`, `make oracle`, and `make baseline` discover all tasks under `tasks/`
on each run, including tasks added later. Use `TASKS` to select names or glob
patterns (multiple selections are combined):

```sh
make agent AGENT=krisj_echo TASKS=krisj_fix_add
make agent AGENT=krisj_echo TASKS="krisj_fix_add lucasdmo_feature_merge"
make oracle TASKS='lucasdmo_*'
make baseline TASKS=krisj_fix_add
```

`ARGS` forwards additional Harbor flags, for example `ARGS=--print-config` to
preview a run. With direct Harbor commands, pass `--path tasks` and repeat
`--include-task-name` / `-i` for each name or pattern; omit those filters to run
all tasks. See [Harbor job configuration](https://docs.harborframework.com/jobs/configs).

## Evaluate a sibling agent

Start with [Running your agent against evals](docs/running-agents.md) for single-task
and full-suite commands, then inspect results and logs in Harbor's UI.

## Run SWE-bench Verified 100

The committed selection in `benchmarks/swebench-verified-100.json` is a
repository-stratified 100-task sample with seed 590. It is not an official
SWE-bench split. Report scores as **SWE-bench Verified 100 (COMP 590, seed 590)**.
Generated Harbor task directories are local, ignored output. From the
directory that contains `agent_evals/` and `590_agents/`, clone Harbor's adapters
repository using the expected sibling directory name:

```sh
git clone https://github.com/harbor-framework/adapters.git harbor_adapters
```

Then return to `agent_evals/` and generate the committed 100-task selection:

```sh
make swebench-generate
```

The generator reads task IDs from `benchmarks/swebench-verified-100.json` and
uses the `swebench` adapter under `../harbor_adapters/src/swebench` to create
`datasets/swebench-verified-100/`. Run a five-task smoke evaluation with:

```powershell
# All SWEBench Tasks
make swebench-agent AGENT=sgopal_agent ENV_FILE=../590_agents/.env
# Random set of 5 SWEBench tasks
make swebench-agent AGENT=sgopal_agent ENV_FILE=../590_agents/.env N_TASKS=5 SEED=590
# SWEBench by difficulty
make swebench-easy AGENT=sgopal_agent ENV_FILE=../590_agents/.env
make swebench-medium AGENT=sgopal_agent ENV_FILE=../590_agents/.env
make swebench-hard AGENT=sgopal_agent ENV_FILE=../590_agents/.env
```

The scripts also run directly on Windows when GNU Make is unavailable:

```powershell
uv run python scripts/generate_swebench_tasks.py
uv run python scripts/run_swebench.py --agent sgopal_agent --env-file ../590_agents/.env
uv run python scripts/run_swebench.py --agent sgopal_agent `
  --env-file ../590_agents/.env --n-tasks 5 --seed 590
uv run python scripts/run_swebench.py --agent sgopal_agent `
  --env-file ../590_agents/.env --difficulty easy
```

To resume a run after an interruption, pass its existing job directory to the
resume target. Harbor keeps completed trials and retries remaining work in that
job:

```powershell
make swebench-resume JOB_PATH=jobs/<job-folder>
```

Use the job folder path printed by the runner or find it under `jobs/`. The folder
contains the saved configuration and trial state. The equivalent direct Harbor
command is:

```powershell
uv run --locked harbor job resume --job-path jobs/<job-folder>
```

The default is all 100 SWE-bench tasks. `--n-tasks` takes a seeded random sample
from the selected difficulty group; the chosen task IDs are printed before launch.
`--seed` defaults to 590, so repeating a sample with the same group, count, and
seed selects the same tasks. Difficulty groups use the adapter's estimated fix
time: `<15 min fix` → easy (40 tasks), `15 min - 1 hour` → medium (58), and
`1-4 hours` → hard (2). You can edit the task ID lists in
[`benchmarks/swebench-difficulty.json`](benchmarks/swebench-difficulty.json) to
set your own categories. The runner defaults to `../590_agents`; specify
`--model openai/YOUR_DEPLOYMENT` to override the model configured in the agent
environment. Set `--docker-platform linux/amd64` only on a host that needs x86_64
emulation. Results are written to `jobs/` and can be opened with
`uv run harbor view jobs`.

The sibling project registers implementations under the shared `agents590` CLI.
Check it out alongside this repository, or set `AGENTS_PROJECT` to its local path.
Inspect them with `uv run --project ../590_agents agents590 --list`.

```sh
# API-free check of the local package installation and CLI integration.
make agent AGENT=krisj_echo

# Evaluate an implemented agent with explicit model/configuration.
make agent AGENT=my-agent MODEL=openai/YOUR_DEPLOYMENT ENV_FILE=../590_agents/.env

# Choose another checkout of the agent project.
make agent AGENT=krisj_echo AGENTS_PROJECT=../590_agents
```

The `krisj_echo` agent returns the task instruction and intentionally leaves the starter
unchanged; expect reward **0** with no agent exception. The sibling `krisj_starter`
implementation remains the course scaffold and fails explicitly until its loop
is implemented. Actual model-backed agents can make billable requests.

All implementations use one generic
[`LocalCliAgent`](src/eval_adapters/local.py) adapter. It snapshots the sibling
package's metadata, lockfile, README, and `src/`, uploads that snapshot, installs
its locked runtime dependencies in a sandbox virtual environment, and runs
`python -m agents590 <agent> -i <instruction>`. It requires no per-agent adapter
or model SDK code in this repository. Each trial gets the source as it exists
when setup runs; host edits are not live-mounted into task containers.

The equivalent direct Harbor command is:

```sh
uv run --locked harbor run --path tasks \
  --agent eval_adapters.local:LocalCliAgent \
  --ak agent=krisj_echo --ak package_path=../590_agents --env docker

# Restrict the same run to two tasks (glob patterns also work).
uv run --locked harbor run --path tasks \
  --agent eval_adapters.local:LocalCliAgent \
  --ak agent=krisj_echo --ak package_path=../590_agents --env docker \
  --include-task-name krisj_fix_add --include-task-name lucasdmo_feature_merge
```

`--ak` / `--agent-kwarg` accepts adapter options:

| Option | Default | Purpose |
| --- | --- | --- |
| `agent` | `krisj_starter` | Registered sibling CLI agent name |
| `package_path` | `../590_agents` | Local package root containing `pyproject.toml`, `uv.lock`, and `src/` |
| `env_file` | unset | Explicit host environment file for the agent process |

`env_file` is parsed on the host and its values are passed to the agent process.
The file is never included in the source upload. Explicit Harbor `--ae KEY=value`
settings take precedence. Keep actual credentials out of shell arguments and job
configs; model-provider documentation and `.env.example` belong to `590_agents`.
Agent stdout/stderr are saved in the trial's `agent/` logs directory on successful
CLI exit. The adapter sets `AGENTS590_LOG_DIR` so instrumented agents such as
`lukeb23` can write `events.jsonl` throughout execution. After collection, including
failed runs, it converts that journal into `agent/trajectory.json` for Harbor's
Trajectory tab and records reported token totals. See
[logging and custom notes](docs/running-agents.md#review-results-in-harbors-ui).

## Compare models

`--model` is repeatable; Harbor passes each run's model to the sibling CLI:

```sh
uv run --locked harbor run --path tasks \
  --agent eval_adapters.local:LocalCliAgent \
  --ak agent=krisj_starter --ak package_path=../590_agents \
  --model openai/YOUR_FIRST_DEPLOYMENT --model openai/YOUR_SECOND_DEPLOYMENT \
  --print-config
```

[`experiments/model-comparison.yaml`](experiments/model-comparison.yaml) shows the
same pattern using two agent configurations. Edit the agent, model identifiers,
and paths for your experiment. Its dataset discovers every task in `tasks/`.
Preview it without Docker, credentials, or model requests:

```sh
uv run --locked harbor run --config experiments/model-comparison.yaml --print-config

# Select a subset from the comparison's dataset.
uv run --locked harbor run --config experiments/model-comparison.yaml \
  --path tasks --include-task-name 'lucasdmo_*' --print-config
```

When filtering a YAML config through CLI flags, Harbor 0.24.0 requires the
explicit `--path tasks` alongside the filters.

Once the selected sibling implementation is ready, omit `--print-config` to run
it. In Harbor 0.24.0, use `--agent` together with CLI `--model` to replace a YAML
agent/model list; `--model` alone retains the YAML list.

## Tasks and generated output

[`tasks/krisj_fix_add/`](tasks/krisj_fix_add/) is a minimal task that fixes a broken
`add()` function. [`tasks/leoa_snake-to-camel/`](tasks/leoa_snake-to-camel/) tests
renaming Python variables while preserving dictionary keys and behavior.

Expect oracle reward **1** and baseline reward **0**. Without `TASKS`, these
targets run all tasks under `tasks/`.

Each task has instructions, `task.toml`, an environment image, a reference
solution, and a pytest verifier. Read
[Authoring a Harbor eval task](docs/authoring-tasks.md) for local examples.

Harbor writes results under `jobs/`. Run `uv run harbor view jobs` to inspect them.
`make clean` removes generated jobs, Harbor state, Python/pytest/Ruff caches,
coverage reports, and build outputs, preserving virtual environments, Git data,
source, and lockfiles. Dependencies are pinned in `uv.lock`.

Use pytest functions, plain assertions, fixtures, and parametrization for host
and task tests. Host pytest excludes `tasks/` and `jobs/`. After changing a task
environment or verifier, run `make oracle` and `make baseline`.

References: [Harbor custom agents](https://docs.harborframework.com/agents/custom-agents),
[job configs](https://docs.harborframework.com/jobs/configs), and
[task authoring](https://docs.harborframework.com/tutorials/create-a-task).

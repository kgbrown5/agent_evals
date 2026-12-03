.PHONY: setup check test clean agent oracle baseline swebench-generate swebench-agent swebench-easy swebench-medium swebench-hard handwritten-agent swebench-resume

AGENTS_PROJECT ?= ../590_agents
HARBOR_ADAPTERS ?= ../harbor-adapters
AGENT ?= krisj_starter
TASKS ?=
MODEL ?=
ENV_FILE ?=
N_TASKS ?=
SEED ?= 590
DIFFICULTY ?=
SOURCE ?= swebench
JOB_PATH ?=
ARGS ?=

TASK_FLAGS = $(foreach task,$(TASKS),--include-task-name "$(task)")

setup:
	uv sync --locked

check:
	uv run --locked ruff check .
	uv run --locked ruff format --check .
	uv run --locked pyright

test:
	uv run --locked python -m pytest

clean:
	rm -rf jobs .harbor htmlcov build dist
	rm -f .coverage .coverage.*
	find . -type d \( -name .git -o -name .venv \) -prune -o \
		-type d \( -name __pycache__ -o -name .pytest_cache -o -name .ruff_cache -o -name '*.egg-info' \) \
		-prune -exec rm -rf {} +

# Run all tasks by default; TASKS accepts task names or glob patterns.
agent:
	uv run --locked harbor run --path tasks $(TASK_FLAGS) \
		--agent eval_adapters.local:LocalCliAgent --env docker \
		--ak agent="$(AGENT)" --ak package_path="$(AGENTS_PROJECT)" \
		$(if $(MODEL),--model "$(MODEL)",) \
		$(if $(ENV_FILE),--ak env_file="$(ENV_FILE)",) $(ARGS)

# Verifies the task's reference solution without making model calls.
oracle:
	uv run --locked harbor run --path tasks $(TASK_FLAGS) --agent oracle --env docker $(ARGS)

# The unmodified task should earn a reward of 0.
baseline:
	uv run --locked harbor run --path tasks $(TASK_FLAGS) --agent nop --env docker $(ARGS)

# Generate the committed SWE-bench Verified 100 selection from the official adapter.
swebench-generate:
	uv run python scripts/generate_swebench_tasks.py --adapters-project "$(HARBOR_ADAPTERS)"

# Run all SWE-bench tasks, a difficulty group, or a seeded random subset.
SWEBENCH_COMMON_ARGS = --agent "$(AGENT)" --package-path "$(AGENTS_PROJECT)" \
	$(if $(ENV_FILE),--env-file "$(ENV_FILE)",) $(if $(MODEL),--model "$(MODEL)",) \
	$(if $(N_TASKS),--n-tasks "$(N_TASKS)",) --seed "$(SEED)" $(ARGS)

swebench-agent:
	uv run python scripts/run_swebench.py --source "$(SOURCE)" $(SWEBENCH_COMMON_ARGS) \
		$(if $(DIFFICULTY),--difficulty "$(DIFFICULTY)",)

swebench-easy:
	uv run python scripts/run_swebench.py --source swebench $(SWEBENCH_COMMON_ARGS) --difficulty easy

swebench-medium:
	uv run python scripts/run_swebench.py --source swebench $(SWEBENCH_COMMON_ARGS) --difficulty medium

swebench-hard:
	uv run python scripts/run_swebench.py --source swebench $(SWEBENCH_COMMON_ARGS) --difficulty hard

handwritten-agent:
	uv run python scripts/run_swebench.py --source handwritten $(SWEBENCH_COMMON_ARGS)

# Resume unfinished trials in an existing Harbor job.
swebench-resume:
	uv run python scripts/run_swebench.py --resume-job "$(JOB_PATH)"

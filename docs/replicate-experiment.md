# Replicate the fixed vs adaptive agent experiment

This guide reproduces the experiment conducted [here](). It compares the two Sanjana/Katie agent implementations from [`590_agents`](https://github.com/sgopal08/590_agents/) on the repository's 40 easy tasks and 58 medium tasks, using `gpt-5.6-luna`.

## What is compared

The agent implementations are registered in `590_agents` as `sanjana_katie_agent_fixed` and `sanjana_katie_agent_adaptive`. The fixed variant uses a fixed lead, planner, and reviewer team. The adaptive variant recruits collaborators on demand. Both call the shared `run_team` workflow, use a maximum of three agents by default, and share the same model unless configured otherwise.

The recorded paired runs used the full difficulty groups from `benchmarks/swebench-difficulty.json`: 40 easy tasks and 58 medium tasks. They used Harbor's Docker environment, one attempt per task, one concurrent trial, and zero retries. The model observed in the agent trajectories is `gpt-5.6-luna`. Each task trial is scored by its Harbor task verifier. The difficulty labels are based on Harbor adapter estimated fix time: easy is under 15 minutes; medium is 15 minutes to one hour. The two hard tasks are outside this comparison.

## Prerequisites

Use a sibling checkout layout:

```text
your_directory/
  agent_evals/
  590_agents/
  harbor_adapters/
```

Install `uv` and Docker Desktop, and start Docker. From `agent_evals/`, install both locked projects and confirm the agent registrations:

```sh
uv sync --locked
uv sync --locked --project ../590_agents
uv run --project ../590_agents agents590 --list
```

Configure `../590_agents/.env` from that repository's `.env.example` with your authorized UNC Azure subscription key, endpoint, and enabled deployment. Keep the file private and out of version control. Do not put credentials in command arguments. The evaluation adapter reads the env file on the host and forwards its values to the agent process; it does not upload the `.env` file.

Generate the local Harbor task folders from the committed SWE-bench selection if they are not present:

```sh
make swebench-generate
```

## Run both agents

Follow the `swebench-easy` and `swebench-medium` targets documented in [`running-agents.md`](running-agents.md#run-swe-bench-verified-100). Run all four commands from `agent_evals/`, using the same model and credential file for each agent. The registered agents are `sanjana_katie_agent_fixed` and `sanjana_katie_agent_adaptive`.

```sh
make swebench-easy AGENT=sanjana_katie_agent_fixed MODEL=openai/gpt-5.6-luna ENV_FILE=../590_agents/.env
make swebench-easy AGENT=sanjana_katie_agent_adaptive MODEL=openai/gpt-5.6-luna ENV_FILE=../590_agents/.env

make swebench-medium AGENT=sanjana_katie_agent_fixed MODEL=openai/gpt-5.6-luna ENV_FILE=../590_agents/.env
make swebench-medium AGENT=sanjana_katie_agent_adaptive MODEL=openai/gpt-5.6-luna ENV_FILE=../590_agents/.env
```

These targets use every task in the selected difficulty group, not a random subset. The committed groups contain 40 easy and 58 medium tasks; inspect `benchmarks/swebench-difficulty.json` if you want the task IDs. Both agents in a group therefore receive the same task IDs. The `openai/` prefix is the model identifier syntax used by the runner and agent provider; the recorded trajectories identify the model as `gpt-5.6-luna`.

The runs use Harbor's Docker environment, one concurrent trial, one attempt per task, and no retries. The wrapper defaults to one concurrent trial; Harbor defaults to one attempt and no retries. Keep these settings, the `.env` deployment configuration, and the agent source version the same across each pair. The adaptive agent reads `AGENTS590_MAX_AGENTS` if set and otherwise defaults to three; check that environment value when reproducing the run. The fixed agent uses a three-agent team.

These commands make billable model requests. Each invocation creates a Harbor job under `jobs/`; save the four job paths and do not clean the directory until the comparison is complete. To preview a command without running model calls, append `ARGS=--print-config`.

## Scoring

Each task verifier gives a binary reward: `1` for passing and `0` for failing. Each difficulty and agent is given a mean score [1, 0] as an average of every task score in the specified test.

Also compare the task-level outcomes as pairs: fixed-only passes, adaptive-only passes, both pass, and both fail. Report exceptions separately from verifier failures. An exception is a setup, agent execution, timeout, or other Harbor error; it is not evidence that the verifier awarded zero. For each difficulty score, rerun or otherwise account for errored/missing trials before treating the denominator as 40 (easy) or 58 (medium). Keep any verifier timeout or agent error visible in the report.

## Compare the results

Start Harbor's results viewer from the repository root:

```sh
uv run harbor view jobs
```

Open each job and inspect the same task names in both runs. The job summary shows aggregate reward and errors. For a failed or errored trial, inspect its verifier output, `reward.txt`, exception details, agent stdout/stderr, and trajectory where available. The trial's Config view confirms the task, agent, and model. Raw files are under `jobs/<job>/<trial>/`.

For a concise comparison, make one task-level table per difficulty, with columns for task name, fixed reward/status, adaptive reward/status, and notes. Report each agent's passes, success rate, and exceptions for easy and medium separately. Also report paired outcomes in each group: fixed-only passes, adaptive-only passes, both pass, and both fail. Discuss task-level differences alongside aggregate rates; with one attempt per task, this compares these particular runs and does not estimate run-to-run variance.

## References

- [Evaluation repository README](../README.md) for setup, Harbor task behavior, score semantics, job viewing, and the distinction between handwritten tasks and the SWE-bench benchmark.
- [Running agents](running-agents.md) for the local adapter, model/environment configuration, and reviewing Harbor logs and trajectories.
- [`590_agents` README](https://github.com/sgopal08/590_agents/blob/main/README.md) for the shared CLI, agent registration, provider setup, and credential handling.
- [SWE-bench Verified 100 selection](../benchmarks/swebench-verified-100.json) for the committed 100-task sample and its documented COMP 590 seed.

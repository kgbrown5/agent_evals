# COMP 590H: Final Project Write-Up

Experiment by [Katie Brown](https://github.com/kgbrown5) & [Sanjana Gopalswamy](https://github.com/sgopal08), check out the [agent repository](https://github.com/sgopal08/590_agents) and the [evaluation repository](https://github.com/kgbrown5/agent_evals).

## Research Question

How does adaptive multi-agent collaboration, in which a coding agent dynamically recruits additional agents based on task requirements, compare to fixed multi-agent collaboration in terms of reasoning ability, output quality, accuracy, and token efficiency across various coding tasks?

### Hypothesis & Target

We hypothesize that adaptive multi-agent collaboration will outperform fixed multi-agent collaboration in task accuracy, output quality, and token efficiency.

The original study is from is the paper [*MDAgents: An Adaptive Collaboration of LLMs for Medical Decision-Making*](experiment.md#citations) (a paper that is referenced in section 6.4.3 of the [*Agentic Reasoning*](experiment.md#citations) paper) which found that MDAgents achieved the highest accuracy on 7 of 10 medical benchmarks, outperforming approaches that always use a single agent or a fixed multi-agent setup.

While this evidence only addresses the accuracy of the task, we also believe this could extend to the quality of output for coding tasks. We believe that adaptive collaboration will also yield higher token efficiency than fixed multi-agent collaboration as agents will only be added as needed, therefore lowering token usage.

### Method

Our original agents supported reading and writing files, executing shell commands, and finding and implementing skills. However, they did not support multi-agent collaboration, so comparing an original agent against a modified agent would not have directly addressed our research question. Instead, we compared a fixed multi-agent system against an adaptive multi-agent collaboration system. The fixed system was constrained to using exactly three agents per test, while the adaptive system dynamically recruited additional agents based on the requirements of each task.

We evaluated the agents on a fixed, 100-task subset of `SWE-bench/SWE-bench_Verified` to see how they performed on coding tasks that required independent reasoning and design decisions. Each task verifier gives a binary reward: `1` for passing and `0` for failing. Each agent is given a mean score `[1, 0]` as an average of every task score in the specified difficulty test. We compared their outcomes and resource use across the tests; each agent was tested once because of time constraints.

We used GPT-Luna 5.6 as our baseline model and included total token consumption in our analysis. We chose to build on Sanjana’s harness because we felt it was in a better place to support multi-agent functionality.

## Results

We are omitting baseline agent results from this study as our research question targets the performance of two different multi-agent collaboration techniques and our baseline agent does not support multi-agent collaboration.

### Easy Eval Performance
> 40 SWEBench eval tasks that we categorized as `Easy` because they were estimated to take less than 15 minutes.

| Agent | Mean Score | Avg Tokens/Trial | Avg Time/Trial |
| --- | ---: | ---: | ---: |
| Fixed | .80 | 820,518.3 | 263.44 s |
| Adaptive | .72 | 280,621.0 | 270.85 s |

#### Reasoning approach

The difference in the harness’s use of multi-agent collaboration shows up in the trajectories: the fixed agent used collaborators on **40/40** tasks and averaged **41.8** trajectory steps; the adaptive agent used collaborators on **20/40** and averaged **20.7** steps.

These approaches trade consistency for flexibility. Fixed guarantees planning and a review pass, but pays for those steps on every task, even when they may not help. Adaptive can avoid that overhead or call for a targeted review, but its results depend on the lead recognizing when another perspective is useful.

#### Implementation

More steps did not guarantee a correct patch. On `sympy-22714`, fixed’s reviewer checked the `evaluate=False` edge cases, and fixed passed; adaptive’s implementation failed verification. On `django-11433`, fixed passed while adaptive failed. The reverse happened on `sphinx-9591`: adaptive worked solo and passed, while fixed used a planner and reviewer but failed. Fixed also hit the 100 tool-call limit during review on `sphinx-8459`, although that task still received full reward. These examples suggest that review can catch useful details, but the added process can also consume the tool budget without ensuring a pass.

#### Performance

The fixed agent scored **32/40 (0.800)**, compared with **29/40 (0.725)** for adaptive, a difference of 3 tasks. They passed the same 28 tasks and failed the same seven. Among the other five, fixed passed four that adaptive failed, while adaptive passed one that fixed failed.

Fixed used **32.5 million** input tokens and **368,558** output tokens, compared with adaptive’s **11.0 million** input tokens and **192,863** output tokens. Fixed had one agent-exit error, despite the affected task receiving full reward; adaptive had none. For these runs, fixed scored higher at substantially greater token use, while adaptive was more economical but scored lower.

### Medium Eval Performance
> 58 SWEBench eval tasks that we categorized as `Medium` because they were estimated to take between 15 minutes and 1 hour.

| Agent | Mean Score | Avg Tokens/Trial | Avg Time/Trial |
| --- | ---: | ---: | ---: |
| Fixed | .64 | 825,988.1 | 296.18 s |
| Adaptive | .62 | 628,150.5 | 235.58 s |

#### Reasoning approach

In these runs, fixed delegated on **58/58** tasks and averaged **42.5** trajectory steps, while adaptive delegated on **44/58** and averaged **28.9** steps. Adaptive’s workflow was more selective, but the traces don’t show that either approach reasoned better overall.

The task reviews illustrate both potential benefits and limits. On `sphinx-9602`, adaptive’s reviewer caught a possible bug in how literal values were converted to docutils text; adaptive passed. On `django-13569`, fixed’s reviewer identified a need to handle nested random expressions; fixed passed.

#### Implementation

The adaptive agent’s flexibility sometimes led to a useful, targeted review, as on `sphinx-9602`. But on `django-13569`, adaptive exceeded the 100 tool-call limit while recruiting or working with a collaborator, then exited with an error. Fixed completed that task successfully. This points to a tradeoff: adaptive can avoid unnecessary delegation, but its delegation choices can also consume the available tool budget.

#### Performance

Both agents were tested on the same 58 tasks. Fixed scored **37/58 (0.638)** and adaptive **36/58 (0.621%)**, a one-task difference. Both passed 32 tasks and failed 17; on the remaining nine, fixed passed five that adaptive failed, and adaptive passed four that fixed failed. Fixed had no agent errors; adaptive had one.

Fixed used **47.3 million** input tokens plus **630,909** output tokens and adaptive used **36.0 million** input tokens plus **407,452** output tokens. In these runs, fixed was slightly more accurate and more resource-intensive; adaptive used fewer tokens but had one tool-limit error.

The evidence supports a near tie in accuracy, with fixed slightly ahead and adaptive using fewer tokens.

## Compare Results (Fixed vs Adaptive)

Across the two matched task sets (98 tasks per agent), fixed scored slightly higher, while adaptive used substantially fewer tokens.

Fixed overall received a higher score on all evals, receiving a mean score of **0.70 (69/98)**, benefiting from the reviewer’s feedback. Adaptive received a mean score of **0.66 (65/98)**, but used **41% fewer** tokens (**47.7M** vs fixed’s **80.7M**) because the lead subagent had the freedom to decide how many subagents to use.

The gap between fixed and adaptive agent success also shrank between the `Easy` and `Medium` eval task trials, and both scores went down as estimated task time went up. We would have to run repeated trials to verify this correlation.

### Execution Trace

Examining how the agents’ approaches differ on the task `astropy-7671`. In this task, `minversion` fails on a version comparison, and the agent must fix a TypeError when comparing version strings containing alphanumeric suffixes.

The adaptive agent decided to complete this task solo, with only one agent instance. Both pass, but the fixed agent used **39** trajectory steps and about **485k** input tokens; adaptive used **15** steps and about **128k**.

The fixed agent comes with the benefits of a guaranteed review loop that can surface broader compatibility concerns, while the adaptive agent is able to take a shorter path on tasks.

### Constraints

Because of the time it took to run the evals, and the limits of what our computers could handle, we were only able to run each set of eval tasks once on each agent.

We also excluded the two final `Hard` eval tasks in the 100-task `SWE-bench_Verified` subset because they were estimated to take 1-4 hours and wanted to prioritize analyzing the runs we categorized as `Easy` and `Medium`.

## Conclusions

Our results suggest that fixed and adaptive collaboration each do one thing well. Fixed collaboration's structured roles gave every task a planner and a reviewer. That guaranteed second look helped it score slightly higher (**0.70** vs **0.66**), and it tended to catch edge cases that adaptive missed when it chose to work solo. Adaptive delegation was far more cost-efficient. It reached nearly the same accuracy with **41% fewer** tokens, because it skipped help on simpler tasks and brought in collaborators more often as tasks got harder (**50%** of `Easy` tasks vs **76%** of `Medium`). Neither approach was strictly better, so the strongest orchestration design likely combines the two, a lightweight review on every task, with the lead deciding when to bring in additional planners or investigators. 

Another thing we learned is that even a single multi-agent technique can be structured in many ways, roles, timing, context and team size. Because tasks took so long to run, we tested only simpler tasks and small teams of up to three agents. With a model this capable, it was hard to tell whether small orchestration changes really mattered on simpler tasks, and the agents agreed on 84 of 98 tasks. Larger differences may only appear on complex, multi-file tasks, which we couldn't run in the time we had.  

Finally, our results show that accuracy alone doesn't tell the whole story. The accuracy difference between the two agents was small and came from a single run, while the cost difference was large and consistent. For teams deciding how to orchestrate coding agents, how much each solved task costs may matter as much as the success rate.

### Next Steps & Future Work

Next, we would try other ways for the agents to collaborate. In our current design, each collaborator starts with fresh context in an assigned role and reports only to the lead. A natural extension is to let collaborators exchange feedback with each other and revise their work over several rounds. We would also test on harder, multi-file tasks, which we had to limit because of long run times. Harder tasks would let us raise the agent cap and see whether larger teams help as task complexity grows.

> Details on how to replicate this experiment can be found [here](https://github.com/kgbrown5/agent_evals/blob/main/docs/replicate-experiment.md)

## Citations

Survey Paper: Yubin Kim, Chanwoo Park, Hyewon Jeong, Yik Siu Chan, Xuhai Xu, Daniel McDuff, Hyeonhoon Lee, Marzyeh Ghassemi, Cynthia Breazeal, Hae Won Park (2024), [MDAgents: An Adaptive Collaboration of LLMs for Medical Decision-Making](https://arxiv.org/abs/2404.15155).

Original Study: Wei et al. (2026), [Agentic Reasoning for Large Language Models](https://arxiv.org/pdf/2601.12538).

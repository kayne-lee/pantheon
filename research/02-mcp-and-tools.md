# MCP servers and tool use: what is already measured

Checked 2026-12-28. Licences come from the GitHub API. "Vendor" marks a company measuring its own product. Paragraphs starting "Inference" are mine, not a source's.

## Summary

- The main MCP benchmarks compare models with servers always connected. I found no arm without them.
- Comparisons with a baseline exist, but they are few and recent. Results run from clearly harmful to modestly helpful, and depend on model, harness and task.
- The closest precedent found that adding typed tools to an agent that already had bash gave no detectable pooled gain and usually cost more tokens ([Is Bash All You Need?](https://arxiv.org/abs/2609.11999)).
- More tools usually hurt, by very different amounts per model. Tool search saves context but can miss the right tool.
- Description rewriting has mixed evidence. In the most careful test, description-only edits gave no significant gain and raised cost ([AT-AT](https://arxiv.org/abs/2610.34679)).
- Best local starting points: MCPMark's filesystem and Postgres tasks, and ComplexMCP.

## 1. Benchmarks

| Suite | Size | Grading | Best result reported | Code licence | Main weakness |
|---|---|---|---|---|---|
| [MCPMark](https://arxiv.org/abs/2509.24002) | 127 tasks, 5 servers | Scripts check state | GPT-5 medium 52.6% pass@1, 33.9% on all 4 runs | [Apache-2.0](https://github.com/eval-sys/mcpmark) | Notion and GitHub need accounts |
| [MCP-Universe](https://arxiv.org/abs/2508.14704) | 231 tasks, 11 servers | Execution-based checks | GPT-5 43.7% | [Apache-2.0](https://github.com/SalesforceAIResearch/MCP-Universe) | API keys, live data |
| [MCP-Bench](https://arxiv.org/abs/2508.20453) | 28 servers, 250 tools, 20 models | Rules plus LLM judge | Composite score, not pass rate | [README says Apache 2.0](https://github.com/Accenture/mcp-bench); no licence file detected | Judge, live servers |
| [LiveMCPBench](https://arxiv.org/abs/2508.01780) | 95 tasks, 70 servers, 527 tools, 12 models | LLM judge | Claude Sonnet 4 79.0% | [Apache-2.0](https://github.com/icip-cas/LiveMCPBench) | Judge, changing data |
| [MCP-Atlas](https://arxiv.org/abs/2602.00933) | 1,000 tasks (500 public), 36 servers, 220 tools, 20 models | LLM judge on claims | 82.2% | [MIT on GitHub](https://github.com/scaleapi/mcp-atlas), Apache 2.0 in paper; [data CC BY 4.0](https://huggingface.co/datasets/ScaleAI/MCP-Atlas) | Judges differ by up to 4.6 points |
| [Toolathlon](https://arxiv.org/abs/2510.25726) | 108 tasks, 32 apps, 604 tools | Per-task scripts | Claude Sonnet 4.5 38.6% | [MIT](https://github.com/hkust-nlp/Toolathlon) | Account setup |
| [MCPVerse](https://arxiv.org/abs/2508.16260) | 65 servers, 550+ tools | LLM judge plus state scripts | Claude Sonnet 4 62.4% with 220+ tools | [Apache-2.0](https://github.com/hailsham/mcpverse) | API tool caps confound some models |
| [ComplexMCP](https://arxiv.org/abs/2605.10787) | 47 tasks, 7 sandboxes, 300+ tools | Deterministic state diff | Gemini 3 Flash 55.3%; humans 93.6% | [MIT](https://github.com/ATH-MaaS/complex-mcp) | Few tasks, synthetic apps |
| [MCP-Persona](https://arxiv.org/abs/2606.02470) | 173 tasks, 24 servers | LLM judge on checkpoints | Claude Sonnet 4.5 38.7% | [README says MIT](https://github.com/wwh0411/MCP-Persona); no licence file detected | Simulated apps |

Also relevant:

- [MCPEval](https://arxiv.org/abs/2507.12806) generates tasks, but its [repository](https://github.com/SalesforceAIResearch/MCPEval) is archived.
- [DynamicMCPBench](https://arxiv.org/abs/2607.20531) generates tasks for servers you supply, covering 750 tasks, 121 servers and 24 models. No model solved 31% of tasks. Its code is [Apache-2.0](https://github.com/ITMO-NSS-team/DynamicMCPBench).
- [ThinkingBox](https://arxiv.org/abs/2608.19741) has 507 business tasks graded on backend state. Claude Opus 5 falls from 66.5% on one attempt to 47.5% on 20 straight. The [framework](https://github.com/microsoft/thinkingbox) is MIT, but the linked data repository returned 404 when checked.
- [BFCL](https://gorilla.cs.berkeley.edu/leaderboard.html) scores function calls, originally by comparing syntax trees. Its [code](https://github.com/ShishirPatil/gorilla) is Apache-2.0. [tau2-bench](https://github.com/sierra-research/tau2-bench) (MIT) simulates customer service with tools and policies. Neither is specific to MCP.

Inference: pass@1 alone is not enough. MCPMark and ThinkingBox both lose many points when every repeat must pass.

## 2. With the server versus without it

**Typed tools versus bash.** A Microsoft-authored study ran two models on 174 TheAgentCompany tasks and 480 APEX-Agents tasks ([paper](https://arxiv.org/abs/2609.11999)). Bash alone beat typed tools alone by 21.8 to 24.5 points on the first suite and 4.8 to 7.4 on the second, using 19 to 72% fewer tokens. On TheAgentCompany with Opus 4.8:

| Interface | Score | Tokens |
|---|---|---|
| Typed tools | 44.9% | 945k |
| Bash plus typed tools | 67.2% | 569k |
| Bash | 69.4% | 264k |

The authors built the typed tools for this suite, so it does not test a popular third-party server.

**Code-analysis servers in Claude Code.** [One study](https://arxiv.org/abs/2611.07286) used Haiku 4.5 with a baseline of normal built-in tools:

| Task | Baseline | With a server | Tokens |
|---|---|---|---|
| Fault finding, recall@10 | 0.717 | 0.757 to 0.829 | 25 to 39% fewer |
| SWE-bench Pro, resolved | 49.0% | 44.3 to 50.6% | 17 to 26% fewer |
| Test writing | 44.7% | 37.9 to 47.8% | More in every case |

The server arms also had a prompt telling the agent to use the server, so the effects cannot be separated.

**A code-graph tool.** [Another study](https://arxiv.org/abs/2609.30725) attached CodeGraph to Claude Code over MCP. On SWE-bench Verified, pass rate changed by -0.8 points and cost by +8.3%. On SWE-bench Pro the changes were +1.9 points and +12.2%.

**MCP versus the `gh` CLI.** [One GitHub workflow](https://arxiv.org/abs/2608.08654) across seven harnesses gave MCP/CLI token ratios from 0.43x to 29x, with a median of 0.93. The authors call this inconclusive. Harness choice moved input tokens about 20-fold. Agents often ignored the interface they were assigned.

**Same actions, different presentation.** [MICA](https://arxiv.org/abs/2610.34298) renders one action set as MCP or CLI. The winner flips: on ALFWorld, Qwen3-14B scored 20.1 with MCP and 56.7 with CLI, while Gemini 2.5 Flash scored 67.2 and 56.7.

**One code tool only.** [Restricting coding agents](https://arxiv.org/abs/2607.10569) to a single `execute_code` MCP tool left pass rates statistically tied. Cost fell significantly in two of four model and task combinations.

**Chat models.** [MCPGauge](https://arxiv.org/abs/2508.12566) found accuracy fell 9.5% on average with MCP, while input tokens rose 3.25x to 236.5x. Many of its tasks need no external tool.

**Desktop agents.** Adding MCP to a GUI-only agent moved o3 from 8.3% to 20.4% (15 steps) and Claude Sonnet 4 from 40.1% to 43.3% (50 steps) in [OSWorld-MCP](https://arxiv.org/abs/2510.24563).

Inference: "server present versus absent" is not one question. If the baseline has a shell, a server mostly competes with commands the model already knows. If the baseline has no other access, the server wins by default. Pantheon should report both, labelled separately.

## 3. Token overhead, tool count and mitigations

**Overhead**

- Vendor: Anthropic reports about 55K tokens for 58 tools across five servers, with GitHub's 35 tools taking about 26K ([post](https://www.anthropic.com/engineering/advanced-tool-use)).
- MCPVerse's 220+ tools take about 44K tokens, and its full set about 147K ([paper](https://arxiv.org/abs/2508.16260)).

**Degradation**

- In [MCPVerse](https://arxiv.org/abs/2508.16260), Claude Sonnet 4 fell from 62.4 to 44.2 between those two settings, while going from only the needed tools to 220+ did not hurt it (62.3 to 62.4) or GLM-4.5 (55.0 to 59.1).
- In a [single-call test](https://arxiv.org/abs/2505.10570) with catalogues from 8K to 120K tokens, the authors report losses of 7 to 85%. GPT-4o was among the least affected.
- [GatewayBench](https://arxiv.org/abs/2610.23449) added 1,500 irrelevant tools. GPT-5.1 fell from 75.3 to 65.3, GPT-5.4 from 87.2 to 83.3. These are single runs.

**Tool search and gateways**

- Vendor: Anthropic reports context falling from about 77K to 8.7K tokens, and Opus 4 rising from 49% to 74% on an internal MCP test ([post](https://www.anthropic.com/engineering/advanced-tool-use)). It says selection degrades past 30 to 50 tools ([docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool)).
- Competing vendor: Arcade tested that search on 4,027 tools and found the right one in 56% (regex) and 64% (BM25) of 25 tasks ([post](https://www.arcade.dev/blog/anthropic-tool-search-4000-tools-test)).
- Vendor: Arcade's [own retrieval paper](https://arxiv.org/abs/2610.23707) cut Codex input tokens 17.2% but the bill only 5.5%, with an interval that includes zero. A fixed list was cheaper below about 25 to 28 tools.
- GatewayBench's search-style gateway cut GPT-5.4 from 233.3k to 12.6k tokens per turn at 1,500 extra tools. With no extra tools it dropped GPT-5.1 from 75.3 to 47.5 ([paper](https://arxiv.org/abs/2610.23449)).
- On [ComplexMCP](https://arxiv.org/abs/2605.10787), retrieving 30 tools took Gemini 3 Flash from 55.3% to 13.5%.

**Code execution**

- Vendor: Anthropic's 150,000 to 2,000 token figure is a worked example with no test method given ([post](https://www.anthropic.com/engineering/code-execution-with-mcp)). Its measured average saving was 37%, from 43,588 to 27,297 tokens ([post](https://www.anthropic.com/engineering/advanced-tool-use)).
- Independently of Anthropic, code-based calling cut Opus 4.8 from 945k to 406k tokens on TheAgentCompany and scored 52.9%, still below plain bash ([paper](https://arxiv.org/abs/2609.11999)).

Inference: record billed cost as well as tokens. Caching makes the two diverge.

## 4. Automatic description and schema optimization

**Mixed or negative**

- [AT-AT](https://arxiv.org/abs/2610.34679) (Netflix) used 30 trials per tau2 task and paired tests. Description-only edits were not significant in any domain: Airline 52.2 to 51.3, Retail 77.0 to 74.1, Telecom 29.5 to 31.2. Telecom cost per run rose from $0.10 to $0.29. The full method helped GPT-4.1 on Telecom (29.5 to 36.8), but averaged over five agent models that gain vanished (41.4 to 40.7).
- A [study of 856 tools](https://arxiv.org/abs/2602.14878) found description defects in 97.1%. Fuller descriptions raised median success 5.85 points but steps by 67%, and made 16.7% of model and domain combinations worse. Three of the four models were compared with published baselines rather than reruns.

**Positive, mostly on narrower tests**

- [Trace-Free+](https://arxiv.org/abs/2602.20426) (Intuit) raised multi-step success on unseen StableToolBench tools from 33.5 to 44.6. On single steps it did not beat a simple rewrite (60.7 versus 61.6).
- [JTPRO](https://arxiv.org/abs/2604.19821) (Oracle) raised GPT-5 from 62.7 to 74.4 with 500 tools. It tunes the prompt too and needs labelled examples.

**Schemas and names**

- Renaming tools and parameters to familiar names helped small models: Llama 3.1 8B tool selection rose from 58.1 to 68.6 ([PA-Tool](https://arxiv.org/abs/2510.07248)). One result got worse: Qwen2.5-3B multi-tool selection, 75.1 to 72.6.
- A [controlled schema pilot](https://arxiv.org/abs/2603.13404) cut malformed calls, but task success stayed at zero in every condition.
- Forcing models of 0.6B to 4B to emit valid tool names cost up to 29.5 points on correctly calling nothing ([paper](https://arxiv.org/abs/2608.13959)).

**Composite tools**

- [EvoSOP](https://arxiv.org/abs/2607.07321) (Alibaba) raised multi-step scores from 80.8 to 84.2 with pruning and merging. One-shot composites lowered them to between 45.8 and 60.0. It generates code, which pantheon's fixed sequences would not.

Inference: fewer malformed calls is not evidence of more finished tasks. Any overlay needs held-out tasks, a second model and a cost check.

## 5. Reuse and gaps

**Reusable, mostly self-contained** (all still need a model API)

1. **MCPMark filesystem and Postgres**, 51 tasks. Filesystem needs [no external account](https://github.com/eval-sys/mcpmark) and Postgres runs locally. Shell and `psql` are natural baselines.
2. **ComplexMCP**, for tool count, distractors and retrieval. It runs from [one Docker image](https://github.com/ATH-MaaS/complex-mcp). A no-server arm would need a new interface.
3. **TheAgentCompany** ([MIT](https://github.com/TheAgentCompany/TheAgentCompany)), self-hosted, with published bash and typed-tool results.
4. **tau2-bench**, for description overlays, since AT-AT gives a comparison point.
5. **MCP-Atlas**, limited to the [20 servers that need no setup](https://github.com/scaleapi/mcp-atlas). Grading still uses a judge.

**Depends on accounts, keys or live data:** Toolathlon, MCP-Universe, MCP-Bench, LiveMCPBench, and MCPMark's Notion and GitHub tasks.

**Not found in this search**

- Per-server uplift for popular third-party servers, across several models and harnesses, with paired repeats and a shell baseline.
- Schema tightening alone, measured on completed tasks, with a check that old valid calls still work.
- Fixed-sequence composites added by a proxy, and the point where extra tools start to hurt.
- Description edits under tool search. Anthropic's search [indexes descriptions and argument text](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool), so an overlay also changes what is found.

**Design consequences (inference)**

- Fix and report the harness, built-in tools and tool-loading mode with every result.
- Use three arms at least: built-ins only, built-ins plus server, and server only.
- Check from proxy logs that the server was used. Report "attached but unused" separately, and block credentials for the other route.
- Test distractors similar to the right tool, not only irrelevant ones.

## Not verified

- No benchmark was run. Figures come from the papers and posts linked.
- A GatewayBench code link and licence: not found.
- Many sources are preprints.

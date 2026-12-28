# Can it be built and run on a user's own subscription?

**Verdict: technically yes, but not as planned. Terms look clear for Antigravity and good for local Codex use, but are unsettled for Claude and Grok, and depend on the provider for OpenCode. The plan should not build its own runner first.** Existing tools do most of milestone 1, the 5% target fails on Codex Plus, and clean sessions are less clean than claimed.

Read on 28 December 2026; no model was called. Links are source claims, *inference* is mine. Not legal advice.

## 1. Provider terms

| Provider | What the text says | Risk (*inference*) |
|---|---|---|
| **Anthropic, SDK** | Third parties may not [offer claude.ai login or rate limits](https://code.claude.com/docs/en/agent-sdk/overview) in their products without approval | High if pantheon uses the SDK packages |
| **Anthropic, `claude -p`** | On a plan login it [still draws from subscription limits](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan). Users may sign in to the [unmodified binary](https://code.claude.com/docs/en/legal-and-compliance) | Low to medium, unclear |
| **OpenAI** | `codex exec` [reuses saved login](https://learn.chatgpt.com/docs/non-interactive-mode). API keys are the [recommended default](https://learn.chatgpt.com/docs/auth/ci-cd-auth) for automation. Do not run Codex in ["untrusted or public environments"](https://learn.chatgpt.com/docs/auth) | Low locally; use API keys in CI |
| **Google** | Headless use, including calls from another harness, [is permitted](https://antigravity.google/docs/faq/) | Lowest |
| **xAI** | Docs offer headless mode for [scripts and other apps](https://docs.grok.com/build/overview), but list an API key for "CI and scripts" | Unclear |
| **OpenCode** | Its [terms](https://opencode.ai/legal/terms-of-service) cover its own service. The model provider's terms also apply | Depends on provider |

- **Anthropic's open question.** Its docs call `claude -p` the Agent SDK ["via the CLI"](https://code.claude.com/docs/en/headless), which weakens the plan's SDK/CLI distinction. The legal page bars routing requests through plan credentials "on behalf of" users and says limits assume "ordinary, individual usage". The [consumer terms](https://www.anthropic.com/legal/consumer-terms) bar scripted access unless Anthropic permits it. A local tool that starts the user's own binary looks acceptable (*inference*), but no page says so. Ask before release.
- **xAI.** The legal pages refused automated reading. A search excerpt of the [acceptable use policy](https://x.ai/legal/acceptable-use-policy) mentions a ban on bot access. A person should read it.

## 2. Limits and cost

| Agent | Published allowance | Script-readable? |
|---|---|---|
| Claude | Pro and Max have [five-hour and weekly limits](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan); verified Ultra has no five-hour limit. No current token or dollar size found | [Status line fields](https://code.claude.com/docs/en/statusline), after a response. A dependable `-p` equivalent was not found |
| Codex | Plus: [17-180 local messages per five hours](https://learn.chatgpt.com/docs/pricing) on GPT-6.2 Sol, 18-150 on 6.3 Astra, 350-3,000 on Luna. Pro currently has no five-hour limit | Yes, [`account/rateLimits/read`](https://learn.chatgpt.com/docs/app-server) |
| Antigravity | Pro and Ultra [refresh every five hours](https://antigravity.google/docs/plans/) under a weekly cap; free is weekly. No sizes | Yes, [`agy usage --json`](https://antigravity.google/docs/cli/commands/usage/) |
| Grok | One [weekly pool](https://docs.grok.com/grok/faq), shared with chat and images. No size | Yes, `grok usage --json` (local help) |
| OpenCode | Depends on provider | No single source found |

**Estimate for 12 runs.** Starting context is the plan's measured clean figure: 31,900 tokens for Claude, 11,700 for Codex, 12,900 for Grok. The rest is assumed:

- Low: 6 model calls per run, each adding 1,500 tokens and writing 400; cache warm between runs.
- High: 15 calls, 3,000 added, 1,000 written; each run starts cold.
- After the first call, earlier context is read from cache.

| Agent | Price per million: input or cache write / cache read / output | 12 runs |
|---|---|---|
| Claude Opus 5.5 or 5.6 | [$5 / $0.20 / $20](https://platform.claude.com/docs/en/about-claude/pricing) (same for both) | **$1.60 to $9.90** at API prices |
| Codex, GPT-6.2 Sol | [50 / 2.5 / 250 credits](https://learn.chatgpt.com/docs/pricing) | **15 to 91 credits** |
| Grok 4.7 | [$2 / $0.50 / $6](https://docs.grok.com/developers/models) | **$1.00 to $5.20** at API prices |
| Antigravity, OpenCode | Clean session not measured | **Not estimable** |

- Opus low, one run: 8,500 x $5 + 211,400 x $0.20 + 2,400 x $20, per million = $0.133. Times 12 = $1.59.
- Opus high, one run: 74,900 x $5 + 733,600 x $0.20 + 15,000 x $20 = $0.821. Times 12 = $9.85.
- With one-hour cache writes ($8) the high case is about $12.60. With no caching it is about $42.

**Is under 5% realistic?**

- **Codex Plus: no**, on its main models. If one run counts as one message (*inference*), 12 runs use **7% to 71%** on GPT-6.2 Sol. Only Luna fits, at 0.4% to 3.4%.
- **Claude Pro: unknown.** The allowance would have to be worth $32 to $197 at API prices (20 times the cost).
- **Grok and Codex Pro: wrong unit.** No five-hour window is published.
- Set the target against the user's **tightest** limit, and measure it.

## 3. Isolation

- **Empty HOME is fragile, not documented.** On this Mac, macOS found no login keychain with HOME pointed at an empty folder. Claude [stores logins in the Keychain](https://code.claude.com/docs/en/authentication) and keys them to `CLAUDE_CONFIG_DIR`, so a fresh config folder reads a different entry. Codex can use a file or the keyring, so the plan's test may pass here and fail elsewhere (*inference*).
- **The Codex recipe probably leaks.** It keeps the original `CODEX_HOME`, and Codex reads a [global `AGENTS.md` from there](https://learn.chatgpt.com/docs/agent-configuration/agents-md). `--ignore-user-config` is described as skipping only `config.toml`. This machine has that file, and listing skills would not reveal it.
- **Grok has the same gap.** Global rules, skills and servers live in `GROK_HOME`. The test looked clean because this machine has no personal skills there.

| Agent | Exactly one server | Stop parent instructions |
|---|---|---|
| Claude | `--mcp-config` with `--strict-mcp-config` | `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1` |
| Codex | `-c mcp_servers...` with `--ignore-user-config` (not run; local help calls `-c` deprecated) | [`project_root_markers = []`](https://learn.chatgpt.com/docs/config-file/config-advanced), plus the global file above |
| Grok | [`.grok/config.toml`](https://docs.grok.com/build/features/mcp-servers) in the project; may need folder trust | Outside a git repo it reads only the working folder |
| Antigravity | [`.agents/mcp_config.json`](https://antigravity.google/docs/mcp/) in the project; servers in `~/.gemini/config` still load | Work outside home; [global rules](https://antigravity.google/docs/rules/) still load |
| OpenCode | Project config, with an empty global config | [`OPENCODE_DISABLE_PROJECT_CONFIG=1`](https://opencode.ai/docs/instructions/) and `OPENCODE_DISABLE_CLAUDE_CODE=1`; the first may also hide the project's server (not tested) |

- **OpenCode looks workable.** An empty HOME with the original `XDG_DATA_HOME` kept its data folder and moved its config. Login was not tested.
- **Antigravity is the hardest.** Login is in the [OS keyring](https://antigravity.google/docs/install/), personal files are under `~/.gemini`, and no setting to move that folder was found. Use a separate macOS account, or an API key.
- **Background servers.** Antigravity and OpenCode can attach to a running server holding the old environment. Use `agy --no-server` and `opencode --standalone`.

## 4. Safety

| Agent | Sandbox | Still exposed |
|---|---|---|
| Claude | [Optional, shell commands only](https://code.claude.com/docs/en/sandbox-reference) | Most readable files. File tools, hooks and local servers run outside it |
| Codex | On; [no network by default](https://learn.chatgpt.com/docs/agent-approvals-security) | Project servers [can run outside it](https://learn.chatgpt.com/docs/non-interactive-mode) |
| Antigravity | [Terminal sandbox](https://antigravity.google/docs/sandbox/); hides `~/.ssh` and `.env` | Commands run outside it have full access |
| Grok | [Off by default](https://docs.grok.com/build/features/sandbox) | On macOS the child network block does nothing; `~/.ssh` is not protected |
| OpenCode | None found, only permission rules | Everything the user can reach |

**The plan's "agent's own sandbox" does not contain an MCP server.** For Claude and Codex, a server can run with the user's own access. An unknown server should require a container.

## 5. What already exists

- **`claude plugin eval`** uses the [normal login, temporary home and config folders, and a no-plugin baseline](https://code.claude.com/docs/en/plugin-evals), with real servers, a model choice, a cost ceiling and JSON output. Wrapping one skill or server in a plugin folder is trivial. Its gap: no custom-code graders, so hidden tests must run afterwards on folders saved with `--keep-temp`.
- **BenchFlow**, SkillsBench's Apache 2.0 runner, runs tasks [with and without skills](https://github.com/benchflow-ai/benchflow/blob/main/docs/evaluate/skills.md) in Docker. It [accepts Claude and ChatGPT logins](https://github.com/benchflow-ai/benchflow/blob/main/docs/evaluate/agents.md), and OpenCode and Antigravity by API key. Grok was not found.
- **A skill inside each agent** can start a check but should not run one, because that session is already contaminated.

## What the plan gets wrong, ranked

1. **It rebuilds existing runners.** The new parts are the tasks, the verdicts, single-server tests and the per-model grid.
2. **The cost target is unmeasured, uses the wrong unit, and fails on Codex Plus.**
3. **"Clean" was checked by listing skills only.** Instruction files, keychains and background servers were missed.

Smaller: Codex wants [one job at a time per login file](https://learn.chatgpt.com/docs/auth/ci-cd-auth), and no token cap appears in the help for `codex exec`, `agy` or `opencode run`.

## Three ways to build it

**A. Task pack on `claude plugin eval` (recommended for milestone 1).** Wrap the item as a temporary plugin, run the cases on both models, then run hidden tests on the saved folders. This tests the core idea with a small script. *Weakness:* Claude only, and tied to a tool Anthropic can change.

**B. Task pack and report on BenchFlow in Docker (recommended for more agents).** Contribute tasks and missing adapters, and keep only `scan`, verdicts and reports in pantheon. The container is a stronger boundary than the agents' sandboxes. *Weakness:* users need Docker, logins must enter the container, and Grok and subscription Antigravity are missing.

**C. Passive comparison from real use.** Read the agents' local logs, compare steps and tokens before and after an item is switched off, and spend runs only on suspects. It costs almost nothing. *Weakness:* it shows association, not cause, and it reads private logs.

Start with A. Move to B only if A separates the helpful, useless and harmful items.

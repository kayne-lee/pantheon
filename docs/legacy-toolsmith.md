# Legacy project preservation: `toolsmith`

Distilled from **`toolsmith`** (https://github.com/kayne-lee/toolsmith), archived into
**`pantheon`** in December 2026. Code is left in the archived `toolsmith` GitHub
repository, **not copied into `pantheon`**. This document preserves its design,
benchmark methodology, schemas, milestone specifications, acceptance criteria,
and actual state at archival time so the ideas remain usable after the local
checkout is deleted.

> Archival note: inspected read-only on 2026-12-27. At inspection time the GitHub
> repository's `archived` flag was still `false` (archiving on GitHub happens
> separately). All branch commit SHAs below are permanent permalinks on GitHub.

---

## 1. Where the code, branches, PRs, and issues live

### Repositories and branch permalinks

| Ref / branch | Full commit SHA | What it contains | URLs |
|---|---|---|---|
| Remote `main` (`origin/main`, GitHub default branch) | `9953b915efc7fb96404acb996450c0a3f9fa1192` ("Reword README without em dashes") | **Most complete code.** Milestone 1 reference server merged via PR #10, plus `split.py`, `records.py`, CLI, 3 test files, `.claude/` helpers. README has em dashes replaced with commas/parentheses/colons. | Permalink: https://github.com/kayne-lee/toolsmith/tree/9953b915efc7fb96404acb996450c0a3f9fa1192 · Branch: https://github.com/kayne-lee/toolsmith/tree/main |
| `milestone-1-reference-server` (local checked-out branch and `origin/milestone-1-reference-server` — same SHA) | `b55f0f30b97095c4ecb2d9a91ab978d2049c9d9d` ("note issue renumbering in progress log") | Same Milestone 1 code as `origin/main`; differs from `origin/main` **only** in `README.md` (em dashes retained on 3 lines). Working tree had untracked `uv.lock`. | Permalink: https://github.com/kayne-lee/toolsmith/tree/b55f0f30b97095c4ecb2d9a91ab978d2049c9d9d · Branch: https://github.com/kayne-lee/toolsmith/tree/milestone-1-reference-server |
| `plan/frontend-early` (`origin/plan/frontend-early`) | `10e01f479c8bb5c8d8cf2f0772519b5ad16f4a4a` ("move the frontend to milestone 2 and grow it per milestone") | Plan-only state **before** Milestone 1 code: 8-milestone `PLAN.md` with frontend at M2; no `reference/`, no `cli.py`, no reference tests; still has empty `src/toolsmith/server/__init__.py` and `src/toolsmith/tools/__init__.py`. Tree is identical to local `main` (`370cb9c`). | Permalink: https://github.com/kayne-lee/toolsmith/tree/10e01f479c8bb5c8d8cf2f0772519b5ad16f4a4a · Branch: https://github.com/kayne-lee/toolsmith/tree/plan/frontend-early |
| `plan/proxy-optimizer` (`origin/plan/proxy-optimizer`) | `853dcdcae0725c3999ed9b1df3a40f2f34497718` ("reframe plan around a server-agnostic optimizer") | Earlier **7-milestone** plan (no dedicated frontend milestone): M1 reference target, M2 benchmark harness, M3 proxy & telemetry, M4 description rewriting, M5 schema tightening, M6 macro synthesis, M7 results. Same pre-M1 source tree (empty `server/` and `tools/` scaffolds). | Permalink: https://github.com/kayne-lee/toolsmith/tree/853dcdcae0725c3999ed9b1df3a40f2f34497718 · Branch: https://github.com/kayne-lee/toolsmith/tree/plan/proxy-optimizer |
| Local `main` (behind `origin/main` by 7 commits) | `370cb9c81f1fcad5a2d3b2737137f8c4311558d4` ("Merge pull request #9 from kayne-lee/plan/frontend-early") | Local-only ref position (it is the merge commit of PR #9, so it exists on GitHub). Pre-Milestone-1: lacks `reference/` and reference tests; tree identical to `10e01f4`. **Do not use this as the canonical `main` link.** | Permalink: https://github.com/kayne-lee/toolsmith/tree/370cb9c81f1fcad5a2d3b2737137f8c4311558d4 |
| Initial scaffold commit (historical) | `fed44b5e1963941f21e4de7ae443c1e23e97857a` ("scaffold self-optimizing MCP server", 2026-08-05) | Original self-modifying-server scaffold: `split.py`, `records.py`, `.claude/` helpers, CI, empty `optimize/`, `server/`, `tools/` packages, `test_split.py`. | Permalink: https://github.com/kayne-lee/toolsmith/tree/fed44b5e1963941f21e4de7ae443c1e23e97857a |

Direct file permalinks on canonical `main`:

- `PLAN.md`: https://github.com/kayne-lee/toolsmith/blob/9953b915efc7fb96404acb996450c0a3f9fa1192/PLAN.md
- `PROGRESS.md`: https://github.com/kayne-lee/toolsmith/blob/9953b915efc7fb96404acb996450c0a3f9fa1192/PROGRESS.md
- `src/toolsmith/bench/split.py`: https://github.com/kayne-lee/toolsmith/blob/9953b915efc7fb96404acb996450c0a3f9fa1192/src/toolsmith/bench/split.py
- `src/toolsmith/telemetry/records.py`: https://github.com/kayne-lee/toolsmith/blob/9953b915efc7fb96404acb996450c0a3f9fa1192/src/toolsmith/telemetry/records.py
- `src/toolsmith/reference/repo.py`: https://github.com/kayne-lee/toolsmith/blob/9953b915efc7fb96404acb996450c0a3f9fa1192/src/toolsmith/reference/repo.py
- `src/toolsmith/reference/server.py`: https://github.com/kayne-lee/toolsmith/blob/9953b915efc7fb96404acb996450c0a3f9fa1192/src/toolsmith/reference/server.py
- `.claude/agents/mcp-conformance.md`: https://github.com/kayne-lee/toolsmith/blob/9953b915efc7fb96404acb996450c0a3f9fa1192/.claude/agents/mcp-conformance.md
- `.claude/skills/next-milestone/SKILL.md`: https://github.com/kayne-lee/toolsmith/blob/9953b915efc7fb96404acb996450c0a3f9fa1192/.claude/skills/next-milestone/SKILL.md

### Pull requests (all merged)

PRs explain why milestone issue numbers skip #8–#10:

- PR #8 — "Reframe plan around a server-agnostic optimizer" (`plan/proxy-optimizer`), merged 2026-11-24T22:30:37Z: https://github.com/kayne-lee/toolsmith/pull/8
- PR #9 — "Move the frontend to milestone 2 and grow it with each milestone" (`plan/frontend-early`), merged 2026-11-27T23:02:09Z: https://github.com/kayne-lee/toolsmith/pull/9
- PR #10 — "Milestone 1: reference target server" (`milestone-1-reference-server`), merged 2026-11-27T23:31:14Z: https://github.com/kayne-lee/toolsmith/pull/10

### GitHub issues mapped to milestones (read carefully — numbers are non-sequential)

Issues #2–#7 were originally Milestones 2–7, then retitled to Milestones 3–8 after
the plan was renumbered. Milestone 2 ("Frontend foundation") was filed later as
**issue #11** because PRs had taken numbers #8, #9, and #10.

Issues index: https://github.com/kayne-lee/toolsmith/issues
Milestone labels: https://github.com/kayne-lee/toolsmith/labels (`milestone-1` … `milestone-8`; label URLs are `https://github.com/kayne-lee/toolsmith/labels/milestone-<n>`).

| Milestone | Title | Issue number & URL | Label | State at inspection |
|---|---|---|---|---|
| 1 | Reference target server | **#1** — https://github.com/kayne-lee/toolsmith/issues/1 | `milestone-1` | **CLOSED** (`stateReason: COMPLETED`, closed 2026-11-27T23:31:15Z via PR #10) |
| 2 | Frontend foundation | **#11** — https://github.com/kayne-lee/toolsmith/issues/11 | `milestone-2` | OPEN |
| 3 | Benchmark harness | **#2** — https://github.com/kayne-lee/toolsmith/issues/2 | `milestone-3` | OPEN |
| 4 | Proxy and telemetry | **#3** — https://github.com/kayne-lee/toolsmith/issues/3 | `milestone-4` | OPEN |
| 5 | Description rewriting | **#4** — https://github.com/kayne-lee/toolsmith/issues/4 | `milestone-5` | OPEN |
| 6 | Schema tightening | **#5** — https://github.com/kayne-lee/toolsmith/issues/5 | `milestone-6` | OPEN |
| 7 | Macro synthesis | **#6** — https://github.com/kayne-lee/toolsmith/issues/6 | `milestone-7` | OPEN |
| 8 | Results | **#7** — https://github.com/kayne-lee/toolsmith/issues/7 | `milestone-8` | OPEN |

Issue bodies contain condensed milestone specs plus the same "Done when"
criteria as `PLAN.md` (preserved in §9 below). None had discussion comments.
Issue #4 also states explicitly: "Record rejections too, with the number that
caused them; the rejections are half the finding."

---

## 2. Core premise: why a benchmark must exist before the optimizer

`toolsmith` was an **optimizer and benchmark for MCP tool surfaces**: it rewrote
any MCP server's tool descriptions and input schemas from usage data and measured
whether that made the server better for an agent.

Its founding argument (`README.md`, `PROGRESS.md`):

- **"'Self-improving' is a phrase that usually means nothing."** Something
  changes, the output looks different, and nobody can say whether it improved.
- To make that failure impossible:
  1. **The benchmark is built before the optimizer.** Every claim is a
     before-and-after, so the thing that produces the "before" must exist first.
  2. **Results are reported only on tasks never used for optimization**
     (development vs. held-out split, enforced in code, not by discipline).
  3. **Every proposed change is kept only if it survives measurement** on the
     development split. Unbenchmarked rewrites are changes, not improvements.
- **Headline number:** tool-selection accuracy on the **held-out** task set,
  before vs. after optimization. If that number does not move, the project's
  finding is that this approach does not work — and that gets reported as a
  result. A large development-vs-held-out gap (overfitting) is likewise a finding
  to publish, not bury.
- `PROGRESS.md` rule: **"A number without its split is not a result."** Benchmark
  numbers must be recorded with their split labelled every time they change.
- **The product is the optimizer and benchmark, not the server.** Both must work
  against *any* MCP server — including third-party servers the authors neither
  wrote nor can edit. The Milestone 1 codebase-intelligence server is only a
  **reference target** (a controlled test subject with deliberately ambiguous
  tools).

---

## 3. Proxy architecture and hard boundaries

- **MCP proxy** sits between the MCP client (agent) and the target MCP server:
  - Launches or connects to the target server (benchmark harness launches a
    target given its launch command, connects as an MCP client, reads `tools/list`).
  - Re-exposes the target's tools and **forwards every call unchanged** to the
    target (transparent passthrough is an explicit acceptance criterion: proxy
    must be shown to pass calls through without changing results).
  - **Records telemetry** on every call at the proxy (not inside the server), so
    telemetry works for third-party targets.
  - **Override layer in the proxy:** per-tool description overrides, input-schema
    overrides, and composite ("macro") tools are served by the proxy laid over
    the target's original `tools/list` definitions. Output of the optimizer is
    *always* a set of proxy overrides — **never an edit to the target server**.
  - Telemetry is stored alongside the run record of the benchmark run that
    produced it, under `runs/`.
- **Reference target isolation:**
  - Optimizer, proxy, and benchmark reach the reference target **only over the
    MCP protocol**, never importing its code.
  - Enforced by an AST-walking test (`test_optimizer_side_never_imports_the_reference_target`
    in `tests/test_reference_server.py`): no `.py` file under `src/toolsmith`
    outside `reference/` may import `toolsmith.reference`, with one allowed
    exception — `cli.py`, which launches it (and imports `serve` lazily inside
    the `reference` subcommand branch so future optimizer commands never load it).
- **Hard rule — NO executable tool code generation:** the system deliberately
  **does not generate or register executable tool code**. A server that writes
  new code for itself and then runs it is arbitrary code generation plus
  execution inside the component the agent is trusting ("a security problem, not
  a feature"). Only **descriptions, schemas, and compositions (fixed call
  sequences) of existing tool implementations** are modified or added. This rule
  survived all three plan amendments and also applies to macro synthesis.

---

## 4. The reference target: codebase-intelligence MCP server

Implemented in `src/toolsmith/reference/` on `origin/main` and
`milestone-1-reference-server` (not present on local `main` or the two `plan/*` tips):

- `src/toolsmith/reference/repo.py` (~419 lines): `Repo` frozen/slots dataclass
  (`root: Path`) and `RepoError(ValueError)`. Plain Python, no MCP imports, all
  operations shell out to `git` via `subprocess.run(["git", "-c", "core.quotepath=off", ...])`
  with `check=False`. Path safety: `_resolve` refuses paths outside `repo.root`
  (`Path.is_relative_to` check) and missing paths (unless `must_exist=False` for
  `search_commits` path filter). `_limited` raises `RepoError` if `max_results < 1`
  and returns `{key: items[:max_results], "truncated": len(items) > max_results}`.
- `src/toolsmith/reference/server.py` (~117 lines): thin MCP layer over `Repo`.
  Uses **MCP Python SDK 2.x** (`mcp>=2.3,<3`, `from mcp.server.mcpserver import MCPServer`,
  formerly `FastMCP`; `ToolError` from `mcp.server.mcpserver.exceptions`).
  `MCPServer(name="toolsmith-reference", version=__version__, instructions=f"Codebase tools for the Git repository at {repo.root.name}.")`.
  Served over **stdio** via `server.run("stdio")` / `toolsmith reference --repo PATH`
  (`--repo` defaults to `"."`). Needs only a Git repository — no `ANTHROPIC_API_KEY`
  required to serve the tools.
- **Error propagation:** MCP 2.x SDK hides exception text for anything other than
  `ToolError`. `_reporting_errors` wraps every handler and converts `RepoError`
  to `ToolError(str(exc))` so the model sees *why* a call failed (to recover) and
  telemetry can classify the failure.

### First-draft descriptions (the intentional "before")

Kept in a single `DESCRIPTIONS` dict in `server.py` — deliberately terse, naive,
and overlapping so a strong starting surface cannot hide the optimizer's effect:

| Tool | Exact `DESCRIPTIONS` string | Parameters (defaults) — loose schema on purpose | Implementation & return shape |
|---|---|---|---|
| `search_code` | `"Search the code."` | `query: str`, `path: str \| None = None`, `language: str \| None = None`, `regex: bool = False`, `case_sensitive: bool = False`, `max_results: int = 50` | `git grep -n -I --untracked --no-color` with `-E` if `regex` else `-F`, `-i` unless `case_sensitive`; optional path and language glob pathspecs. `language` filter supports 9 keys in `LANGUAGE_EXTENSIONS`: `python` (`.py`, `.pyi`), `javascript` (`.js`, `.jsx`, `.mjs`, `.cjs`), `typescript` (`.ts`, `.tsx`), `go` (`.go`), `rust` (`.rs`), `java` (`.java`), `markdown` (`.md`), `yaml` (`.yml`, `.yaml`), `toml` (`.toml`). Returns `{"matches": [{"path", "line", "text"}], "truncated": bool}`. Raises `RepoError` on empty query or unsupported language. |
| `read_file` | `"Read a file."` | `path: str`, `start_line: int \| None = None`, `end_line: int \| None = None` | Reads file lines (1-based inclusive); `start` defaults to 1, `end` clamps to `len(lines)`. Returns `{"path", "start_line", "end_line", "total_lines", "content"}`. Rejects non-files, out-of-repo paths (`../outside.txt`, `/etc/passwd`), and ranges outside `1..total_lines` (allows `end == start - 1` for empty slice). |
| `find_symbol` | `"Find a symbol."` | `name: str`, `language: str \| None = None` | Requires identifier matching `^[A-Za-z_$][A-Za-z0-9_$]*$` (so `"Engine()"` fails with `not an identifier`). Narrows with `git grep -n -I -w -F --untracked`, then filters lines in Python `re` using per-language definition regexes (git's regex dialect varies by build — `\s` and `\b` silently matched nothing). Definition patterns exist for **6** languages: `python` (`def`, `async def`, `class`, assignments `NAME =`), `javascript` (`function`, `class`, `const/let/var`), `typescript` (JS patterns plus `interface`, `type`, `enum`), `go` (`func` incl. methods, `type`), `rust` (`fn`, `struct`, `enum`, `trait`, `type`), `java` (`class`, `interface`, `enum` with optional modifiers). Returns `{"name": name, "definitions": [{"path", "line", "text", "language"}]}`. |
| `find_references` | `"Find references."` | `name: str`, `path: str \| None = None`, `max_results: int = 100` | Same identifier check; `git grep -n -I -w -F --untracked` for whole-word matches, then **excludes lines that `find_symbol(name)` classified as definitions** (note: calls `self.find_symbol(name)` without passing `language`, and ignores `path` when computing definitions). Returns `{"references": [{"path", "line", "text"}], "truncated": bool}` — can include non-code mentions (e.g. `README.md`). |
| `trace_dependencies` | `"Trace dependencies."` | `path: str`, `direction: str = "imports"`, `depth: int = 1` | **Python import graph only** (AST `ast.Import` / `ast.ImportFrom`, handles relative imports and `src/`-layout packages). `direction` must be `"imports"` or `"imported_by"`; `depth >= 1`; `path` must end with `.py` and be a tracked/non-ignored Python file. Only repo-internal modules are traversed; external top-level packages are reported separately, not followed. Returns `{"path", "direction", "depth", "edges": [{"from", "to", "depth"}], "external": [...]}`. |
| `search_commits` | `"Search commits."` | `query: str \| None = None`, `author: str \| None = None`, `path: str \| None = None`, `since: str \| None = None`, `max_results: int = 20` | `git log --max-count=<max_results+1> --format=%H%x1f%an%x1f%aI%x1f%s%x1e -i` with optional `--grep=<query>`, `--author=<author>`, `--since=<since>`, and `-- <repo-relative path>` (case-insensitive grep). Newest first. Returns `{"commits": [{"sha", "author", "date", "subject"}], "truncated": bool}`. |
| `blame_range` | `"Blame lines."` | `path: str`, `start_line: int`, `end_line: int` | `git blame --porcelain -L <start>,<end> -- <rel>`. Requires `start_line >= 1` and `end_line >= start_line`. Returns `{"path": rel, "lines": [{"sha", "line", "author", "date", "summary", "text"}]}` (ISO-8601 UTC date). |

**Why these 7 tools are ambiguous (the point of the test subject):**

- **Primary confusion cluster — "find where a thing is":** `search_code`,
  `find_symbol`, and `find_references` all look like ways to find a thing. With
  one-line descriptions (`"Search the code."` vs. `"Find a symbol."` vs.
  `"Find references."`), nothing tells the model when to use content grep vs.
  definition lookup vs. usage lookup — or that `find_symbol` excludes uses and
  requires a bare identifier, while `find_references` excludes definitions and
  matches README prose too.
- **Secondary overlaps:**
  - `trace_dependencies` (`imported_by`) overlaps with `find_references` when the
    question is "what depends on / uses this module or file?" (file-level import
    edges vs. identifier-level text matches).
  - `search_commits` (filter by `path` or `query`) vs. `blame_range` (who last
    changed specific lines) overlap for "why/when did this line or file change?"
    questions; `blame_range` gives last-change per line while `search_commits`
    gives history matching message/author/date/path.
  - `search_code` can also find a function name or read context around it,
    overlapping `read_file` once a path is known.

**Intentional schema & description defects left for the optimizer (per `PROGRESS.md` and `.claude/agents/mcp-conformance.md`):**

- One-line descriptions say *what*, never *when to call it* ("call this when..."
  trigger conditions missing).
- `direction` is a free `str` even though only `"imports"` / `"imported_by"` are
  valid (should be an `enum`).
- `since` is a free `str` passed straight to `git log --since` (date format
  unstated/ambiguous).
- Paths are unconstrained strings (`repo-relative` vs. absolute unstated, though
  `_resolve` resolves relative to `root` and forbids escaping it).
- `language` is a free `str` with a hidden fixed vocabulary (`language.lower()`
  looked up in `LANGUAGE_EXTENSIONS` for `search_code`; only the 6 pattern keys
  allowed for `find_symbol` — mismatch between `markdown`/`yaml`/`toml` working in
  `search_code` but raising `unsupported language` in `find_symbol`!).
- Numeric bounds are not expressed in schema: `max_results` must be `>= 1`,
  `depth` must be `>= 1`, line numbers `>= 1` (unbounded integers in schema).
- **No parameter has a `description`.**
- `trace_dependencies` was originally described in early README drafts as an
  "import and call graph"; Milestone 1 narrowed it to **imports only** (call graph
  deemed too large a job; import graph already creates overlap with
  `find_references`). `README.md` on M1 branches was updated to say "Import graph
  traversal, either direction (Python)".

**Testing of the reference server:**

- `tests/conftest.py` builds a session-scoped fixture Git repo with 3 commits by
  `Ada <ada@example.invalid>` (dates `2025-01-01`, `2025-03-01`, `2025-04-01`,
  global/system git config disabled): `pkg/__init__.py`, `pkg/core.py` (`Engine`,
  `run`, `LIMIT = 10`, imports `json`), `pkg/cli.py` (imports `pkg.core.Engine`
  and `.util`, defines `main`), `pkg/util.py` (`helper` changed from `return 1` to
  `return 2`), `web/app.ts` (`export function render`), `README.md`, plus a
  committed `.gitignore` ignoring `ignored/secret.py` (which contains
  `class Engine:` and must never appear in search results).
- `tests/test_reference_repo.py` tests `Repo` directly for exact behavior
  (case sensitivity, regex, truncation, `.gitignore` respect, path traversal
  refusal, range clamping, definitions excluding uses, references excluding
  definitions, imports vs. `imported_by`, external `json` at depth 2, commit
  filters, blame porcelain fields).
- `tests/test_reference_server.py` tests in-process MCP client calls (7 tools
  listed with exact `DESCRIPTIONS`, `input_schema["type"] == "object"`, `ToolError`
  text reaches model) and runs `python -m toolsmith.cli reference --repo <repo>`
  as a **stdio subprocess** against the `toolsmith` repository itself, calling
  all 7 tools and asserting cross-tool consistency (e.g. `find_symbol("Split")`
  line matches `read_file` content line `class Split`).

---

## 5. Benchmark task split and contamination prevention (`bench/split.py`)

File: `src/toolsmith/bench/split.py` — **implemented and tested** (`tests/test_split.py`, 5 tests). This is the strongest piece of finished benchmark code.

### Types and logic

```python
class Split(Enum):
    DEVELOPMENT = "development"
    HELD_OUT = "held_out"

class HeldOutAccessError(RuntimeError):
    """Raised when held-out tasks are requested without declaring intent."""

@dataclass(frozen=True, slots=True)
class Task:
    task_id: str
    request: str
    expected_tools: tuple[str, ...]

    @property
    def split(self) -> Split:
        digest = hashlib.sha256(self.task_id.encode()).digest()
        return Split.HELD_OUT if digest[0] % 4 == 0 else Split.DEVELOPMENT

def select(tasks: list[Task], split: Split, *, publishing: bool = False) -> list[Task]:
    if split is Split.HELD_OUT and not publishing:
        raise HeldOutAccessError(...)
    return [task for task in tasks if task.split is split]
```

Key properties and rationale (from module docstring and docstrings):

1. **The split is derived, not stored.** `Task.split` is a computed property from
   `sha256(task_id)`. Because it hashes **only `task_id`** (not `request` or
   `expected_tools`), editing a task's wording or expected tools cannot move it
   between splits, and a new task's split is never a choice anyone makes by hand.
   Deterministic across runs and machines (no PRNG seed state to track; the
   "seed" is effectively fixed by `hashlib.sha256` on `task_id` — there is no
   configurable seed parameter).
2. **Actual ratio vs. prose:** code assigns `HELD_OUT` when the first byte of the
   SHA-256 digest is divisible by 4 (`digest[0] % 4 == 0`), i.e. an **expected
   25% held-out / 75% development** split (each task independently with p=0.25,
   not an exact-count partition). Note: `README.md` prose loosely says "split
   into a development half and a held-out half"; the code is authoritative and
   implements 25% expected held-out.
3. **Access guard at the call site:** `select(..., Split.HELD_OUT)` raises
   `HeldOutAccessError` ("Held-out tasks are for published results only.
   Optimization and iteration use Split.DEVELOPMENT. If you are generating the
   numbers for docs/results.md, pass publishing=True.") unless the caller
   explicitly passes keyword-only `publishing=True`.
   - Docstring is explicit: **"This is not security — it is a speed bump placed
     exactly where the mistake would otherwise be silent."**
   - Rationale: discipline is not sufficient protection — three sessions from now
     nobody will remember which split a convenience function was reading.
4. **Task shape:** `Task` in code carries `task_id`, `request` (natural-language
   request), and `expected_tools: tuple[str, ...]` (ordered tool names).
   `PLAN.md` M3 and issue #2 describe a task as "a natural-language request plus
   the tool call sequence that correctly serves it", and task suites **belong to
   a target server** (the reference target's suite is the first one; third-party
   targets bring their own suite in M8).
5. **Additional contamination guards outside `split.py`:**
   - UI guard (M8): the frontend's **held-out results view** is populated only
     from the published run; before publishing, the frontend shows **no held-out
     number anywhere**, matching the guard in code.
   - Record guard: every run record in `runs/` must record `split` alongside its
     scores so development numbers cannot be mislabelled as held-out.

---

## 6. Telemetry record schema and failure taxonomy (`telemetry/records.py`)

File: `src/toolsmith/telemetry/records.py` — **schema implemented**; logging inside
a proxy and aggregation queries are **not** implemented (planned for M4).

### `Outcome(Enum)` — the failure taxonomy

| Enum member | Value | `is_failure` | Points at which fix (from module docstring) |
|---|---|---|---|
| `Outcome.SUCCESS` | `"success"` | `False` (`is_failure` is `self is not Outcome.SUCCESS`) | — |
| `Outcome.WRONG_TOOL` | `"wrong_tool"` | `True` | Description overclaims or a rival's underclaims → **description rewriting** |
| `Outcome.MALFORMED_ARGS` | `"malformed_args"` | `True` | Schema is too permissive → **schema tightening** |
| `Outcome.BAD_ARGS` | `"bad_args"` | `True` | Parameter description is ambiguous ("right tool with wrong arguments") → parameter/description clarification |
| `Outcome.EMPTY_RESULT` | `"empty_result"` | `True` | Right call, wrong expectation set by the description ("right call with an empty result") |
| `Outcome.ERROR` | `"error"` | `True` | Present in enum for non-success errors (M4 also specifies logging an `error class`); not given its own docstring mapping |

Docstring rationale: *"The call failed" is not actionable; each of these failure
modes points at a different fix.* Collapsing them to a boolean `failed` discards
the exact signal the optimizer reads.

### `CallRecord` (`@dataclass(frozen=True, slots=True)`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `tool_name` | `str` | required | Tool that was invoked |
| `arguments` | `dict[str, Any]` | required | Arguments passed |
| `outcome` | `Outcome` | required | Taxonomy classification |
| `chain_id` | `str` | required | Identifier of the task/trajectory call chain — required for macro synthesis |
| `chain_position` | `int` | required | 0-based position within the chain (validated `>= 0`) |
| `latency_ms` | `float` | required | Call latency in milliseconds |
| `timestamp` | `datetime` | `datetime.now(UTC)` (via `field(default_factory=...)`) | UTC timestamp |
| `error_detail` | `str \| None` | `None` | Failure reason/error text |
| `task_id` | `str \| None` | `None` | Optional link back to benchmark `Task.task_id` |

Invariants enforced in `__post_init__`:

- `chain_position < 0` raises `ValueError("chain_position must be non-negative")`.
- `outcome is Outcome.SUCCESS and error_detail is not None` raises
  `ValueError("a successful call cannot carry an error detail")`.

`chain_id` and `chain_position` exist specifically so a recurring call sequence
(e.g. `find_symbol` → `read_file` → `find_references`) is detectable: a call must
know which sequence it belonged to and where in that sequence it sat.

### Planned M4 telemetry additions (not yet coded)

- Proxy log also captures explicit **error class** and forwards calls unchanged.
- **Aggregation queries over the log** and storage of telemetry **with the run
  record** of the benchmark run that produced it.

---

## 7. Benchmark harness, metrics, and `runs/` records (M3 — specified, not built)

Specified in `PLAN.md` M3, issue #2, and `PROGRESS.md` (none of the harness,
scorer, task suite, or `runs/` records exist yet):

- **Harness:** given a target server's launch command, connects as an MCP client,
  reads `tools/list`, and has a model attempt each task using those tools.
  Must run against **any** MCP server, not just the reference target.
- **Scorer — the four benchmark scores** (referred to as "its four scores" in the
  runs view requirement):
  1. **Tool-selection accuracy** (headline metric; compares against
     `expected_tools` / required tool sequence).
  2. **Argument validity** (M6 specifically tracks "argument-validity error rate").
  3. **Chain length** (number of calls per task; also reduced by macro synthesis).
  4. **Token cost** (tokens consumed per task/run; macro synthesis must reduce
     token cost per task; context overhead of descriptions/macros is part of the
     cost story).
  - Related timing signal: `latency_ms` is recorded per call in `CallRecord`
    (telemetry), though `PLAN.md`'s four-score list is selection accuracy,
    argument validity, chain length, and token cost.
- **Run records in `runs/`:** versioned format (defined in M2 because frontend
  and later milestones read/write it). Each run record contains:
  - target server,
  - tool surface version,
  - split (`development` vs `held_out`),
  - per-task results,
  - scores,
  - and (from M4 onward) the telemetry produced by that run.
  - Everything shown in the UI must be reproducible from `runs/` records.
- **Baseline expectation (M3 "Done when"):** baseline recorded against the
  Milestone-1 surface in `PROGRESS.md` and shown in the runs and confusion views.
  **"It should be unimpressive; a strong baseline means the tasks are too easy."**
  If baseline tool-selection accuracy is already high, the task suite is not
  exercising the tool-overlap problem.
- **Model for benchmark & optimization:** `claude-opus-5` with **adaptive thinking**
  (stated in `README.md` Stack section and `.claude/skills/next-milestone/SKILL.md`)
  for both rewriting and benchmark scoring. Needs `ANTHROPIC_API_KEY`.
  - Cost control rule from `SKILL.md`: **cache the stable instruction prefix** —
    the optimizer re-runs the same prompt shape many times per round and that is
    the dominant cost.
- **Statistical rigor note:** `toolsmith` specified before/after comparisons on
  development (for accept/reject) and held-out (for publication), per-strategy
  ablations, and explicit reporting of dev-vs-held-out gaps, but did **not**
  specify a particular statistical significance test or confidence-interval
  method in `PLAN.md` or issues. `pantheon` should add its own explicit
  statistical comparison procedure rather than assuming `toolsmith` defined one.

---

## 8. The three optimizations and the optimization loop

### 1. Description rewriting (Milestone 5)

- **Signal → diagnosis:**
  - A tool **frequently selected for tasks it cannot serve** (`WRONG_TOOL` on that
    tool) has a description that **overclaims**.
  - A tool **passed over for tasks it handles well** (`WRONG_TOOL` on a rival,
    or missing from expected chains) has a description that **underclaims**
    (or omits capabilities/trigger conditions).
- **Loop:**
  1. Propose candidate description rewrites from telemetry failure patterns
     (and parameter descriptions for `BAD_ARGS` ambiguity / missing trigger
     conditions).
  2. **Re-benchmark each candidate on the development split only.**
  3. **Accept only on improvement.** Keep a **version history per description** so
     regressions can be traced.
  4. **Record every rejection and why**, with its diff and development-split
     numbers, in `runs/`. Issue #4 / `SKILL.md`: *"Record rejections too, with
     the number that caused them; the rejections are half the finding."*
  5. Serve accepted descriptions as **proxy overrides**, never edits to the
     target's source.
- Targeted description defects (from `mcp-conformance.md`): boundary-drawing
  between overlapping tools (explicitly saying which request each tool wins on,
  since names alone don't), removing overclaims, stating real capabilities,
  documenting parameter conventions, and adding prescriptive **"call this when..."**
  trigger conditions (noted in `mcp-conformance.md` as measurably improving
  selection).

### 2. Schema tightening (Milestone 6)

- **Signal → diagnosis:** `MALFORMED_ARGS` (schema too permissive) and
  parameter-level failure patterns from telemetry — e.g. free-text where an enum
  belongs (`direction`), ambiguous date format (`since`), path convention
  unclear (`path`), unbounded integer where a bounded range exists
  (`max_results`, `depth`, line numbers).
- **Constraints proposed:** `enum`s, `format`s, `required` fields, and bounded
  ranges (numeric minimums/maximums, etc.), plus parameter descriptions. Goal:
  make the mistake **unrepresentable rather than merely discouraged**.
- **Non-regression guard (critical):** **validate that no previously-valid call
  becomes invalid.** A tightening that breaks working calls is a regression
  **even if accuracy rises**. Must drop argument-validity error rate with **no
  loss in task coverage**.
- **Serving & tracking:** served as schema overrides by the proxy; added to the
  optimization history view as **schema diffs** with before/after numbers.

### 3. Macro synthesis (Milestone 7)

What "macro synthesis" means in `toolsmith` (per `README.md`, `PLAN.md` M7,
issue #6, and `records.py`):

- **What it is:** mining telemetry for **recurring call chains** (sequences of
  calls grouped by `chain_id` and ordered by `chain_position`, e.g.
  `find_symbol` → `read_file` → `find_references` over and over) and proposing a
  **single composite ("macro") tool** for a frequent sequence.
- **How it executes (no code generation):** the macro is **served by the proxy**
  as a **fixed sequence of calls to the target's existing tools**. It is *not*
  newly generated Python code running on the server; the proxy orchestrates the
  existing tools in that fixed sequence and re-exposes the composite as one tool
  definition alongside (or overlaid on) the target's tools.
- **Why it helps:** fewer round trips between model and MCP server, less context
  consumed by intermediate tool responses and repeated schemas, lower token cost
  per task, shorter chains, and fewer decision points where the model can pick
  the wrong tool.
- **The macro tradeoff (explicitly required to be measured honestly):**
  a macro removes round trips **but adds another tool to choose among**.
  Past some number of macros, **tool-selection accuracy drops** because the
  surface gets more crowded. `toolsmith` does **not** assume more macros is
  always better — it requires finding and documenting the inflection point
  where adding macros starts to hurt selection.

### Cross-cutting rules for the loop

- Optimizations never touch the held-out split during iteration. Held-out is
  evaluated only at Milestone 8 (publication, `publishing=True`).
- Every accepted optimization carries a recorded before/after on development.
- **Report regressions in the first sentence.** "`docs/results.md` says so
  plainly. 'This approach did not improve selection accuracy' is a legitimate
  result and a more credible repository than one where everything worked."
- Do per-strategy ablations in M8 (e.g. description rewriting alone vs. schema
  tightening alone vs. macros vs. combined) so gains are attributable.

---

## 9. Roadmap: milestones 1–8, acceptance criteria, and actual progress

Plan structure: "Eight milestones. Each is one issue, one or more commits, and an
entry appended to `PROGRESS.md`." **Every milestone after M1 must work over MCP
and none may import `toolsmith.reference` internals.**

### Actual state summary (per `PROGRESS.md`, code tree, and GitHub issues)

- **Completed: Milestone 1 only** (issue #1 closed as COMPLETED via PR #10 on
  2026-11-27).
  - Built `toolsmith.reference` (`repo.py`, `server.py`, `__init__.py`) and
    `cli.py` with `reference` subcommand.
  - `PROGRESS.md` Done-when check: "met. `tests/test_reference_server.py` launches
    the server over stdio as a subprocess, connects with an MCP client, and calls
    all seven tools against this repository, asserting each result is correct
    (for example, `find_symbol("Split")` returns the line `read_file` shows as
    `class Split`). **34 tests pass; ruff, ruff format, and mypy strict are clean.**"
  - **No benchmark numbers exist yet.** `PROGRESS.md` explicitly: "No benchmark
    numbers yet; the benchmark is milestone 3."
- **Pending: Milestones 2–8** (all OPEN on GitHub: #11, #2, #3, #4, #5, #6, #7).
  - Next up per `PROGRESS.md`: **Milestone 2, frontend foundation** (UI framework
    still unchosen).
  - Empty packages only: `src/toolsmith/optimize/__init__.py` (0 bytes) and
    `bench/__init__.py` / `telemetry/__init__.py` (empty).
  - No `runs/` directory or versioned run-record schema written yet.
  - No task suite, benchmark runner, scorer, proxy, override layer, aggregation
    queries, optimizers, or web UI written yet.
  - `PROGRESS.md` "Blocked: nothing."

### Milestone-by-milestone spec and "Done when"

#### Milestone 1 — Reference target server — ✅ COMPLETED (Issue #1, CLOSED)

- MCP server over the official Python SDK, stdio transport.
- Seven codebase-intelligence tools, working, against a real Git repository.
- Deliberately naive first-draft descriptions and loose schemas — the starting
  point the optimizer must improve on; making it artificially good would hide
  the effect.
- Kept separate from optimizer packages: a test subject that the optimizer must
  not import from.
- **Done when:** *the server connects from an MCP client and all seven tools
  return correct results against this repository.*

#### Milestone 2 — Frontend foundation — ⬜ PENDING (Issue #11, OPEN; label `milestone-2`)

- Local web UI started with `toolsmith ui` (note: `toolsmith ui` subcommand is
  **not** in `cli.py` yet). **Read-only: it changes nothing.**
- The `runs/` record format, **versioned**, since the frontend and every later
  milestone read and write it.
- **Project view:** the milestones from `PLAN.md` with their status, the
  `PROGRESS.md` log, and every benchmark number recorded so far with its split.
- **Tool surface view:** a target's tools as `tools/list` reports them, read over
  MCP: each tool's description and input schema, and how they changed across
  versions once later milestones start changing them.
- UI framework chosen here, and the choice recorded in `PROGRESS.md`.
- **Done when:** *`toolsmith ui` shows the project's current state and the
  reference target's seven tools, read live from the running server.*

#### Milestone 3 — Benchmark harness — ⬜ PENDING (Issue #2, OPEN; label `milestone-3`)

- Runs against any MCP server given its launch command: connects as an MCP
  client, reads `tools/list`, and has a model attempt each task with those tools.
- Task suite: natural-language request plus the tool call sequence that
  correctly serves it. Suites belong to a target server; reference target's
  suite is the first one.
- Development / held-out split, enforced in code rather than by discipline
  (`bench/split.py` already exists and is referenced by issue #2 as already done).
- Scorer: **tool-selection accuracy, argument validity, chain length, token cost**.
- Each run writes a run record to `runs/`: target, tool surface version, split,
  per-task results, and scores.
- Baseline run recorded against the milestone-1 surface.
- **Runs view:** every benchmark run per target and split, with its four scores
  over time.
- **Tool confusion view:** matrix of **the tool each task needed against the tool
  the model picked**. Where overlapping tools show up — **"the main view of the
  project."**
- **Done when:** *the baseline number is recorded in `PROGRESS.md` and shows in
  the runs and confusion views. It should be unimpressive; a strong baseline
  means the tasks are too easy.*

#### Milestone 4 — Proxy and telemetry — ⬜ PENDING (Issue #3, OPEN; label `milestone-4`)

- MCP proxy: launches or connects to a target server, re-exposes its tools, and
  forwards every call unchanged.
- Override layer in the proxy: per-tool description and schema overrides, empty
  for now, filled by milestones 5–6.
- Structured log of every tool call: tool, arguments, outcome, error class,
  latency, position in chain (`CallRecord` in `telemetry/records.py` is the
  existing starting schema, with `Outcome` taxonomy).
- Failure taxonomy: wrong tool selected, malformed arguments, right tool with
  wrong arguments, right call with an empty result.
- Aggregation queries over the log.
- Telemetry stored with the run record of the benchmark run that produced it.
- **Failures view:** failure taxonomy broken down per tool, with example calls.
- **Done when:** *a benchmark run through the proxy, against the reference
  target, produces a telemetry log that identifies which specific tools are
  being misused and how, visible in the failures view — and the proxy is shown
  to pass calls through without changing results.*

#### Milestone 5 — Description rewriting — ⬜ PENDING (Issue #4, OPEN; label `milestone-5`)

- Propose rewrites from telemetry failure patterns.
- Re-benchmark each candidate on the development split.
- Accept only on improvement; record every rejection and why.
- Version history for each description, so a regression can be traced.
- Output is a set of overrides the proxy serves, never an edit to the target.
- Every candidate, accepted or rejected, written to `runs/` with its diff and
  its development-split numbers.
- **Optimization history view:** each proposed rewrite as a diff against the
  original, with before/after numbers and why it was accepted or rejected.
- **Done when:** *development-split accuracy improves, every accepted rewrite
  has a recorded before/after number attached, and both show in the history
  view.* (Issue #4 adds: record rejections with the numbers that caused them.)

#### Milestone 6 — Schema tightening — ⬜ PENDING (Issue #5, OPEN; label `milestone-6`)

- Detect parameter-level failure patterns from telemetry.
- Propose constraints: enums, formats, required fields, bounded ranges.
- Validate that no previously-valid call becomes invalid — a tightening that
  breaks working calls is a regression even if accuracy rises.
- Schema candidates added to the optimization history view as schema diffs.
- **Done when:** *argument-validity error rate drops measurably, with no loss in
  task coverage, and each tightening shows in the history view.*

#### Milestone 7 — Macro synthesis — ⬜ PENDING (Issue #6, OPEN; label `milestone-7`)

- Mine telemetry for recurring call chains.
- Propose composite tools for the frequent ones, served by the proxy as a fixed
  sequence of calls to the target's existing tools.
- Measure the tradeoff honestly: a macro reduces round trips but adds another
  tool to choose among, and past some count that hurts selection accuracy.
- **Macro tradeoff view:** number of macros against selection accuracy and
  chain length, marking the point where more macros start to hurt.
- **Done when:** *chain length and token cost per task both drop, and the point
  where adding macros starts to hurt selection is identified and shown in the
  tradeoff view.*

#### Milestone 8 — Results — ⬜ PENDING (Issue #7, OPEN; label `milestone-8`)

- Full optimization run, then evaluation on the held-out split.
- **A second, third-party MCP server** as a target, with its own task suite, to
  show the optimizer is not tuned to the reference target.
- `docs/results.md`: baseline versus optimized on held-out tasks, per-strategy
  ablations, and an honest account of what did not work.
- **Held-out results view**, populated only from the published run. Before
  publishing, the frontend shows no held-out number anywhere (same guard as the
  split in code).
- README quickstart, including screenshots of the frontend.
- **Done when:** *the held-out number is published with the development number
  beside it, in `docs/results.md` and the frontend. A large gap between them is
  itself the finding and gets reported rather than buried.*

---

## 10. Frontend / inspection design summary

`toolsmith ui` is a **local, read-only web frontend** whose job is making
before-and-after claims inspectable without reading raw logs:

- Reads structured, versioned records under `runs/` (plus `PLAN.md` and
  `PROGRESS.md` for the project view) and changes nothing. The tool surface view
  also reads live `tools/list` from the target over MCP.
- **Grows with every milestone:** built at M2 with 2 views; each subsequent
  milestone is *not done* until its view works and its "Done when" includes it.
- Complete view map:
  - M2: **Project view** (milestones + status, `PROGRESS.md` log, all benchmark
    numbers labelled with split); **Tool surface view** (`tools/list` descriptions
    and input schemas over MCP, version-to-version changes).
  - M3: **Runs view** (runs per target and split, 4 scores over time);
    **Tool confusion view** (needed tool vs. picked tool matrix — the main view).
  - M4: **Failures view** (failure taxonomy per tool with example calls).
  - M5: **Optimization history view** (description diffs vs. original,
    before/after numbers, accepted/rejected + why); extended in **M6** with
    **schema diffs**.
  - M7: **Macro tradeoff view** (number of macros vs. selection accuracy and
    chain length, marking where more macros start to hurt).
  - M8: **Held-out results view** (populated only from the published run; zero
    held-out numbers visible anywhere before publication).
- UI framework was deliberately left undecided until M2 and recorded in
  `PROGRESS.md` — it was never chosen.

---

## 11. Plan evolution history (from `PROGRESS.md` and branch diffs)

`PROGRESS.md` is an append-only log ("Newest entry at the bottom") intended as
cold-start handoff for stateless agent sessions. Its entries in order:

1. **Scaffold** (commit `fed44b5`, 2026-08-05): repo, tooling, CI, `split.py`,
   `records.py`. Decided codebase intelligence for genuine `search_code` /
   `find_symbol` / `find_references` overlap and dogfooding; benchmark before
   optimizer; dev/held-out split enforced in code; deliberately naive first-draft
   descriptions; no executable code generation. At this point the scaffold still
   had empty `server/` and `tools/` packages from an earlier self-modifying-server
   idea, and planned benchmark in milestones 1–2.
2. **Plan amendment: the optimizer is the product** (PR #8, `plan/proxy-optimizer`,
   commit `853dcdc`):
   - Optimizer + benchmark are the product, must work on any MCP server.
   - Codebase-intelligence server becomes the *reference target* (test subject).
   - Optimizations applied via MCP proxy (overrides for descriptions, schemas,
     macros); telemetry recorded in the proxy, not the server.
   - 7-milestone renumbering at this stage: M2 benchmark, M3 proxy & telemetry,
     M4 description rewriting, M5 schema tightening, M6 macro synthesis, M7 results.
   - Third-party MCP server target added to results milestone to prove the
     optimizer is not tuned to the reference target.
   - Reference target code must not be imported by optimizer packages.
3. **Plan amendment: frontend** (still 7 core milestones, frontend inserted as 7,
   results moved to 8 — intermediate state documented in `PROGRESS.md`, superseded
   before becoming a branch tip):
   - `toolsmith ui` read-only over versioned `runs/` records.
   - Tool-confusion matrix named main view; held-out numbers hidden in UI until
     published; UI framework deferred.
4. **Plan amendment: frontend moves to milestone 2** (PR #9, `plan/frontend-early`,
   commit `10e01f4`, merged into local `main` as `370cb9c`):
   - Supersedes putting frontend at milestone 7. Frontend becomes **M2** so
     development can be watched live, not only at the end.
   - M2 foundation: `toolsmith ui`, versioned `runs/` format, project view, tool
     surface view. Later milestones each add their own view and include it in
     "Done when": runs + confusion (3), failures (4), optimization history (5,
     extended in 6), macro tradeoff (7), held-out results (8).
   - Final 8-milestone numbering fixed: M3 benchmark, M4 proxy & telemetry,
     M5 description rewriting, M6 schema tightening, M7 macro synthesis, M8 results.
5. **Milestone 1 — Reference target server** (branch `milestone-1-reference-server`,
   commits `8a1b0d6`, `b7cb150`, `7074ecb`, `80d36b2`, `b55f0f3`; merged to
   `origin/main` via PR #10 merge `87586bf`, then `9953b91` reworded README):
   - Built `toolsmith.reference`, CLI `reference` command, fixture tests, stdio test.
   - Moved to MCP Python SDK 2.x (`MCPServer`, formerly `FastMCP`), pinned
     `mcp>=2.3,<3`. Python `>=3.12`.
   - Removed the empty `server/` and `tools/` scaffold packages from the earlier
     self-modifying design ("The proxy will get its own package").
   - Narrowed `trace_dependencies` from call+import graph to Python import graph.
   - Retitled issues #2–#7 to milestones 3–8; filed frontend foundation as #11.
   - GitHub remote `main` is now `9953b91` (local `main` ref was never updated
     after PR #10 and still points to `370cb9c`).

---

## 12. `.claude/` helpers and repo workflow conventions

Two Claude Code helper files live in every branch (and on `origin/main`):

### `.claude/agents/mcp-conformance.md` (subagent: `mcp-conformance`, model `opus`, tools `Read, Grep, Glob, Bash`)

Run after any change to server, tool definition, or schema. Audits two separate
categories (must be reported separately: protocol violations block the server;
schema-quality findings only degrade it):

- **Protocol conformance checklist:**
  - Tool names unique, stable, matching SDK pattern.
  - Every declared tool has a handler; every handler is declared.
  - Input schemas are valid JSON Schema and every object sets
    `additionalProperties: false`.
  - Errors returned as protocol errors, not raised through the transport.
  - Handlers do not block the event loop — no synchronous I/O in an async path
    (note: `toolsmith`'s M1 `repo.py` handlers are synchronous `def` functions
    calling `subprocess.run`; MCP SDK runs sync tools in a threadpool, but this
    checklist item is worth knowing).
  - Server shuts down cleanly and releases repository handle.
- **Schema & description audit (the exact defect taxonomy the optimizer targets):**
  - **Ambiguity between tools:** for any pair whose descriptions could serve the
    same request, state which request and which tool should win. Explicitly draws
    boundaries in the `search_code` / `find_symbol` / `find_references` cluster.
  - **Overclaiming and underclaiming:** promising unimplemented behavior attracts
    failing calls; omitting real capabilities gets a tool passed over.
  - **Under-specified parameters:** no parameter description; free-text field with
    a small fixed set of valid values; unstated path convention (repo-relative or
    absolute?); unstated date format; bounded range declared as unbounded integer.
  - **Missing trigger conditions:** description says what a tool does, not when
    to call it. Prescriptive *"call this when..."* wording measurably improves
    selection; its absence is a finding.
- **Report format:** location (`file:line`), defect in one sentence, concrete
  failure it causes (a specific request that routes wrong or argument a model
  would malform), and the fix. Do not invent findings to seem useful — a clean
  audit is a real outcome.

### `.claude/skills/next-milestone/SKILL.md` (skill: `next-milestone`)

Session-continuity procedure for stateless agent sessions:

1. Read `PROGRESS.md` bottom-up (at least last 2 entries); find latest benchmark
   numbers and their split.
2. Read `PLAN.md` for the milestone about to be worked; plan is fixed — if scope
   is wrong, propose an amendment rather than silently doing something else.
3. Confirm `git status` clean (read uncommitted diff before touching anything).
4. Write tests alongside code; milestone done only when "Done when" is
   demonstrably met.
5. Run all four checks before committing:
   `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest`
6. Small, focused commits with imperative subjects; **never add `Co-Authored-By`
   trailer or any AI-attribution footer**.
7. Append to `PROGRESS.md` (built, decided & why, benchmark numbers with split,
   blocked, next step).
8. Close the milestone's issue with a comment summarizing the outcome.

Repository-specific rules in `SKILL.md` (all preserved in §§2–8 above):
never touch held-out except to publish; every accepted optimization has a
recorded before/after and rejections are recorded too; report regressions in the
first sentence of `docs/results.md`; never generate/register executable tool
code; watch macro tool-count tradeoff; `claude-opus-5` with adaptive thinking and
cached stable instruction prefix.

---

## 13. Packaging, tooling, and repository layout reference

- **Package:** `toolsmith` version `0.1.0`, MIT license, author Kayne Lee,
  Python `>=3.12`, hatchling build backend (`packages = ["src/toolsmith"]`).
- **Runtime dependencies:** `anthropic>=0.69`, `mcp>=2.3,<3`, `pydantic>=2.10`.
- **Dev extras:** `pytest>=8.3`, `pytest-asyncio>=0.25`, `pytest-cov>=6.0`,
  `ruff>=0.8`, `mypy>=1.13`.
- **Console script:** `toolsmith = "toolsmith.cli:main"`. Currently the only
  subcommand implemented is `reference --repo PATH` (`--repo` default `"."`).
  `toolsmith ui` is planned for M2 only.
- **Tooling config:**
  - Ruff: `line-length = 100`, `target-version = "py312"`, lint select
    `["E", "F", "I", "N", "UP", "B", "SIM", "RUF"]`.
  - Pytest: `testpaths = ["tests"]`, `addopts = "-q"`, `asyncio_mode = "auto"`,
    `asyncio_default_fixture_loop_scope = "function"`.
  - Mypy: `python_version = "3.12"`, `strict = true`, `files = ["src/toolsmith"]`.
- **CI** (`.github/workflows/ci.yml`): GitHub Actions `ubuntu-latest` on push to
  `main` and on pull requests; `astral-sh/setup-uv@v5` with cache, Python 3.12,
  `uv sync --all-extras`, `ruff check .`, `ruff format --check .`, `mypy`,
  `pytest --cov=toolsmith --cov-report=term-missing`.
- **Complete tracked source/test layout on `origin/main` (`9953b91`):**

  ```text
  .claude/agents/mcp-conformance.md
  .claude/skills/next-milestone/SKILL.md
  .github/workflows/ci.yml
  .gitignore
  LICENSE
  PLAN.md
  PROGRESS.md
  README.md
  pyproject.toml
  src/toolsmith/__init__.py
  src/toolsmith/bench/__init__.py
  src/toolsmith/bench/split.py
  src/toolsmith/cli.py
  src/toolsmith/optimize/__init__.py
  src/toolsmith/reference/__init__.py
  src/toolsmith/reference/repo.py
  src/toolsmith/reference/server.py
  src/toolsmith/telemetry/__init__.py
  src/toolsmith/telemetry/records.py
  tests/conftest.py
  tests/test_reference_repo.py
  tests/test_reference_server.py
  tests/test_split.py
  ```

  (`uv.lock` existed in the local working tree as an untracked file generated by
  `uv sync`; it is not committed on any branch.)

---

## 14. Ideas most relevant to `pantheon`

`pantheon` asks whether agent context additions (skills, MCP servers/tools,
memory, etc.) help agents or just cost tokens. `toolsmith` contributes:

1. **Proxy-level surface manipulation without touching the target server** —
   a clean way to A/B test tool descriptions, schemas, and tool count/macros as
   *context treatments* while keeping the underlying environment identical.
2. **Hard programmatic separation between optimization (development) and
   reporting (held-out)** — hash-derived `Split` from stable `task_id` plus an
   explicit `publishing=True` call-site gate, plus hiding held-out metrics in
   dashboards until publication.
3. **Diagnostic failure taxonomy over binary pass/fail** — separating
   `WRONG_TOOL`, `MALFORMED_ARGS`, `BAD_ARGS`, and `EMPTY_RESULT` explains *why*
   a context addition failed and which intervention (description, schema, or
   prompt expectation) could plausibly fix it.
4. **Context-cost vs. capability tradeoff made measurable** — token cost, chain
   length, round trips, and tool-count crowding (macro synthesis inflection point
   where adding more tools hurts selection accuracy) directly parallel
   `pantheon`'s "help agents or just eat offerings?" question.
5. **Baseline sanity rule and honest negative reporting** — an unimpressive
   baseline proves the task suite actually exercises the difficulty being
   tested; regressions and null results reported first, rejections kept with
   numbers, dev-vs-held-out overfitting gap published side by side.
6. **Generalization check on a second, independent target/suite** — never claim
   an intervention works in general from results on one self-designed server.

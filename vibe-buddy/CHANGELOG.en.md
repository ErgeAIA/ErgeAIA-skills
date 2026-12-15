# vibe-buddy Changelog

> [中文版](CHANGELOG.md) · Records user-visible changes only. Design rationale lives in the README; generation rules live in `references/`.

---

## v1.16.0 (2026-12-15)

### Changed

- **Upgraded `vibe-req` into a coding-focused requirement pre-compiler with on-demand EARS (`references/ears-clarify.md`, `SKILL.md`, `README.md`, `README.en.md`, `references/trigger-test-set.md`)**:
  - Made the **four elevation questions** (hidden engineer edge cases / rawest source of truth / concrete measurement & evidence / external objective verification) run silently inside the model—forbidding long upfront analysis walls—and directly emit a minimal, ready-to-execute coding instruction (`Goal` / `Current Context` / `Expected Result` / `Important Constraints` / `Acceptance`, all optional as needed, with `≤3` high-impact items under `待确认`).
  - Established **Executor Freedom** boundaries: Question 3 constrains evidence gathering, baselines, and acceptance gates without dictating component splits, state management, or implementation paths; EARS five-pattern output remains available as an on-demand mode when explicitly requested.
  - Aligned cross-skill boundary wording, removing coupling to archived external skill names and out-of-scope generic prompt slimming.

## v1.15.0 (2026-12-12)

### Added

- `scripts/vibe_find.py --context [--json] [--no-git]`: read-only project collaboration probe (zero writes, works on uninitialized projects) returning target type, init state (A–E), `AGENTS.md` schema version, P10 threshold hits, index status, peripheral gaps, and 1–3 routing recommendations; wired into `vibe-init` Step 1 (with fallback contract), `SKILL.md` ambiguous-intent routing, `command-policy.md`, `find-archive.md`, and `check-artifacts.md`, backed by 6 `ContextProbeTest` unit tests.
- Three-tier drift routing in `references/check-artifacts.md` anchored on `AGENTS.md` schema 2 (`[真相漂移]` truth drift / `[阈值漂移]` threshold drift / `[格式漂移]` format drift): separates code-outgrowing-docs from P10 volume/index overflow and template metadata mismatch while keeping `vibe-check` strictly read-only.

### Fixed

- **Resolved sentence-contract self-contradiction and post-refactor drift**: relaxed §0 rule 3 in `references/agents-md-generator.md` to accept `IMPORTANT:` / `YOU MUST` / `禁止` or numbered imperative rule lines (≤55 chars) so §5/§9 templates pass their own gate; removed stale Step-3 delegation wording in §4b and updated `assets/docs/init-report.md` step types; replaced dangling "this skill does not edit" in `assets/docs/decision-log.md` with "AI does not edit".

### Changed

- **Refined generated `AGENTS.md` sections and process template headers** (`references/agents-md-generator.md`, `references/init-agents-md.md`, `assets/docs/*.md`):
  - Replaced `<!-- mode: ... -->` in generated `AGENTS.md` headers with schema anchor `<!-- vibe-buddy:agents-schema 2 -->` (`mode` now lives only in `agents-changelog.md` and `init-report.md`).
  - Added the 200KB byte gate and `agents-changelog`/`init-report` thresholds to `Conventions`, loosened repo-doc ownership wording from hardcoded skill names, added an optional `docs/agents/archive/INDEX.md` conditional pointer to `References`, and trimmed `Self-Maintenance` from 5 PR-bound rules to 3 workflow-agnostic rules.
  - Deduplicated YAML `description` vs body `>` headers across all 5 `assets/docs/*.md` templates and added the 200KB byte gate plus index-rebuild guidance.
- **Refactored `vibe-init` into a narrow 7-step core and decoupled peripheral actions** (`SKILL.md`, `references/init-agents-md.md`, `references/init-env-checks.md`, `references/workflow-protocol.md`, `references/command-policy.md`): by default creates only `AGENTS.md`, `docs/agents/`, and `docs/handoff/`; repository hygiene delegation (`.gitignore` / `CHANGELOG.md` / `README.md`) and `git init` / `codegraph init` are now probe-only by default (recorded under "Optional Follow-ups") and execute only on explicit request, without blocking core initialization completion.
- **Added missing-prerequisite Resume Gate**: instead of a blanket hard STOP when `AGENTS.md` / `docs/agents/` is missing, write workflows (`vibe-sync` / `vibe-handoff` / `vibe-distill` / `vibe-wrap`) pause once to confirm running narrow `vibe-init` and resume in the same turn; `vibe-audit` also offers a zero-write conversational review option; read-only archive commands (`vibe-check` / `vibe-find`) keep the hard STOP.

## v1.14.1 (2026-12-11)

### Fixed

- Resolved 11 cross-file contract drifts: added `vibe_find.py --map` / `--limit` and `vibe-release` read-only Git whitelist entries in `command-policy.md`; aligned read-only command wording in `release-checklist.md` and `audit-project.md`; unified superseded wording across `SKILL.md`, `init-agents-md.md`, and `sync-progress.md`; completed the five-state `relocate` format across `agents-changelog.md`, `init-report.md`, and `init-agents-md.md`; fixed step numbering in `distill-experience.md`, `sync-progress.md`, and `check-artifacts.md` plus a punctuation typo in `debug-log.md`.

### Changed

- Slimmed `SKILL.md` by removing summary tables already owned by `references/*.md`, reducing size from 187 lines / 27.2 KB to 107 lines / 11.68 KB with a dual gate (`≤120` lines and `≤12 KB`); all 10 trigger routes and core invariants remain intact.
- Converged the target-project `AGENTS.md` template in `references/agents-md-generator.md` §5 (synced with `init-agents-md.md`): trimmed `Permissions` from 13 to 7 lines and merged `Conventions` from 10 to 5 rows, eliminating N6 duplication in favor of goal-oriented minimal invariants.

## v1.14.0 (2026-12-11)

### Added

- `vibe_find.py --map` provides a bounded, read-only session document map from the existing shard index: current-status head, shard summaries, `open` / `needs-review` attention items, index drift, and lookup entry point. It adds no index and does not change archive thresholds, 200KB splitting, or active-file trimming.

## v1.13.1 (2026-12-02)

### Fixed

- `vibe_find.py --kind shard` was rejected by argparse (choices only covered entry types), so the shard layer could not be queried by kind. It now lists shards with `coverage` / `id_range` / `n_entries` / `bytes`.
- `--status superseded` returned zero hits for partial supersession, making users think no relation existed. Added `--superseded` (has a superseded-by pointer, including partial) and `--supersedes` (declares superseding others); both text and JSON output now carry the relation in both directions.
- Shard sizes in the index were recorded as raw on-disk bytes. The same content checked out as LF or CRLF (git `autocrlf`) therefore had different byte counts, and the same commit reported "index drift" in one worktree but not the other. Sizes are now measured **after LF normalization**, making them reproducible across checkouts; a regression test locks the behavior in.
- `--needs-review` treated every legacy decision without a `状态` field as pending, manufacturing 77 phantom debts. It now follows the append-only default — **not superseded means active (`active`)** — and only lists entries whose title or `决策` section explicitly says pending, or whose status is partial supersession; the `--triage` bucketing flag is removed.

### Changed

- Retrieval output now includes a supersede relation line and JSON fields, so querying `DEC-032` no longer relies on reading the `note` text to infer who replaced it; the contract in `find-archive` / `workflow-protocol` / `command-policy` / `trigger-test-set` is synced to "pending means explicitly pending".

## v1.13.0 (2026-12-02)

### Added

- Tenth trigger `vibe-find`: **read-only retrieval** over archived entries. Look up by ID, topic, status, area, or date range; every hit returns ID + date + status + a locating anchor. No rewriting, no status adjudication, no file writes.
- `scripts/vibe_find.py`: generated index plus retrieval (`--build` / `--check` / search), zero third-party dependencies, with 25 unit tests (`scripts/tests/test_vibe_find.py`).
- Archive index layer: `docs/agents/archive/index.jsonl` (machine-readable) and `INDEX.md` (human-readable), both script-generated; shard entries carry `coverage` (date range), `id_range` (ID range), `n_entries`, `bytes`.
- Status layer `docs/agents/archive/status.jsonl`: manually recorded supersede relations, explicit evidence only.
- Decision and bug templates gained a `状态` field (decisions also get `取代`), so new entries are inherently adjudicable.

### Fixed

- Archive paths are no longer hard-coded to `docs/agents/`: the target project's `AGENTS.md` decides (`docs/agents/` or `docs/.ai/`); archives go under `archive/` in the same root.
- Routing and hard rules now expose an explicit "archive / shard" entry: archive before writing past a threshold and report counts in the final reply — previously archiving was hidden inside the sync contract.
- Sharding now requires an **index**: `archive/INDEX.md` records ID ranges / date ranges and counts; active files carry a back-pointer. DEC/BUG entries are retrievable by range; sharding without an index is incomplete. The index is now **script-generated** and must not be hand-edited (hand edits are reported as drift by `--check`).
- Sharding handles legacy files: `vibe-check` C8 offers a "shard" fix, and `vibe-sync` can shard without a new write — fixing "new feature only handles new writes, old files never get processed".
- P10 thresholds gained a **byte constraint** (≤200KB per archive file): previously only line counts were checked, so `progress-2026-10.md` at 281KB still passed.
- C6 gained a "known duplicate exemption": historical duplicate IDs (e.g. two `DEC-022`) are compliant when disambiguated by "ID + title" — **history is not rewritten** and no false problem is reported.
- C8 widened to two criteria: over-threshold **and** index retrievable.

### Changed

- Supersede relations live **only in the index layer**; history is not rewritten. Supersession is **never inferred from recency** — when only a sub-clause is voided the status stays `needs-review` with the scope noted, so still-valid parts are not misflagged.

## v1.12.0 (2026-11-27)

### Added

- Ninth trigger `vibe-req`: EARS requirement clarification. Its core is the "four elevation questions" — what a top professional would do that you did not ask, the rawest material, the concrete methods and tools, and what besides you or the model would prove the result right. Deeper, not bigger. EARS' five sentence patterns are only the output form; empty categories are omitted.
- `vibe-audit` gained changeset mode and `mode=security`; `vibe-check` (read-only archive checkup); `vibe-release` (release governance contract).

### Changed

- All workflows now share `references/workflow-protocol.md`; `SKILL.md` shrank from 196 to 184 lines.
- Archive boundaries for process documents (300 lines progress, 200 decisions, etc.): archive before writing past the limit; numbering stays unique across active and archived entries.
- Git allowlist expanded to per-file forensics; bare `diff`, `log -p`, and `show` are forbidden; limits are 30 files / 400 lines / 80 KB.

### Fixed

- Templates no longer reference skill-internal paths (target projects do not have those files); the security checklist now states "no stack critique".

---

## v1.11.0 (2026-11-27)

### Added

- `references/workflow-protocol.md`: shared workflow protocol (trigger order, fact sources, write ownership, reason codes, archive thresholds, three task tiers); six references point to it.
- `references/audit-checklist.md` (10 code smells + 12 security checks), `references/release-checklist.md` (six release gates), `references/check-artifacts.md` (10 read-only checkup items).
- Seventh trigger `vibe-check`; eighth `vibe-release`; `vibe-audit` gained changeset mode and `mode=security`.
- Archive boundaries for eight process artifacts; numbering stays unique across archives.
- `vibe-sync` execution ledger (`produced` / `skipped` / `level` machine-readable line).

### Changed

- `SKILL.md` 196 → 185 lines; redaction, five-state disposition, and reason codes each consolidated to one source; `project-overview.md` upgraded to an architecture baseline with four sections.
- Git allowlist expanded to per-file forensics; bare `diff` / `log -p` / `show` forbidden.

### Fixed

- Templates no longer reference skill-internal paths; corrected a section reference in `check-artifacts.md`; unified trigger counts in the README.

---

## v1.10.0 (2026-11-16)

### Changed

- `description` reduced to two parts (job + use-when); triggers corrected against the self-test set; boundaries moved to Non-Goals.

---

## v1.9.0 (2026-11-15)

### Added

- `vibe-wrap` (finish): after one self-review, run sync → distill → handoff in sequence; skipped artifacts carry reason codes.
- Distillation deduplication moved to `experience/.distill-index.json` (by commit SHA); `changelog.md` became a one-line-per-round human ledger.

### Changed

- Semantic checks (noise rules N1–N6, measured line counts) downgraded from gates to review hints.
- Environment handling deduplicated: empty Git output and zero-commit states are now explained only in `command-policy.md`.

---

## v1.8.0 (2026-10-10)

### Added

- Initialization gained repository hygiene checks: detect `.gitignore` / `CHANGELOG.md` / `README.md`, delegate to git-manager / changelog-manager / shuxu by ownership, then verify.

---

## v1.7.0 (2026-10-06)

### Changed

- Initialization state machine A–E refined; half-initialized projects only get missing documents, never a rewrite.

---

## v1.6.1 (2026-09-27)

### Fixed

- "Latest handoff" rule for multiple files on the same date: parse the date from the filename, then compare frontmatter `updated`.

---

## v1.6.0 (2026-09-27)

### Added

- `vibe-init`: creates `AGENTS.md` and the full `docs/agents/` set, including controlled CLAUDE → AGENTS migration with a safe-delete gate.
- `vibe-audit`: read-only review of development projects (code quality / architecture / stack), every finding bound to `path:line`; Skill projects go to skill-workshop.
- `vibe-handoff`: self-contained handoff documents covering only the four kinds of information not available elsewhere.
- `vibe-distill`: extracts reusable experience by domain (five required elements, three levels).

### Changed

- "Take over" is no longer a trigger: reading project archives and restating status is an `AGENTS.md` obligation, not a skill entry point.
- Terminal commands moved to an allowlist: no commands by default; only Git detection / init and codegraph detection / index creation.

---

## v1.5.1 (2026-09-26)

### Fixed

- Decision and bug numbering: read the maximum number and add one, zero-padded to three digits.

---

## v1.5.0 (2026-09-25)

### Added

- `vibe-sync`: writes progress, decisions, and debugging records; fills the `AGENTS.md` fact tables when needed.
- Objective fact sources for process documents: read-only Git > latest handoff > existing process documents > session context; conflicts resolve to the objective source.

---

## v1.4.1 (2026-09-24)

### Fixed

- Resolved the contradiction between contract and fact areas: the `AGENTS.md` contract area is written only by init; the fact area is filled by sync.

---

## v1.4.0 (2026-09-24)

### Added

- `references/command-policy.md`: single source of truth for the terminal allowlist, with allowed subsets per trigger.

---

## v1.3.0 (2026-09-24)

### Added

- YAML frontmatter for all process documents (`title` / `type` / `project` / `updated` / `description`), with `updated` synced on every edit.
- `docs/agents/init-report.md`: append-only initialization report.

### Changed

- Templates externalized to `assets/docs/` to eliminate drift between templates and specifications.

---

## v1.2.0 (2026-09-13)

### Added

- `vibe-init` Git check (read-only detection, init if absent) and codegraph integration (index only when installed and missing).

---

## v1.1.0 (2026-09-13)

### Added

- Experience tiers in `vibe-distill` (🔴 red line / 🟡 preference / 🟢 parameter) and dual ledgers (`changelog.md` + `.distill-index.json`).

---

## v1.0.0 (2026-09-10)

### Added

- First release: `vibe-init` + `vibe-sync`, establishing `AGENTS.md` as the single contract source and `docs/agents/` as the process archive area.

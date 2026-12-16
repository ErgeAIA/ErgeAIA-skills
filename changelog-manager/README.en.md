# changelog-manager

<p align="center">
  <img src="assets/banner.svg" alt="changelog-manager" width="100%">
</p>

**v2.3.0** · A project changelog maintenance assistant following [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and [SemVer](https://semver.org/spec/v2.0.0.html) — **single-language by default, bilingual on demand**.

## Core Features

- **Single-language default, adaptive bilingual**: Maintains `CHANGELOG.md` only for standard/private repos without forcing extra files; automatically syncs `CHANGELOG.en.md` and verifies structural isomorphism when a bilingual file already exists, is requested, or is enabled via `+lang bilingual`
- **Read-only Git extraction & idempotent generation**: Filters commit noise via read-only `git log`, rewrites into human-readable entries, and deduplicates before writing — never runs `commit`, `tag`, or `push`
- **Incremental logging & release archival**: `+add` appends to `[Unreleased]`; `+release` suggests a SemVer bump and archives the release
- **Compliance checking**: `+check` audits format, ISO dates, category-heading language (Chinese headings in `CHANGELOG.md`, English in `CHANGELOG.en.md`), compare links, and bilingual parity

## How to Use

Ordered along the **usage timeline** (initialize & language mode → log & extract entries → compliance check → release archival):

| Capability / Scenario | One-line Approach | Example Prompt |
| --- | --- | --- |
| Initialize CHANGELOG | `+init` creates single-language `CHANGELOG.md` (or bilingual if requested) | `+init my-project` or `+init my-project (bilingual)` |
| Switch language / mode | `+lang` switches `zh`/`en` or `single`/`bilingual` | `+lang bilingual` or `+lang en` |
| Add an entry to Unreleased | `+add` classifies and appends (syncs both files in bilingual mode) | `+add Added user login support` |
| Generate from Git history | `+generate` extracts read-only, deduplicates, previews before write | `+generate v1.0.0..v1.1.0` |
| Check compliance | `+check` audits format, dates, heading language & bilingual parity | `+check` |
| Release & archive Unreleased | `+release` suggests SemVer, fills date & compare links | `+release 1.2.0` |
| Boundary: Git ops or dev logs | Out of scope | `Create a git tag and push it` (belongs to `git-manager`) |

## Shortcuts

| Command | Description |
| --- | --- |
| `+init` | Initialize a clean `[Unreleased]` skeleton (single-language by default; bilingual on request) |
| `+lang` | Switch primary language (`zh`/`en`) or mode (`single`/`bilingual`) |
| `+add` | Classify and append a change entry to `[Unreleased]` |
| `+generate` | Read-only `git log` extraction with idempotent preview and confirmation |
| `+check` | Read-only compliance check (includes bilingual structural parity when applicable) |
| `+release` | Confirm version, archive `[Unreleased]`, and update bottom links |

## Optional Sidecar (`.changelog-manager.json`)

Not created by default for single-language `+init`; created on demand when enabling bilingual mode or custom options:

```json
{ "bilingual": true, "primaryLang": "zh", "keepIssueLinks": false, "tagPrefix": "v", "keepMarkers": false }
```

## Project Structure

```text
changelog-manager/
├── SKILL.md                      # AI runtime entry (routing + hard rules)
├── CHANGELOG.md                  # Skill version history
├── README.md                     # Chinese documentation
├── README.en.md                  # English documentation
├── assets/
│   ├── banner.json
│   └── banner.svg
└── references/
    ├── workflows.md              # 6-command workflows, adaptive language & fallbacks
    ├── rules.md                  # Classification boundaries, Git extraction & bilingual SSOT
    ├── templates.md              # Minimal skeletons & core output contracts
    └── trigger-test-set.md       # Trigger regression test set
```

## Related Specifications

- [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
- [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
- [Conventional Commits](https://www.conventionalcommits.org/)

## License

MIT

[切换到中文](README.md)

# ErgeAIA-skills

A collection of production-grade Agent Skills following the official [Agent Skills Specification](https://agentskills.io/) — organized by real-world workflows across AI coding collaboration, skill engineering & local model evaluation, and UI/vector graphics.

## Skills by Scenario

> **Invocation note**: Core everyday collaboration skills (`vibe-buddy`, `git-manager`, `changelog-manager`) auto-trigger on intent or shorthand commands; heavy evaluation and single-purpose visual/utility skills set `disable-model-invocation: true` so they consume zero context until explicitly invoked via `/skill-name`.

### 1. AI Coding & Project Collaboration

Core toolchain for daily AI-assisted development, persistent project context, Git safety rails, and documentation.

| Skill | One-liner | Usage example | Version |
|-------|-----------|---------------|---------|
| [vibe-buddy](vibe-buddy/) | Project-side collaboration management for AI-assisted coding: AGENTS.md contract, progress / handoff / experience, read-only audit (full / changeset / security), archive checkup and retrieval, coding requirement compilation (on-demand EARS), release contract | `vibe-init` | v1.16.0 |
| [git-manager](git-manager/) | Git workflow safety rail: branches, commits, merges, and `.gitignore` by convention; dangerous ops require explicit confirmation | `commit these changes as a conventional commit` | v1.3.4 |
| [changelog-manager](changelog-manager/) | Keep a Changelog maintenance (single-language default, adaptive bilingual), read-only git extraction & release archival | `+add Added user login` | v2.3.0 |
| [shuxu](shuxu/) | Shuxu: write / refine a README for your code project (Chinese by default, optional English fork) — only facts traceable to manifests and source; every command labeled verified or not | `write a README for this project / polish my README` | v1.2.1 |

### 2. Agent Skill Engineering & Local Model Evaluation

Specialized workbenches for building/auditing Agent Skills, benchmarking local LLMs offline, and wiring reverse-engineering MCP tools.

| Skill | One-liner | Usage example | Version |
|-------|-----------|---------------|---------|
| [skill-workshop](skill-workshop/) | Full-lifecycle workbench for Agent Skills: create, review, optimize, refactor, validate, package | `Optimize this skill and give me Before/After` | v2.9.1 |
| [local-model-eval](local-model-eval/) | Local model evaluation: hardware-fit gate (can it run) + four-dimension capability eval (math / instruction following / hallucination / tool use), programmatic scoring fully offline with drill-down reports | `eval my Qwen2.5-14B Q4_K_M across the four dimensions` | v1.0.3 |
| [rea-pilot](rea-pilot/) | REA onboarding pilot: install and connect REA to your own agent, pre-install checkup, plan-first setup, three-question verification, reverse-engineering routing, hardening advice | `install REA and prove it is actually connected` | v1.2.1 |

### 3. UI Color, Iconography & Vector Graphics

Visual utilities for palette readability audits, verifiable badge icon selection, and bitmap-to-SVG tracing.

| Skill | One-liner | Usage example | Version |
|-------|-----------|---------------|---------|
| [shese](shese/) | Shese: audit and optimize an existing palette for a declared reading context, or generate a new named theme from a style intent/story with a live scene preview page | `is this dark theme tiring to read at night? / build a quiet low-chroma dark editor palette` | v1.2.2 |
| [tuyi](tuyi/) | Tuyi: pick verifiable icons for badges and status slots (primary, fallback, and rejection reasons), audit an entire badge system, and render interactive state-machine demos | `pick a badge icon for "local plugin" — it marks source, not status` | v1.2.1 |
| [raster-to-svg](raster-to-svg/) | Trace a bitmap into an editable SVG — per-contour engine choice between lines and curves, holes kept, fidelity scored by a real renderer | `trace this glyph PNG into an SVG, keep the corners sharp, and give me the vertex coordinates` | v0.1.1 |

### 4. Personal Learning & Fun Utilities

Lightweight personal reflection and playful comment-retort helpers (non-production utilities, optional).

| Skill | One-liner | Usage example | Version |
|-------|-----------|---------------|---------|
| [moxian](moxian/) | Surface the gaps you thought you understood but never internalized — save them as sticky cognition cards | `moxian: show what I did not really get` | v0.3.1 |
| [zuiti](zuiti/) | Civil comeback generator (for fun): sharp, profanity-free retorts targeting logical flaws (6 styles, 1 each by default; 3 when a style is specified) | `zuiti: reply to this comment for me` | v0.5.0 |

## Getting Started

### Install Skills

```bash
# Install all skills from this repository
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills

# List available skills in the repository
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --list

# Install a specific skill (e.g., vibe-buddy)
npx skills add https://github.com/ErgeAIA/ErgeAIA-skills --skill vibe-buddy
```

## Author

<table>
<tr>
<td align="center" valign="middle" width="220">
<img src="https://github.com/ErgeAIA.png" width="100" style="border-radius: 50%"><br>
<b>ErgeAIA / 宝藏二哥AIA</b><br>
<sub>Keep tinkering, never stop</sub>
</td>
<td valign="middle" style="padding-left: 18px;">

**About me**: Indie developer / full-stack engineer / ComfyUI enthusiast / Vibe Coding practitioner<br>
**Stack**: Tauri · Rust · React · Python · Claude · ZCode · Workbuddy<br>
**Philosophy**: Sharing without barriers — no gatekeeping, no tricks, no holding back

**Links**:
📺 [Bilibili](https://space.bilibili.com/67221461) · [Zhihu](https://www.zhihu.com/people/meli55a/posts) · WeChat Official Account (ErgeAIA)<br>
🐙 [GitHub](https://github.com/ErgeAIA) · [Gitee](https://gitee.com/ErgeAIA)<br>
📦 Featured projects: [ErgeMD](https://github.com/ErgeAIA/ErgeMD) · [ErgeHash](https://github.com/ErgeAIA/ErgeHash) · [catapult-cn](https://github.com/ErgeAIA/catapult-cn)

</td>
</tr>
</table>

---

<div align="center">

If ErgeAIA-skills helped you, a Star would be much appreciated!

</div>

## License

MIT License - see [LICENSE](LICENSE) for details.

## Acknowledgments

This project's skill-review methodology was originally inspired by [base44/skills](https://github.com/base44/skills) (`spec.md`), which has since been consolidated into `skill-workshop`. We sincerely appreciate the open-source contributions of the original authors.

## Related

- [Agent Skills Specification](https://agentskills.io/)
- [ErgeAIA Organization](https://github.com/ErgeAIA)

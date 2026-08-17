# nexus-skills

Curated Nexus skills registry — installable workflows for the Nexus terminal coding agent.

Each directory is a skill containing a `SKILL.md` (with `name:`/`description:` frontmatter)
plus any scripts, templates, or dependency manifests the skill needs.

## Install

Nexus agents discover these skills through the built-in `search_skill()` tool, which reads
`index.json`. To install a skill manually:

1. Fetch the skill body: `https://raw.githubusercontent.com/bevren/nexus-skills/main/<skill>/SKILL.md`
2. Create it as a personal skill: `manage_skill(name=..., description=..., body=...)`

## Registry

`index.json` lists every available skill with its name and description. Keep it in sync
when adding or editing skills.

## Local development

- `node_modules/`, `__pycache__/`, and other generated artifacts are excluded from this repo.
- Private runtime state (auth sessions, API keys, logs) must never be committed — see each
  skill's own guidance. The `wweb-mcp/runtime/` directory is deliberately excluded.

## Contents

- **code-review** — review code changes for bugs, style issues, and improvements
- **docx** — create, read, edit, and manipulate Word documents (.docx/.dotx)
- **github** — GitHub CLI for issues, PRs, CI/check logs, comments, reviews, releases
- **pdf-reader** — read and extract text from PDF files
- **pptx** — create, read, edit, and manipulate PowerPoint presentations (.pptx/.potx)
- **skill-creator** — guide for creating effective Nexus skills
- **wweb-mcp** — install/run/pair the WhatsApp Web MCP server
- **xlsx** — create, read, edit, and fix spreadsheet files (.xlsx/.xlsm/.csv/.tsv)

## Security

Never commit API keys, auth sessions, QR codes, or logs. If a skill holds private runtime
state, exclude it with `.gitignore` (as done for `wweb-mcp/runtime/`).

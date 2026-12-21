# For AI agents

`qna` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `qna`

Before asking any person a question (a client, a colleague, a stakeholder, the owner), look up what is already known so nothing is asked twice; and keep the project’s Q&A ledger (one file per question, with status and answers). Use whenever you are about to draft questions for someone (an interview, a questionnaire, “questions for X”, an email or message that asks, an issue that asks, a call agenda, a “what we need from you” list), on “ask the client”, “check if we already asked”, “has X already answered”, “repeat check”, “don’t ask twice”, and when recording answers or extracting questions from a message, a meeting or an ADR.

```bash
gh skill install thorwhalen/qna qna --agent claude-code
```

Source: [`qna/data/skills/qna`](https://github.com/thorwhalen/qna/tree/HEAD/qna/data/skills/qna) (bundled with the pip package).

The bundled skills are also on disk after `pip install qna`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/qna/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`qna.md`](https://thorwhalen.github.io/qna/qna.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/qna/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)

# agent-harness

A collection of personal agent skills. [Microsoft APM](https://microsoft.github.io/apm/) manages project dependencies and versions.

## Start a project

In the project you want to configure, install the setup skill with APM.

```sh
apm install serjor/agent-harness --skill harness-init
```

If APM cannot detect your agent, add `--target codex` or your preferred target.
Ask your agent to **“Use harness-init to configure this project.”**
Reload the agent if it has not discovered the new skill yet.

Choose **project**, **my environment**, or **both**.
Project setup selects shared skills, MCP servers and team targets. Personal setup selects your local harnesses, models and resource limits.
The agent uses APM to install them and verify the lockfile.
If you select `change` or `bug-sweep`, it also offers to configure their workflows.
Ask for a preview to see the proposed changes before installation.

To test unpublished changes, replace `serjor/agent-harness` with the path to your local clone.

## Restore a project

Commit **both** `apm.yml` and `apm.lock.yaml` in the consumer repository.
After cloning or switching branches, run this command in the project.

```sh
apm install --frozen
```

A frozen install stops if the manifest or lockfile is missing or inconsistent. Restore the missing file from Git.
For a new hand-written manifest, review the dependencies and run `apm lock` once.

## Switch agents or onboard a contributor

For a personal switch, ask the agent to “Use harness-init to configure only my environment for Claude Code.”
If Claude cannot see the setup skill yet, run these commands first in a Git checkout with Codex as the team target.

```sh
apm targets add --local claude
apm install --frozen --target codex,claude
```

With APM 1.0.1, include personal targets explicitly on frozen restores.
Use your actual team and personal targets. The shared manifest and lockfile stay unchanged.
Personal targets receive skills. APM configures MCP servers only for team targets.

If the team wants Claude Code to receive MCP configuration too, make a shared change instead.

```sh
apm targets add claude
apm install
apm install --frozen
```

Review and commit the shared changes. See [APM targets](https://microsoft.github.io/apm/reference/cli/targets/).

## Add or update dependencies

Use APM directly for your own or third-party skills and MCP servers. Choose only the examples you need.

```sh
apm install anthropics/skills --skill frontend-design
apm install --mcp io.github.github/github-mcp-server --transport http
```

To select a specific Git revision on first install, use `owner/repo#COMMIT`.
For a registry MCP server, use `--mcp-version VERSION` when available.
A lockfile cannot freeze the software running behind a remote endpoint.

Run `apm update` only when you want new versions. Review and commit the manifest and lockfile changes.
Use `apm audit --ci` to check the installation. See the [APM install reference](https://microsoft.github.io/apm/reference/cli/install/).

## Skills

| Skill | Use it to |
| --- | --- |
| [bug-sweep](skills/bug-sweep/SKILL.md) | Triage bugs, verify fixes, and track unfinished work. |
| [change](skills/change/SKILL.md) | Implement and verify one change. |
| [harness-init](skills/harness-init/SKILL.md) | Select skills and MCP servers, then configure project workflows. |
| [prd-plan](skills/prd-plan/SKILL.md) | Prepare an HTML implementation plan. |
| [route-work-efficiently](skills/route-work-efficiently/SKILL.md) | Split large tasks and limit context use. |
| [simple-english](skills/simple-english/SKILL.md) | Write technical documentation in English. |
| [teach](skills/teach/SKILL.md) | Learn through guided exercises. |

Each skill works independently. None requires a specific language, issue tracker, or agent.
For agents without skill discovery, provide the Markdown instructions and the settings reference together.

### Optional workflow settings

Ask your agent to “Use harness-init to inspect this project and create agent-harness.yml.”
For a preview, add “Show the proposed configuration without writing it.”

The agent checks project instructions, local tasks, CI workflows, and branch conventions.
It writes only settings it can support with evidence. Run it again to add missing settings and flag conflicts.
It preserves your existing values and comments. It does not run project commands during discovery.

`change` and `bug-sweep` read the same optional `agent-harness.yml` in the **consumer project root**.
The agent reads this file as instructions. APM handles installation only.
For `bug-sweep`, the agent can suggest labels from GitHub with Python 3 and an authenticated GitHub CLI. You can also enter labels manually.

For manual setup, copy the [annotated settings](skills/change/references/agent-harness.example.yml) from any of the three skills’ `references/` folder, or start with a few overrides.

```yaml
version: 1
project:
  read_first: [CONTRIBUTING.md]
  tracker: "Repository issues"
checks:
  change: "make check"
  quick: "make test BASE={base}"
  full: "make ci"
delivery:
  base: main
  mode: review
sweep:
  priority: [prio:alta, prio:media, prio:baja]
  exclusive: ["tablet emulator"]
```

Replace the example commands and paths with those your project uses.
Commit the settings with your project. Keep credentials out of the file.

By default, `change` prepares one review. `bug-sweep` prepares individual reviews into a dated integration branch, then one combined review.
Use `delivery.mode: local` for workspace edits only.
The agent still needs permission for external actions. It reports pending steps when tools or permissions are missing.

Try these requests with the corresponding skill.

- **bug-sweep** — “Work through the attached bug list. Fix what you can locally and leave the tracker unchanged.”
- **change** — “Make the export preserve empty columns. Verify the result with a sample file.”

APM 1.0.1 uses `.agents/skills/` for Codex and `.claude/skills/` for Claude Code.
If the project already specifies its targets, omit `--target codex`.

### Personal settings

Keep `agent-harness.local.yml` at the project root and out of Git.
Project setup adds `/agent-harness.local.yml` to `.gitignore`. Personal setup can use Git's local exclude file instead.
See the [personal settings template](skills/harness-init/references/agent-harness.local.example.yml).

Explicit instructions take precedence over personal settings, then shared settings, then defaults.
Legacy shared role settings remain valid. Override individual keys without copying the whole configuration.
Changing a harness clears an inherited model unless you also specify that model.

### Choose a harness and model by role

During setup, `harness-init` checks which harnesses and models the current environment offers.
It lists worker options separately from options for the active session.
Choose whether to keep existing settings, use one supported pair across roles, or customize individual roles.
For example, “Use option 2 for triage and findings. Keep the rest.”

If the environment has no model catalog, you can inherit its defaults or supply IDs manually.
For unattended setup, request a noninteractive run. This preserves existing choices and leaves unspecified roles unset.

To configure roles manually, add `execution` to `agent-harness.local.yml`. Replace the illustrative IDs with values your runner supports.

```yaml
version: 1
sweep:
  delegate: true
  workers: 2
  pause_window_pct: 50
  stop_week_pct: 85
  stop_context_pct: 40
execution:
  triage: {harness: "runner-a", model: "fast-model"}
  fix: {harness: "runner-b", model: "coding-model"}
  integration: {model: "review-model"}
```

This example assigns the initial read-only sweep and the repairs to different runners.
Integration uses the coordinator's harness. You can also configure `coordinator`, `findings`, and `change` for standalone work.
Omit a role to keep the current harness and its normal model selection.

The active agent must support the requested dispatch or handoff. APM installs the instructions only.
If the agent cannot honor an explicit selection, it pauses that role and reports the limitation.
`harness-init` records only explicit role preferences.

## Prompts

The separate [prompts package](prompts/apm.yml) contains
[handoff](prompts/.apm/prompts/handoff.prompt.md). It summarizes unfinished work for the next agent.

Install it with `apm install serjor/agent-harness/prompts --target copilot` for Copilot.

## Add resources

- **Skills** — Create `skills/<name>/SKILL.md` with a YAML header that contains `name` and `description`. Keep supporting files in the same folder.
- **Prompts** — Add `prompts/.apm/prompts/<name>.prompt.md` with a description in the YAML header.
- **Reference material** — Put notes in [info/](info/) and standalone examples or configuration files in [files/](files/). These stay in the repository.

Use kebab-case for names. Add a link to each new skill or prompt in this catalog.

## Attribution

Add one line per item to [ATTRIBUTIONS.md](ATTRIBUTIONS.md), so all external sources are easy to audit:

```markdown
- skills/foo/ — "Foo Skill" by Author Name — https://example.com/foo — MIT — imported 2026-08-21
```

If an item is only inspired by another work (not a copy), write this instead:

```markdown
- skills/foo/ — "Foo Skill" inspired by Author Name — https://example.com/foo — MIT — reworked 2026-08-21
```

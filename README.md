# Codex Scope Check

A Codex plugin for work that should continue until the requested outcome is verified or a concrete blocker needs attention. It asks the agent to follow the original request, account for later corrections, and review departures for scope creep.

## Install

Requires Codex with command hooks enabled, a POSIX shell, and Python 3 on PATH. From the Codex CLI:

```sh
codex plugin marketplace add nielslindor/codex-scope-check
codex plugin add codex-scope-check@codex-scope-check
codex features enable hooks
```

Open `/hooks`, inspect **Load turn instructions** and **Review completion and scope**, and trust the individual handlers. Start a fresh chat. Check trust again after updating. If you already have equivalent user-level hooks, running both can duplicate context or continuation requests.

## What runs

**On a user prompt**, the plugin reads `AGENTS.md` from the active Codex home (`$CODEX_HOME` or `~/.codex`) and includes its text in that turn’s model context. If the file is missing, it sends only the plugin guidance. Keep secrets out of instructions sent to a model. This hook reads that specific file; Codex manages its usual project and override instructions separately.

The agent is asked to dispatch independent tasks in parallel when delegating. The host controls available subagent slots. Installation does not change concurrency or model settings.

**At Stop**, the plugin checks the final message for a completion record. For example:

```text
Outcome: complete
Evidence: The installer exited successfully and the installed command reported the requested version.
Drift: none
```

For a blocked task, use `Outcome: blocked` and give both `Remaining:` and `Blocker:` on separate lines. A missing outcome, an incomplete record, or a completion claim with outstanding work triggers a continuation. The model compares its actual result with the request and any existing checklist. It may cross off a verified item when editing that checklist is in scope.

**When the agent reports drift**, the hook requests a separate review pass. It asks a read-only native reviewer to compare actual changes with authorized scope using the [Anti-Slop Engineering change-contract and scope-creep criteria](https://github.com/imMamdouhaboammar/anti-slop-engineering). Record the departure under `Drift:`, its `Reason:` and `Basis:`, and the reviewer’s `Scope verdict:` and `Scope evidence:`. Completion requires an `in scope` verdict for every reported departure. When verification or authorization is missing, a blocked result can use `unverified` or `out of scope` with the remaining work and blocker. The plugin runs locally and does not require an external review service.

## Cost and limits

Instructions consume input tokens each turn. A rejected stop causes another model pass. A drift review can use subagent tokens. Repeated incomplete records can keep a turn running until interrupted. The plain-text completion format also affects exact-output tasks. The hook checks the record’s structure. The agent and reviewer assess the evidence; an inaccurate `Drift: none` declaration can escape review.

## Verify or remove

Run `python3 -m unittest discover -s tests` to exercise the configured hook commands with synthetic inputs. Remove the plugin and its marketplace with:

```sh
codex plugin remove codex-scope-check@codex-scope-check
codex plugin marketplace remove codex-scope-check
```

[Codex hooks documentation](https://developers.openai.com/codex/hooks)

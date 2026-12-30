# AlterEgo project instructions

This repository is the fork at https://github.com/hellsy55/AlterEgo of https://github.com/DennisRas/AlterEgo. Treat these instructions as the routing and safety rules for its maintenance workflows.

- Before reading whole code files, locate relevant files and symbols with `rg --files` and `rg -n`; read relevant sections first and expand as needed, without skipping required workflow steps or reviews.
- Do not pin models or reasoning effort in this repository. The main agent and its subagents must respect the session/task selections and inherit them when supported by Codex.

## Language and commits

- Speak to the user in Portuguese, including explanations, options, and completion reports. Write everything saved to files or GitHub in English, including code comments, documentation, Git-generated messages, commits, pull requests, and tags.
- Commit subjects are one English imperative line covering every distinct change concisely. Use `Module (type): change` with a space before `(`. Choose a meaningful module or area and type such as `fix`, `feature`, `docs`, or `chore`.
- Group changes of the same module and type under one prefix with `; ` between changes. Keep different types for one module adjacent. Separate different module/type groups with `. ` and omit the final period. Examples: `CDM (fix): guard secret spellID values. Raid Tools (feature): disable Convert to Party above 5 members` and `CDM (feature): add cooldown filters; add spell grouping. Raid Tools (fix): correct group count`.
- Every new fork commit, including merges, must use a single English subject with no body, trailers, or upstream PR/commit identifiers. Release versions are allowed. Run the [commit summary checkpoint](.agents/references/commit-summary.md) before commit and publication.
- Use only the user's identity in commits. Add no automatic AI signatures or generated-by lines.
- Before **every** commit, inspect the staged file list and remove unrelated files from the index. Show the user the staged file list, a concise staged stat, and the **complete staged diff**. Wait for explicit approval immediately before `git commit`; earlier approval to make a change does not replace it. The same checkpoint applies to merge and library commits.
- For every commit path, including manual maintenance, setup, PR application, library updates and merges, follow the [staged validation checkpoint](scripts/VALIDATION.md#staged-commit-checkpoint) after final staging and before presenting the approval request. Require a passing receipt and verify it after approval immediately before committing. Any change to the index, base, branch or merge parents requires fresh validation, review and approval. Commit the approved index as-is, without path arguments or automatic staging.
- Never commit local test, scratch, diagnostic, temporary, or other development-only artifacts unless explicitly requested.

## Branch and workflow invariants

- `new-features` is the development, library-check, PR-implementation, and installation branch. Its committed `Libs/` makes the GitHub ZIP installable. Never ignore or remove its committed `Libs/`.
- `new-features` is the intended GitHub default branch. `main` is the upstream mirror and carries no fork-specific commits. Sync `main` and `new-features` independently from `upstream/main`; never merge them into each other. Return to `new-features` after syncing `main`.
- Stop at a real merge conflict. Explain each side's practical effect and interaction, offer incoming/local/combine/abort, recommend exactly one based on the actual conflict, and wait for the user's choice. Show marked conflict code only when requested. Read the conflict reference only when needed.
- Physical WoW installation is local Windows only; on Cloud/Linux, report it as a local step and offer no install option. Never install without the install-menu choice. Selecting the install option is the confirmation; do not ask again. Installation uses a fresh GitHub ZIP of `new-features`, never the working tree, and runs in the current session without a separate window.
- The remote ZIP requirement never authorizes publishing an unapproved local commit or merge. A locally created commit must pass the staged-list, staged-stat, complete-staged-diff, and explicit-approval checkpoint before commit; pre-existing unpublished history requires review and explicit publication approval before push.
- Never apply an upstream PR before explaining what is gained, lost, and unchanged and receiving the user's explicit choice.

## Command routing

Resolve or reuse the workflow context once through [.agents/references/maintenance-runtime.md](.agents/references/maintenance-runtime.md). Child skills reuse the root, environment, runtime and checked capabilities. Load environment adapters only for the resolved environment and needed capability. On Cloud/Linux, if required SVN is missing, follow [.agents/references/cloud-environment.md](.agents/references/cloud-environment.md) for rootless setup; do not load that bootstrap for routine local Windows work.

Match commands case-insensitively and accept close variants, including "update alterego" and "atualizar o addon". Users do not need to name skills.

- `update`, `atualizar`, `update AlterEgo`, `atualizar AlterEgo`: read [.agents/skills/alterego-update/SKILL.md](.agents/skills/alterego-update/SKILL.md). Classify the pending upstream library range during independent branch sync, then offer the install menu on local Windows. Do not load the library skill, run its checker, ask about libraries, or mention libraries unless the user explicitly requests a check or the exact incoming upstream range touches `Libs/` or recognized library metadata.
- `update com libs`, `update and check libs`, and unambiguous equivalents: run the normal update and the explicit library check.
- `check libs`, `verificar libs`: read [.agents/skills/alterego-libs/SKILL.md](.agents/skills/alterego-libs/SKILL.md). Run only the library version check; do not sync or install.
- `implement PR <upstream URL>`, `implementar PR <upstream URL>`, or a request to apply, port, or evaluate an upstream PR: read [.agents/skills/alterego-implement-pr/SKILL.md](.agents/skills/alterego-implement-pr/SKILL.md). Inspect compact PR metadata and changed paths first. Run the library check only on explicit request or after a PR library-change choice, then analyze the PR and stop for the implementation choice.
- When the install stage is reached or installation is requested directly, read [.agents/skills/alterego-install/SKILL.md](.agents/skills/alterego-install/SKILL.md).

Keep routine work in the primary agent without subagents: Git status, clean sync, already-current results, script execution, library checks with no pending updates, authorized installation, simple diffs or stats, and small clear PRs. Do not parallelize sequential work by default. Subagents consume additional tokens, so do not delegate when the primary agent is sufficient. Automatically request exactly one project-scoped `deep_reviewer` only when an independent read-only review can materially improve an important decision: a nontrivial merge conflict, large or ambiguous PR, possible loss of local customizations, change across several modules, difficult regression, or genuinely uncertain library impact. The reviewer only advises; it never replaces the user's conflict, library, PR, installation, or commit decisions. Preserve the staged file list, staged stat, complete staged diff, and explicit approval immediately before every commit.

After every task, proactively report its verified result in Portuguese. If a choice or failure remains, say the overall task is pending. For update-related work, summarize the upstream result on each branch, any conflict and its resolution, and whether installation ran and succeeded. Include library status and action only when a library trigger occurred.

## Commit ZIP summary

Apply this contract to every eligible commit ZIP produced locally or in Cloud,
including Upstream Testing and PR Sandbox Testing when their existing rules
allow commit delivery. Keep all existing eligibility, cumulative scope, branch,
naming, exclusion, deletion, schema, and protection rules. Installer-only ZIPs
omit `commit_summary`.

Before packaging, freeze one cumulative English commit summary for the full net
batch against its original base, with branch-specific text when needed. Use a
nonempty single line with no leading or trailing whitespace or control, format,
surrogate, or line/paragraph separator characters. Store exactly that text as
the top-level `commit_summary` string in the UTF-8 JSON EOCD comment and reuse
the same string verbatim in the response. Add no archive entry for it.

With `BuildProtectedAddonZip.py`, pass the frozen text through
`--commit-summary`. When composing the manifest in Cloud, set the same field
before serializing the protected manifest. Measure the full serialized comment in
UTF-8 bytes before writing. If it exceeds 65,535 bytes, withhold the artifact
and reconcile the batch within the existing delivery rules. Keep all required
protections and the full summary for the delivered scope.

Reopen the final ZIP and require exact string equality between the decoded
`commit_summary` and the text to be shown. Complete the existing archive
verification, then compute the final size, SHA-256, and any delivery receipt
from those bytes before publishing. If the user edits the summary, regenerate
the corresponding commit ZIP with the revised text and the same batch, branch,
base, name, payload, deletions, and protection metadata. Recheck equality and
archive integrity, recalculate the final hashes and receipts, and deliver the
corrected ZIP with the revised summary and fresh verification evidence.

## Token Savings Reporting

- At the start of each Codex Cloud session, verify RTK availability and version at the first point allowed by the workflow. After mandatory identification and preflight checkpoints, and any applicable workflow menu, capture a baseline for each task using the installed version's supported `rtk gain` format before eligible work begins, when available and compatible with task restrictions. Use only telemetry formats, options, and schemas supported by the installed RTK version. Do not assume that unsupported flags or telemetry fields exist. Normal local RTK tracking operations, including creation or updates of its tracking database outside the checkout, are permitted when compatible with task restrictions. Do not interpret repository preservation requirements alone as a prohibition of normal RTK tracking. Explicit user restrictions on writes remain binding. Do not create a tracking database solely to report savings for a read-only task.
- Default to an explicit RTK prefix for every supported command whose filtered output preserves the required information. Use it for the first genuinely eligible exploratory command after the applicable checkpoints and throughout the workflow, including exploratory searches, directory listings, symbol navigation, and noncritical inspections. Consult RTK help when support is unclear. Do not assume native commands are intercepted.
- Confirm the current `AGENTS.md` after preparing an updated checkout and at relevant stage or branch transitions. If the applicable instructions have changed, reread them before continuing. Reapply the RTK policy after checkpoints, context resumptions, checkout preparation, and branch transitions.
- Use native commands for exact, complete, unfiltered, or machine-readable output. Keep critical Git operations native, including refs, ancestry, conflict evidence, index verification, complete diffs, and publication. Keep artifact integrity checks native. These exceptions do not extend to eligible exploration.
- Fall back to native execution if filtering is insufficient, ambiguous, or truncated, or if RTK is unavailable or malfunctioning. Report the limitation and retain a concise justification for otherwise eligible native reads when relevant. After any command with side effects, inspect the resulting state before deciding whether a retry is safe.
- Capture counters again at applicable task boundaries, subject to the same restrictions. At task completion, capture the final supported counters and calculate the attributable difference against the initial baseline whenever reliable measurements are available. Separate stage results from cumulative task results without double counting. Never invent percentages, totals, command counts, or savings estimates. Do not present global or historical savings as attributable to the current task without reliable task-specific evidence.
- Append a compact `Token Savings` section in Portuguese to the final report for every repository workflow, including updates, PR implementation, library checks, dependency updates, library maintenance, temporary testing, maintenance, and no-ops. Distinguish zero optimized invocations, measured zero savings, unavailable metrics, and unavailable RTK. If metrics are unreliable, report `Token savings: unavailable` and the reason.
- When attributable, report the command count, filtered reads with and without reduction, passthrough, and estimated terminal-output tokens before and after filtering, absolute savings, and reduction percentage with their baseline and scope. RTK estimates concern terminal output. Report any available actual task usage separately from those estimates and from billed usage. Other optimizations may be noted qualitatively without invented savings. Claim an exact unoptimized comparison only when an equivalent baseline was measured.
- Avoid redundant commands, unoptimized reruns, tooling installs, workflow changes, and expensive measurements for reporting alone. Never prioritize savings or telemetry over correctness, mandatory validation, repository or artifact integrity, approvals, or delivery. Do not let metric collection delay or block development, testing, approval checkpoints, ZIP delivery, or Google Drive delivery. Keep reporting concise.

## Distribution integrity

Apply the [distribution checkpoints](.agents/references/distribution-integrity.md)
for updates, PRs, publication and ZIP delivery on `new-features`. The staged
validation runner includes the prepared distribution gate.

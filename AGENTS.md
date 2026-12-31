# AlterEgo project instructions

This checkout maintains [hellsy55/AlterEgo](https://github.com/hellsy55/AlterEgo),
a fork of [DennisRas/AlterEgo](https://github.com/DennisRas/AlterEgo). Speak to the
user in Portuguese and write repository and GitHub content in English. Respect
the session's model and reasoning settings. Keep scratch files and local-only
tests out of commits unless explicitly requested.

## Entry and evidence

- Identify the checkout and reuse the [maintenance preflight](.agents/references/maintenance-runtime.md)
  across child skills. Load only the routed skill and references required for
  the current stage. Use the Cloud adapter only for the environment and
  capabilities routed by preflight, including required rootless SVN setup.
- Follow [RTK execution and reporting](.agents/references/rtk.md) before the first
  eligible read and at reporting checkpoints. Apply the Local Windows policy
  where applicable. Start with scoped `rg --files` and `rg -n` searches, using
  explicit RTK for eligible exploration. Use complete native evidence for
  refs, ancestry, status, diffs, conflicts, staged state, publication and
  artifact integrity. Recheck applicable instructions at checkout, branch
  and stage transitions. Include **Token Savings** in every workflow report.

## Branches and routing

- `new-features` is the intended GitHub default branch and the development,
  library, PR and installation branch. Preserve its committed `Libs/`.
  `main` is the upstream mirror and carries no fork changes. Sync both
  independently from `upstream/main` and return to `new-features` after
  syncing `main`. Never merge these branches into each other.
- Match case-insensitively and accept close variants. Route `update`,
  `atualizar`, `update AlterEgo`, `atualizar AlterEgo` and `atualizar o addon`
  to [update](.agents/skills/alterego-update/SKILL.md). Classify the exact
  incoming library range. Consult, run, ask about or report a library check
  only on explicit request or for incoming library paths or recognized metadata.
- Route `update com libs` and `update and check libs` to update with the
  explicit library check. For `check libs` or `verificar libs`, run
  [library check](.agents/skills/alterego-libs/SKILL.md) alone.
- Route requests to evaluate, apply or port an upstream PR, including
  `implement PR` or `implementar PR` with a URL, to
  [PR implementation](.agents/skills/alterego-implement-pr/SKILL.md). Inspect
  compact metadata and changed paths first. Check libraries only on explicit
  request or after a PR library-change choice. Explain the gains, losses and
  retained behavior before obtaining explicit approval to apply.
- At the installation stage or on direct request, use
  [installation](.agents/skills/alterego-install/SKILL.md). Physical installation
  requires the Local Windows menu choice and a fresh GitHub ZIP of
  `new-features`. The menu choice is the confirmation. Run in the current
  session. On Cloud/Linux, report installation as a Local Windows step and
  omit the menu.
- Apply [distribution integrity](.agents/references/distribution-integrity.md)
  at its gates for update, PR, publication and ZIP delivery on `new-features`.
  Read its commit ZIP summary contract before packaging an eligible commit ZIP.
  A remote ZIP requirement never authorizes publication.

## Decisions, validation and approval

- Stop at a real merge conflict and read the [conflict reference](.agents/skills/alterego-update/references/merge-conflicts.md).
  Explain both sides and their interaction, offer incoming/local/combine/abort,
  recommend exactly one and wait. Show marked conflict code only on request.
- Keep routine work in the primary agent. Request exactly one project-scoped
  read-only `deep_reviewer` when an independent review can materially inform
  a difficult conflict, ambiguous or large PR, customization risk, cross-module
  change, difficult regression or uncertain library impact. Human choices and
  approvals still govern.
- For every commit, including merge, setup and library commits, stage only the
  intended files and remove unrelated entries from the index. Follow the
  [staged validation checkpoint](scripts/VALIDATION.md#staged-commit-checkpoint)
  on the final index, including the prepared distribution gate. Present the
  passing receipt, staged file list, concise staged stat, complete staged diff
  and exact subject. Wait for explicit approval immediately before committing.
  Verify the receipt after approval and commit the approved index as-is.
  Changed index, base, branch or merge parents require fresh validation, review
  and approval.
- Follow [commit summary](.agents/references/commit-summary.md) before review,
  commit and publication. Use only the user's Git identity and one approved
  English imperative subject. Omit bodies, trailers and upstream identifiers.
  Review pre-existing unpublished history and obtain explicit publication
  approval before pushing it.
- Report verified results and pending decisions or failures. For updates,
  cover each branch's upstream result, conflict resolution and installation
  outcome. Include library status and action only after a library trigger.

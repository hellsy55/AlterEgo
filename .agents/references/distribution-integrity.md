# Distribution integrity

Use the frozen Python and native Git from the maintenance preflight. These
checks do not install files, fetch revisions, commit, publish or change ZIP
formats. This gate covers the maintained `new-features` distribution. The
upstream mirror retains its independent fast-forward-only workflow.

## Baseline and incoming removals

Before an origin fast-forward, upstream integration or approved PR application,
run the baseline gate against the exact destination commit:

```text
<PYTHON> -B scripts/distribution_integrity.py gate --phase baseline --git <absolute-git> --revision <destination-sha>
<PYTHON> -B scripts/distribution_integrity.py audit --git <absolute-git> --base <previous-source> --destination <destination-sha> --incoming <source-sha>
```

Retain the JSON audit outside the checkout. Use the previous incorporated source
and the frozen incoming source, or the reviewed PR base and head for a PR.
Compare the common bases where provenance differs. The audit compares exact Git
path sets, including rename sources even when Git's similarity detection misses
them, and identifies matching new Git entries and fork-modified removals.
Trace edited replacements with native Git history and inspect affected TOC/XML
consumers and fork behavior, including unchanged consumers. A baseline failure
is pre-existing and blocks integration until resolved through the existing
approval process. An unchanged no-op may reuse the passing gate for its exact
destination.

## Candidate and conflict reconciliation

For a merge or PR, repeat the audit with `--candidate <exact-staged-tree>`.
For a fast-forward use the incoming commit as the candidate and validate it
before advancing. Review retained upstream removals, unintended additional
deletions and lost fork-only paths. Preserve intentional removals during
Combine and trace fork-only consumers before deciding how to migrate them.
Route material ambiguity through the existing human choice. Prepare the
smallest correction for an orphaned upstream reference at the normal review
checkpoint.

```text
<PYTHON> -B scripts/distribution_integrity.py gate --phase candidate --git <absolute-git> --revision <candidate> --removal-report <saved-report>
```

The report argument is required when the incoming path inventory contains
removals. The gate reports references to retained removals and fails on broken
active paths. Runtime references computed in Lua and semantic ownership still
require focused review.

The staged commit runner automatically validates the prepared distribution
from Git's archive of the exact staged tree, including its archive exclusions,
in addition to its existing syntax and behavior checks. For commits without
incoming removals, reuse that result instead of repeating the standalone gate.
For a no-op reuse the baseline result; for a fast-forward without a commit the
standalone candidate gate is mandatory. Revalidate if the tree, packaging or
removal reconciliation changes before publication or delivery.

AlterEgo reuses its TOC/XML loader with the committed vendored libraries and
implicit root Bindings.xml. The installed view strips debug blocks and omits
`Debug/` and root tooling. The local version substitution used by the gate is
only for structure validation. Delivery checks use the actual final version and
bytes prepared for the selected producer.

## ZIP integrity

Before delivery, verify both the published inputs and final archive. For a
protected commit ZIP, use exact Git-blob snapshots and pass the frozen full base
SHA. For installers, supply independently prepared addon-relative trees using
the exact packaging policy for that delivery, including any normalization.
Use `installer` for an incremental payload and `full` for a complete one.
Use the existing manual removal list on overlay routes, passing each addon-relative
path through `--manual-removal`. Existing manifest-based installers use their
AddOns-relative deletion array. The physical snapshot installer replaces its
whole addon directory under its own transaction and approval rules.

```text
<PYTHON> -B scripts/distribution_integrity.py zip --purpose <commit|installer|full> --before <baseline> --after <candidate> --archive <final-zip> [--base <sha>] [--manual-removal <addon-relative-path>]
```

This verifies exact paths, CRC, reconstructed bytes and required removals,
including both halves of a rename. Preserve all existing producer and consumer
checks, including ZIP naming, protected commit summary, compatibility, and
publication decisions. Withhold any operation the selected consumer cannot
apply safely, including incompatible case-only renames. Infrastructure-only
changes produce no delivery ZIP.

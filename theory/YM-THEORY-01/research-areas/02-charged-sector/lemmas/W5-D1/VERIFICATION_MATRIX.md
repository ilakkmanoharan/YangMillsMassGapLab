# W5-D1 — hypothesis verification register

Original status: Restricted discrete Lean audit recorded; actual Wilson and continuum hypotheses OPEN.

## R1.H1

- Original statement: R1.H1 OPEN: uniform conditional inverse moment budgets for actual weak-coupling Wilson separators.
- Scope: original hypothesis; open unless the cited source explicitly establishes it.
- Lean declaration: no verified declaration for the full hypothesis identified in this archival pass.
- Dependency: [original reductions](packet/REDUCTIONS.md) and [paper](packet/Research_Paper.pdf)
- Evidence: [original Lean audit](packet/LEAN_AUDIT.md) (restricted declarations only).
- Next action: supply exact formal statement and named theorem; prove all actual analytic/uniform assumptions, run pinned kernel/axiom audit and record the result.

## R2.H1

- Original statement: R2.H1 OPEN: common terminal marginal domination on the charged sector.
- Scope: original hypothesis; open unless the cited source explicitly establishes it.
- Lean declaration: no verified declaration for the full hypothesis identified in this archival pass.
- Dependency: [original reductions](packet/REDUCTIONS.md) and [paper](packet/Research_Paper.pdf)
- Evidence: [original Lean audit](packet/LEAN_AUDIT.md) (restricted declarations only).
- Next action: supply exact formal statement and named theorem; prove all actual analytic/uniform assumptions, run pinned kernel/axiom audit and record the result.

## Restricted supporting declarations

- R1.F1 → `mul_budget.`, finite multiplicative budget, . Scope limited to the original finite certificate. See original audit for axioms, timestamps, source commit and tests.
- R1.F2 → `tail_budget.`, finite natural-valued counting Markov bound, . Scope limited to the original finite certificate. See original audit for axioms, timestamps, source commit and tests.
- R2.F1 → `loss_budget.`, finite energy loss accounting, . Scope limited to the original finite certificate. See original audit for axioms, timestamps, source commit and tests.

## Evidence
- [Certificates.lean](packet/lean/Certificates.lean)
- [Exact historical audit](packet/LEAN_AUDIT.md)
No new Lean verification is claimed by archive reorganization.

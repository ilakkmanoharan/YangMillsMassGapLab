# W5-55 — hypothesis verification register

Original status: Restricted discrete Lean audit recorded; actual Wilson and continuum hypotheses OPEN.

## R2.H1

- Original statement: R2.H1 OPEN: derive actual coordinate-rotation matching with correct normalization and renormalized bounds.
- Scope: original hypothesis; open unless the cited source explicitly establishes it.
- Lean declaration: no verified declaration for the full hypothesis identified in this archival pass.
- Dependency: [original reductions](packet/REDUCTIONS.md) and [paper](packet/Research_Paper.pdf)
- Evidence: [original Lean audit](packet/LEAN_AUDIT.md) (restricted declarations only).
- Next action: supply exact formal statement and named theorem; prove all actual analytic/uniform assumptions, run pinned kernel/axiom audit and record the result.

## R3.H1

- Original statement: R3.H1 OPEN: full OS reconstruction including compatible nontrivial continuum limits and physical vacuum-complement domain, and spectral transfer.
- Scope: original hypothesis; open unless the cited source explicitly establishes it.
- Lean declaration: no verified declaration for the full hypothesis identified in this archival pass.
- Dependency: [original reductions](packet/REDUCTIONS.md) and [paper](packet/Research_Paper.pdf)
- Evidence: [original Lean audit](packet/LEAN_AUDIT.md) (restricted declarations only).
- Next action: supply exact formal statement and named theorem; prove all actual analytic/uniform assumptions, run pinned kernel/axiom audit and record the result.

## Restricted supporting declarations

- R1.F1 → `degree_budget.`, degree-budget bound, . Scope limited to the original finite certificate. See original audit for axioms, timestamps, source commit and tests.
- R2.F1 → `equal_radius_anisotropy.`, equal-radius quartic anisotropy, . Scope limited to the original finite certificate. See original audit for axioms, timestamps, source commit and tests.
- R3.F1 → `error_budget.`, finite error assembly, . Scope limited to the original finite certificate. See original audit for axioms, timestamps, source commit and tests.

## Evidence
- [Certificates.lean](packet/lean/Certificates.lean)
- [Exact historical audit](packet/LEAN_AUDIT.md)
No new Lean verification is claimed by archive reorganization.

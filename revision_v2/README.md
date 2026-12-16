# SPFF-R5 IEEE revision v2 — integration candidate

Baseline: `9fbbed4b4f3add12a2fb5b308a2a65af31226e67` in `Sashini-Jayakodi/spff-r5-reproducibility`. This directory is additive: original root files and original manifest stay unchanged. To reproduce the **original** release, check out that exact commit in a separate clone; the original exact-inventory verifier is scoped to the baseline, not this expanded branch.

## Contents and quick checks

- `prior_evidence/Task1` and `Task2`: exact mathematical checks, archived results, corrected proofs and notation. The theorem is scoped to the stated physical and support constraints, and builds on classical residual Fréchet coupling. Prior literature comparison is not a claim of independently established novelty.
- `Task3_execution/scripts` and `tests`: frozen experimental runner, numerical repairs, verifier, regression tests and pinned NumPy/SciPy. `patched_subset` retains the reviewed repaired examples; original root baseline is not replaced. `apply_pinned_repairs.py` makes a new copy of the pinned source, checking four original blob hashes.
- `evidence/completed/main_results`: original completed synthetic results (2,000 pilots, 6,000 method rows, 30 aggregated rows). `evidence/interrupted_prefix` contains incomplete comparison evidence only, never pooled into final results.
- `retry_evidence/five_truths.json`: previously executed separate integer-recurrence cross-check of all five population truths. `evidence/baseline` contains original clean-clone numerical reports and scoped summaries, not the full historical test suite.
- `audit`: prior verification and audit outputs. `original_audit_uploaded.py` expects the private original evidence archive and prior handover ZIP; use the portable `verify_integration.py` for this directory instead.
- `SOURCE_PROVENANCE.json`: hashes and source archive entries for copied files; `SHA256SUMS.txt`: exact revision-directory inventory excluding itself. Windows evidence bytes are retained unchanged (including original encodings); `.gitattributes` disables line-ending conversion for this directory.

From this directory using Python 3.13:

```sh
python -m pip install -r Task3_execution/requirements.txt
python verify_integration.py
python -m unittest discover -s Task3_execution/tests -v
python Task3_execution/scripts/verify_run.py evidence/completed/main_results
```

Expected: integration PASS, 11 tests OK, `COMPLETE_STRUCTURE_AND_SUMMARY_PASS` (2,000 / 6,000 / 30). For the five-truth recomputation: `python retry_evidence/verify_five_truths.py .`. For a new full scientific run, use `RUN_TASK4_LOCAL.ps1` on Windows or invoke the runner with `--authorization Task3_execution/authorization.json --out <new-directory>`; the main run takes substantial compute and is not required for routine evidence verification. The frozen protocol document preserves its original pre-execution status and historical `--approval` wording; the Task 4 runner uses the later process-only `--authorization` gate. Internal authorization is not independent human review.

## Interpretation and limitations

The completed grid is synthetic, not GTSRB or other real-data validation. A (DKW) had 100% observed coverage and 100% inconclusive decisions; B (plug-in) had 52.4% observed wrong-direction decisions and no confidence interval; C (conditional CP oracle) had 98.2% observed coverage, 11.5% inconclusive, and zero observed wrong-direction decisions under externally known marginals. C is an unequal-information oracle. These pooled descriptive results do not imply population-wide guarantees or universal superiority. See per-setting Wilson intervals in the summary. Structural verification does not independently recompute every method probability. Original supplemental reproduction was scoped, 14 scripts and nine archived reports, not a full historical suite rerun. Independent human review is not established. Raw logs with local personal paths, temporary environments, internal reviewer notes and original manuscript PDFs are not part of this repository payload; originals are retained in private handover archives.

This is a branch integration candidate, not a tagged release or Zenodo publication. No license or DOI is assigned by this integration. Manuscript revision and release checks remain outstanding.

# Project instructions

Read [the master prompt](codex_master_prompt.md), [progress](docs/PROGRESS.md), and the current task before starting.

## Handoff and review

- Codex owns planning, task files, and verification. Define each task as one small commit with its goal, inputs, permitted files, acceptance criteria, and verification commands.
- Antigravity implements one task at a time. Report changes, actual command results, and deviations. Raise scope changes before editing other files.
- Codex reviews the diff and runs the checks before marking a task done or requesting rework. Record status, decisions, and open issues in `docs/PROGRESS.md`.
- Pause for owner review after Phase 2, after Phase 5, and before publication. Raise source availability or permissions, evaluation changes, suspicious results, deployments, and credential setup with the owner.

## Evaluation and leakage

- Use the time-based split and walk-forward protocol in section 5 of the master prompt. Keep odds out of the main model and record any examination of final-period results.
- Build features using information available strictly before kickoff. Exclude same-day results by default. Use them only when kickoff order and information availability can be verified. Exclude the target fixture's post-match statistics.
- Verify that removing or shuffling future rows leaves earlier features invariant. Assert train/test season boundaries and check that shuffled labels reduce performance to baseline levels.
- Investigate suspicious performance before reporting it. Keep source CSVs intact and credentials out of the repository.

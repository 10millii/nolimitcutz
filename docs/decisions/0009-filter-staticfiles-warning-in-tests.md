# 0009 · Tests ignore WhiteNoise's missing-staticfiles warning

**Date.** 2026-11-30
**Status.** Decided. Found during D12.

**Context.** On a fresh clone, `pytest` printed `138 passed, 88 warnings`. All 88 were the same WhiteNoise `UserWarning`: `No directory at: …/staticfiles/`. That folder is `STATIC_ROOT`, and only `collectstatic` creates it, which Heroku runs on deploy (ADR 0006). Locally, with `DEBUG` on, static files are served straight from `src/static/`, so the missing folder breaks nothing. But a grader following the README can't tell 88 harmless warnings from 88 real ones, and a wall of them makes every other line of output harder to trust.

**Options.**
1. **Leave it, and add a README line** saying the warnings are expected. Nothing is hidden, but the grader has to read a note and trust it, and a new, real warning would get lost among the 88.
2. **Filter that one message in the pytest config.** The output is clean, and any other warning still shows. The cost is that the filter quietly hides this warning in tests.
3. **Change the app instead:** load WhiteNoise only when `DEBUG` is off, or point `STATIC_ROOT` at a folder that exists. That removes the cause, but it changes settings that production relies on, so local and Heroku behave differently. That's a bigger change than the problem deserves.
4. **Run `collectstatic` before the tests.** The folder would exist, so there'd be no warning, but it adds a setup step to the README and slows every run down, just to silence a message.

**Decision.** Option 2. `pyproject.toml` has `filterwarnings = ["ignore:No directory at:UserWarning"]`. It matches only that message, only under pytest. `runserver` and production are unchanged, and the README tells the grader to expect `138 passed`.

**Consequences.**
- The test output is clean, so a new warning stands out straight away.
- If `STATIC_ROOT` is ever genuinely misconfigured, the tests won't show it. Heroku's `collectstatic` step at deploy time is what would catch it, so check the deploy log there.
- If WhiteNoise rewords the message, the filter stops matching and the 88 warnings come back. That's noisy, but it fails safe.

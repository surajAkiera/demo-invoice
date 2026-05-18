# Archive

This folder contains code that was part of the codebase historically but is
no longer used by the production deployment. It is preserved here, not yet
deleted, so that:

1. **Reviewers can verify nothing important was discarded** — the audit trail
   of what was removed and why is visible.
2. **If a regression appears** that traces back to one of these files, we can
   restore quickly without going to git history.
3. **Future engineers can recover patterns** from old code if useful.

## Removal policy

After **two weeks of clean production operation** with no reference to any
file in this archive, this folder can be deleted in its entirety. Track that
date in the project log before deleting.

If you need to restore any file from here, also restore the corresponding
import or reference that originally used it — see notes below.

---

## What's here and why

### `backend/app/services/validation_engine.py`

The v1 validation engine. Superseded by `validation_engine_v2.py` which
implements the full PINT-AE 1.0.1 specification (112 rules vs ~40 in v1).

**Last reference removed from:** `backend/app/services/__init__.py` line 14
(an unused `validation_engine_v1` alias kept "for backward compat" — no
caller in the codebase ever used it).

**Restore steps if needed:** put the file back, then add this line to
`backend/app/services/__init__.py` after the v2 imports:
```python
from app.services import validation_engine as validation_engine_v1
```

---

### `backend/app/services/pdf_invoice_renderer.py`

A PDF invoice rendering helper. Zero references in the active codebase,
verified by `grep -rn "pdf_invoice_renderer"`. Likely an early implementation
later replaced by `pdf_report_generator.py` (which is actively used).

**Restore steps if needed:** put the file back. Add the appropriate import
where it is to be called.

---

### `backend/legacy_frontend/`

The old monolithic frontend that lived inside the backend repo. Contains:

- `aarama-dashboard-v4.jsx` / `v5.jsx` / `v6.jsx` — early dashboard prototypes
- `aarama-demo-walkthrough.jsx` — early demo walkthrough
- `Dockerfile`, `next.config.js`, `package.json`, `tsconfig.json`, `tailwind.config.js` — Next.js scaffold for the embedded frontend
- `src/` — additional source files

**The current production frontend is `frontend/src/demo/aarama-demo-v4.jsx`** at
the top level of the deploy package. The legacy versions are useful only as
historical reference for design decisions.

**Restore steps if needed:** unlikely to be needed. If a specific component or
piece of UI logic is wanted, copy it forward into the active frontend rather
than restoring the whole tree.

---

### `backend/demo_runner.py`

A standalone end-to-end demo script that exercises every module of the
platform with realistic UAE business data. Predates the integrated demo at
`/demo` and the test suite. Useful historically as proof-of-life for the
backend; redundant now that the test suite and integrated demo cover the
same ground.

**Last reference:** mentioned in `README.md` and `HANDOFF.md`, both of which
are also archived.

**Restore steps if needed:** put the file back at `backend/demo_runner.py`.
It imports `production_config` (still active) so should work without changes.
Run with `python demo_runner.py` from the backend directory.

---

### `backend/DEMO_SETUP.md` and `backend/HANDOFF.md`

Old engineer-facing documentation. Both have been **superseded by
`DEPLOY.md`** at the top level of the deploy package, which is the single
source of truth for deployment instructions.

These are kept here only so that anyone who reads a stale Slack link or
issue comment referencing them can still find them.

**Restore steps if needed:** there should be no need; `DEPLOY.md` covers
everything they covered, with corrections.

---

### `backend/run_tests.sh`

A bash wrapper for running test suites. Carried legacy "Project Airborne
Session 04" naming. The commands it runs are documented directly in
`DEPLOY.md` § 7 — no need for a wrapper script.

**Restore steps if needed:** put it back at `backend/run_tests.sh` and
`chmod +x` it. It will run the pytest commands inside, but you'll need to
adjust the test file names since some `test_*.py` files were renamed to
`run_*.py` during the bug-fix pass (those were standalone runners, not
pytest tests).

---

### `backend/test-bulk-upload.csv`

A sample CSV file for testing the bulk-upload endpoint. Only mentioned in
`CHANGELOG.md`, no code references it. Useful as a manual test artefact
but not part of automated flows.

**Restore steps if needed:** put it back at `backend/test-bulk-upload.csv`
and use it manually with the bulk upload endpoint.

---

## What was NOT archived (despite being a candidate)

A few items looked like candidates but were kept because they have value:

| Path | Reason kept |
|------|-------------|
| `backend/k8s/aarama.yaml` | Kubernetes manifest. Not used by the docker-compose deploy flow but valuable when migrating to K8s. |
| `backend/infra/terraform/` | Terraform IaC. Documents how the Azure VM is provisioned. |
| `backend/docker-compose.yml` | Backend-only compose. Useful for backend developers iterating without standing up the full stack. |
| `backend/docker-compose.test.yml` | Test stack overlay. Used by `test_e2e_harness.py` (now `run_e2e_harness.py`). |
| `backend/scripts/demo_pipeline.py` | Used by `README.md` and `HANDOFF.md`. Even though both READMEs are archived, the pipeline script itself is still a useful end-to-end smoke test. |
| `backend/CHANGELOG.md` | Project history. Worth preserving in active code. |
| `backend/scripts/*.sql` | Database initialization scripts mounted by `docker-compose.yml`. |
| `backend/templates/` | Email templates referenced by `email_templates.py` and `email_notifications.py`. |
| Standalone test runners (`tests/run_*.py`) | These were renamed from `test_*.py` so pytest skips them. They're still useful when run directly (`python run_e2e_harness.py`). |

---

*Generated during the e-invoicing-v2 deep test pass.*

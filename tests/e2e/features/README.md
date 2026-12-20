New feature acceptance tests go in `tests/e2e/features/<feature-slug>/`, one spec per
acceptance scenario. Import `test`, `expect` and `login` from `../../fixtures.js` so console
errors and CSP violations fail the test. Adding files here is allowed; editing or deleting
existing tests anywhere under `tests/` is blocked by the anti-gaming gate.

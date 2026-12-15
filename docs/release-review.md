# Local release review

This standalone copy uses the app folder as the repository root. The original private Git history, editor settings, local databases and virtual environments are excluded. No hosted deployment or GitHub settings changed.

| File | Change |
|---|---|
| .gitignore | Ignore editor files, credentials, caches, databases and build outputs |
| LICENSE | MIT for the code |
| README.md | Setup, screenshot TODO, evidence table, limitations, roadmap and examples |
| CONTRIBUTING.md | Data review, tests and privacy requirements |
| CHANGELOG.md | Unreleased changes |
| REPORT.md | Removed personal attribution from the original study |
| app/main.py | Validate names, distinguish the Delhi notice and handle unmatched hosts |
| app/assessment.py | Accept valid website suffixes and require founding years from 1800 onward |
| app/checks/claims.py | Account for free contact providers and non-academic claimed domains |
| app/checks/domain.py | Bound concurrent registration and certificate lookup waits |
| frontend/app.js | Remove partial query state, invalidate stale results and set the current year limit |
| frontend/index.html | Update year constraints, script version and team credit |
| frontend/login.html | Simplify credit |
| cli.py | Share web checks, implement text and JSON formats and exit codes |
| data/registries/institutes.csv | Clear 164 website fields containing an @ character |
| import_directory.py | Skip contact addresses when refreshing websites |
| data/ugc-fake-universities.json | Export all 32 published warning rows with provenance |
| scripts/refresh_data.py | Regenerate the JSON from the dated CSV |
| data/README.md | File-level attribution, fetch dates and refresh instructions |
| tests/test_release.py | Add validation, evidence, CLI, timing and dataset regressions |
| .github/workflows/ci.yml | Test the two Python versions on pushes and pull requests |
| docs/how-it-works.md | Explain evidence, timeout handling and report storage |
| docs/launchchecklist.md | Prepare issue descriptions, profile steps and social drafts |
| docs/release-review.md | Record this review |

## Local results

```text
Python 3.11
...........................................                              [100%]
43 passed in 5.95s
Python 3.12
...........................................                              [100%]
43 passed in 6.96s
```

Chromium smoke test passed for an authenticated .com submission, free email evidence, a clean URL, and clearing the previous result on year 1200. The hosted demo returned its login page. Hosted CI and the updated deployment are pending approval.

Acronym-only IIPM stays Unverified because multiple entities use it. The full Delhi identity triggers Likely Fake with the historical notice. Source dates come from the supplied repository. Confirm public reuse rights before publishing.

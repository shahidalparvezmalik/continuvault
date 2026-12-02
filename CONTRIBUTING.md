# Contributing (pre-release alpha)

Contributions are not currently being accepted through a public repository. The owner has selected MIT for the current project materials; before accepting outside contributions, the owner must approve a contribution model (for example, a DCO or CLA) and ensure contributions are intentionally submitted under compatible terms.

For authorized local development:

1. Use a dedicated virtual environment and synthetic fixtures only.
2. Do not include credentials, private memories, production data, or machine-specific paths.
3. Install development dependencies with `python -m pip install -e '.[dev]'`.
4. Run `ruff format src tests scripts`, `ruff check src tests scripts`, and `pytest -q`.
5. Inspect generated artifacts and scan for secrets before proposing a change.
6. Document behavioral changes and preserve compatibility unless the change is explicitly breaking.

Do not claim tests, compatibility, or security properties that were not exercised. Review `SECURITY.md`, `PRIVACY.md`, `LICENSE_GUIDE.md`, and `THIRD_PARTY_LICENSES.md` before any external contribution or distribution.

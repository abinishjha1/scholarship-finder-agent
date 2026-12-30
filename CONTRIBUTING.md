# Contributing

Start from the current development branch. Use Python 3.12 and run `uv sync --locked` and `uv run python -m unittest -v`. For UI changes install Chromium with `uv run playwright install chromium` and run `uv run python smoke_ui.py`.

For a discovery source add kind, country, name and official HTTPS URL to portals.csv. Check terms and robots policies. Avoid sign-in, private URLs, CAPTCHA bypass or duplicate entries. Use synthetic fixtures. Separate admissions, referee and grant deadlines. Prove current award scope and bachelor entry before treating a PhD as a match. Include negative tests for expired or conflicting evidence.

Submit a focused pull request with test results. Review staged files for secrets and personal data. Treat contributors respectfully and report security issues using SECURITY.md.

After a dashboard change run `uv run python build_demo.py` before the UI smoke test. Commit the regenerated offline sample and screenshots. Only use synthetic data for public previews.

## Dashboard development

The Python app serves the compiled React interface directly. Node is needed only to edit the frontend. From ui/ run `npm ci` and `npm run build`. Then return to the repository root, run `uv run python build_demo.py` and `uv run python smoke_ui.py`. Include dashboard.html, THIRD_PARTY.txt and the rebuilt offline demo with UI changes.

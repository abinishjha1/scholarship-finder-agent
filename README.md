> **UI preview branch** · The released downloads below still contain v0.2.0. Clone this branch and run `uv run --locked python app.py` to try the redesign, or open docs/demo.html offline.

![ScholarScout — computing scholarships](docs/banner.svg)

**Find funded computing master’s programmes, investigate PhD opportunities and track application deadlines.** ScholarScout checks official sources and shows which requirements still need evidence. Your profile and notes stay on your computer.

[**Download the interactive demo**](https://github.com/abinishjha1/scholarship-finder-agent/releases/latest/download/ScholarScout-demo.html) · [Install](#install) · [Latest release](https://github.com/abinishjha1/scholarship-finder-agent/releases/latest) · [MIT licence](LICENSE)

Open the demo in a browser. It runs offline, uses fictional data and resets on reload. No account, API key or installation required.

![Dashboard showing confirmed funding, unresolved evidence and excluded programmes using fictional records](docs/dashboard.png)

## What can I check?

- **Funding** — distinguish a current award from a general scholarship page. Compare tuition coverage, stipends and application fees with your budget.
- **Eligibility** — review degree requirements, English-medium instruction evidence and possible direct bachelor’s entry into a PhD. A score measures available evidence, never your admission odds.
- **Calendar** — separate scholarship, admission and referee dates. Keep private notes as you move from saved to submitted.
- **New leads** — explore Erasmus Mundus, government and university pages. Follow source links to verify claims before applying.

## Install

### Download and launch

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). It manages Python 3.12 and the required packages.
2. [Download ScholarScout](https://github.com/abinishjha1/scholarship-finder-agent/releases/latest/download/ScholarScout.zip) and extract it to a private folder.
3. On Windows, open **Start ScholarScout.bat**. On macOS, open **Start Scholarship Finder.command**. On Linux, or if you prefer a terminal, run `uv run --locked python app.py` in that folder.

Keep the terminal open while using the local dashboard. Press Ctrl+C to stop. Installation and live scans require internet access.

### From source

```sh
git clone --branch codex/ui-redesign-v2 https://github.com/abinishjha1/scholarship-finder-agent.git
cd scholarship-finder-agent
uv run --locked python app.py
```

### Docker Compose

In the project folder, run `docker compose up --build` and visit [localhost:8765](http://127.0.0.1:8765). Stop with `docker compose down`. The local volume retains your data.

## Your first scan

Unlock the dashboard first. Each start creates a new key in `private/access.txt`. In Docker run `docker compose exec finder cat private/access.txt` to retrieve it. Keep the key private. Reloading or 15 minutes of inactivity locks the tab.

Enter your citizenship, country of study, degree and budget separately. Select **Refresh sources** and allow several minutes. Review **Discover** for validated degrees and **Sources** for discoveries awaiting verification. Save a programme, then check **Calendar** for your next task.

![Fictional scholarship and referee deadlines in the offline demo](docs/deadlines.png)

Coverage is selective. A missing listing does not prove that funding is unavailable. Direct-entry PhD leads need explicit admission and funding evidence. ScholarScout never submits applications. Dashboard scans do not send email.

## Help improve coverage

[Suggest a missing scholarship](https://github.com/abinishjha1/scholarship-finder-agent/issues/new) with a public official link and intake year. Please leave personal information out of issues. If ScholarScout helps your search, star the repository so other applicants can find it.

[Contribute](CONTRIBUTING.md) · [CLI](CLI.md) · [Source coverage](COVERAGE.md) · [Privacy](PRIVACY.md) · [Security](SECURITY.md) · [Test results](https://github.com/abinishjha1/scholarship-finder-agent/actions)

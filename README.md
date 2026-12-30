# ScholarScout · Scholarship Finder Agent

Find computing master's scholarships and investigate direct-entry PhD opportunities. Review source evidence, track applications and compare deadlines on your own computer. No subscription or API key required.

![Local profile setup with fictional example data](docs/onboarding.png)

## Quick start

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). Until the development branch is merged, clone it explicitly.

```sh
git clone --branch codex/public-ready-v1 https://github.com/abinishjha1/scholarship-finder-agent.git
cd scholarship-finder-agent
uv sync --locked
uv run python app.py
```

On macOS you can also double-click **Start Scholarship Finder.command** after installing uv. Keep the terminal open. Press Control-C to stop. Windows and Linux users can run the same uv commands.

### Docker Compose

From the cloned project run `docker compose up --build` and open [the dashboard](http://127.0.0.1:8765). Stop with `docker compose down`. The named volume keeps data between runs. Use only on a trusted machine.

## First scan

1. Enter your background, fee cap and target level. Keep citizenship and country of study separate. Choose Unknown if you cannot establish the applicable fee round.
2. Select **Refresh sources**. The scan usually takes several minutes. No real email or application is sent.
3. Check **Programmes** for evidence and **Portal leads** for new candidates. **PhD leads** require confirmation that admission and funding cover direct bachelor entry.
4. Review official sources before acting. Save a stage and notes under **Review**. Use **Deadlines** and **Applications** to plan.

The score reflects the evidence available. Unknown fees, conversions and English exemptions require review. Preferred countries affect ordering. Degree and GPA rules require explicit evidence. Some programmes have custom validators. The current source set is selective and focuses on computing. Other disciplines and undergraduate admissions are outside this release.

## Documentation

[Advanced CLI and examples](CLI.md) · [Discovery and coverage](COVERAGE.md) · [Privacy](PRIVACY.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

The application runs locally. GitHub Actions checks are defined for three operating systems. See the workflow results for actual compatibility. Release candidate 0.2.0 is awaiting a project license decision.

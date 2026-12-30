# Privacy

The dashboard saves your profile, tracking notes and cached results in private/ or the Compose local-data volume. Data is unencrypted. Anyone with filesystem or local service access may be able to read it. Avoid synced folders. Stop the server before removing this directory or volume to permanently erase local records.

Saving a profile triggers local evaluation. Refresh sources makes public page requests that expose your IP and user agent. The dashboard never sends applications, mail or uploaded documents. No hosted model or account is required. The CLI can optionally send public search terms to Brave, store public content in PostgreSQL, submit excerpts to a local Ollama instance or send a test digest through Resend. Review configuration before opting in. Keep .env and all private data out of issues and commits.

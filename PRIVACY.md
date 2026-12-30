# Privacy

The dashboard saves your profile, tracking notes and cached results in private/ or the Compose local-data volume. Data is unencrypted. Anyone with access to the private directory can read data and the launch key. Dashboard requests require the current key. Avoid synced folders. Stop the server before removing this directory or volume to permanently erase local records.

Saving a profile triggers local evaluation. Refresh sources makes public page requests that expose your IP and user agent. The dashboard never sends applications, mail or uploaded documents. No hosted model or account is required. The CLI can optionally send public search terms to Brave, store public content in PostgreSQL, submit excerpts to a local Ollama instance or send a test digest through Resend. Review configuration before opting in. Keep .env and all private data out of issues and commits.

The tab holds the launch key in memory. Calendar downloads, clipboard contents and any exported reports remain outside dashboard access controls. Do not share them inadvertently. The offline demo uses fictional data only.

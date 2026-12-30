# University coverage

Run from the Scholarship project after the README setup. Existing installations need the new pinned PostgreSQL driver. Coverage never sends email. The original preview and dry-run commands still run the smaller source list.

```sh
uv pip sync requirements.txt
.venv/bin/python finder.py coverage
.venv/bin/python finder.py coverage --live --budget 25 --per-host 3
open private/coverage.html
cat private/coverage.txt
.venv/bin/python -m unittest -v
```

Without --live the worker only seeds the database and renders stored pages. A subsequent live invocation resumes due work. Run one instance at a time. To schedule it locally use a separate copy of the README launchd example with a distinct label and replace preview with coverage. No scheduler is installed.

## Coverage and limitations

universities.csv contains 44 initial domain seeds. Verify recognised status and crawl terms before expanding. The count measures this registry only. Directory pages in directories.csv can produce external leads for human review. Check official status before adding a new country,name,domain row and specific catalogue or funding URLs to sources.csv. Registry seeds are additive. Removing a CSV entry does not purge stored jobs. Use a separate fresh database if rebuilding the registry. The worker also seeds a www homepage and sitemap.xml per university. These guesses can fail. Directory leads, guessed pages and individual programmes are not accreditation claims.

Jobs are unique by URL. Requests rotate across institutional domains, favoring least recently reached institutions. Each invocation takes a bounded batch. Newly discovered URLs enter the next batch. Up to 250 relevant links per page and four levels are retained. HTML, ordinary XML sitemaps and text PDFs are supported. Compressed sitemaps, JS-only directories, unlinked programmes and titles missing a degree designation can be missed. Fetch failures retry after 2 hours, doubling up to a week. The next successful snapshot clears the error. Due intervals are 12 hours for active funding keywords, daily for other funding, 72 hours for programmes and admissions, weekly for catalogues and sitemaps, and 30 days for directories. Intervals only apply when the worker runs.

The local catalogue imports matching pages from private/last-pages.json as historical observations. Cached and overdue records can appear as leads. Positive decisions require current, reviewed evidence. Explicit programme names near funding language are shown as possible references only. Add reviews as described in README.md. Past ISO deadlines remain visible as historical leads, without predicting reopening. Each observation keeps up to 250,000 characters. Monitor disk usage as history grows.

## Optional Supabase PostgreSQL

SQLite private/catalogue.db is the default. For an existing Supabase project use a direct or session pooler PostgreSQL URI and a dedicated role with permission to create and own the scholarship_private schema. Keep this schema outside exposed API schemas. Use a URL-encoded password. Store the URI only in the ignored .env, with file mode 600. For a private CA set PGSSLROOTCERT to its absolute certificate path. The driver requires TLS with hostname verification. Use the hostname covered by the certificate.

```sh
set -a
source .env
set +a
.venv/bin/python finder.py coverage --supabase
.venv/bin/python finder.py coverage --supabase --live --budget 25
```

The first command creates the schema and tables and seeds the queue. The second stores public URLs, page text, directory leads and crawl metadata remotely. This starts a separate history without uploading local snapshots. The applicant profile, review mappings, match decisions, HTML, text digests and email reservations stay local. No REST key is needed. Omitting --supabase returns to SQLite. No account, cloud database or deployment was provisioned.

## Optional local extraction

With an already installed offline Ollama model, append --ollama MODEL_NAME to a live coverage command. Only the first 10,000 characters of public programme, admission or funding pages go to the fixed loopback endpoint. Use an offline-only server with cloud features disabled. Only verbatim excerpts are saved to private/suggestions.json for human review. They cannot grant eligibility. No model or server is installed by this project.

## Programme validation

Run `.venv/bin/python finder.py dry-run --validate --live` to check the targeted official pages in verification.py without search, mail or cloud writes. Omit --live to replay private/validation-pages.json. The dashboard and coverage.txt separate validated programmes from rejected events, notices and calls. See private/programme-checks.json for per-page fields, discarded mentions and unresolved candidates. The historical failed-page count is for the entire queue, separate from this targeted run.

The validation set covers Ghent CSE, Aalto CS and ICT Innovation Data Science, five TUM degree pages and ULB DEAI. New programmes require an official degree heading with admission evidence and field mappings for further verification. A current competition is distinct from a personal match. DEAI checks are specific to the 2027–29 call and fail closed when dates or award wording change. Recurring windows without a year are reported without asserting current intake availability. Evidence older than twelve hours requires refresh. The earlier source-list preview does not do this targeted cross-page pass.

Validation also monitors MAIA through its official admissions and intake-specific grants pages. Scholarship, non-EU self-funded admission and referee deadlines are distinct in private/programme-checks.json. MAIA date-only values use the advertised September start year. A missing referee date stays unverified. DEAI's additional non-EU partial funding referee deadline is separate. Missing DEAI or MAIA evidence raises an alert. The ECB EUR/USD reference rate must be at most seven days old. Fees over the configured cap exclude an application unless a documented exemption is applied. No exchange rate is guessed.

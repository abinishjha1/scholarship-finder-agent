# Scholarship Finder Agent

See [University coverage](COVERAGE.md) for the persistent crawler, dashboard and optional Supabase backend.

Local Python 3.12 scanner for macOS. No account or API key needed. Run in this directory with uv installed. The private profile and databases are ignored by Git. Keep this folder outside synced storage if your Documents folder syncs to iCloud.

```sh
umask 077
uv venv --python 3.12
uv pip sync requirements.txt
mkdir -p private
cp -n profile.example.json private/profile.json
.venv/bin/python -m unittest -v
.venv/bin/python finder.py preview --slot AM
open private/demo.html
cat private/demo.txt
.venv/bin/python finder.py dry-run --live --slot AM
open private/live.html
cat private/live.txt
.venv/bin/python finder.py preview --live --slot PM
```

Both preview and dry-run scan and update history without sending. Read the files directly to preview without changing history. The default scan uses fictional fixtures, see [sample output](sample.txt). Each mode overwrites its latest files and appends snapshots to its own SQLite database. PM emphasizes changes and unresolved items. AM includes all current hits and flags deadlines within 14 days. Comparisons use the last observation per identity. A missing listing never proves closure. Unreviewed headings and excerpt changes can create noise.

## Coverage and evidence

Edit private/profile.json. Citizenship and place of study are independent. Only explicit USD amounts and same-scale GPA minima are evaluated. Other conversions need review. Date-only deadlines retain their date. Use ISO 8601 offsets for exact times or a UTC timezone. No cutoff is assumed.

Check site terms before enabling pages. The 29 starting URLs are candidates, including broad indexes. Some may have moved. Add a country to profile countries and add CSV rows for its official program, award and admissions pages using the same country name. Use final public HTTPS URLs. Remove sites that prohibit monitoring. The scanner checks robots, waits at least two seconds per host, retries a timeout once and follows up to ten relevant same-host links total. It accepts HTML and text PDFs up to 6 MB. For inline JS only, run `.venv/bin/playwright install chromium` and set the third CSV column to yes. Rendering is offline with external resources blocked. Login, CAPTCHA, scanned PDFs and dynamic API catalogs require manual review.

Automatic parsing accepts English and French CS degree headings without funding language. General CS links get first priority in the follow-up queue. The latest public text snapshot and discovery audit are in private/last-pages.json and private/audit.json. It can miss split headings or combine nearby terms. Treat automatic fields as leads. A checked page means readable content, never exhaustive country coverage.

**Strong matches require local human-reviewed mappings.** Create private/reviews.json using [the fictional mappings](fixtures/reviews.json) as a schema. Start with an empty JSON array. Use one entry per program, intake and award route. Supply normalized facts and bind each to a verbatim excerpt and final registered URL under quotes. The sample strings in finder.py assess are the supported vocabulary. For example use full tuition or full tuition + stipend, and use partial for partial awards. Use ? for uncertainty. Preserve original dates and currencies in quotes. Include a scope quote explicitly naming the programme, award and intake together. A generic funding page is insufficient. For a PhD include explicit admission without a master and funding for that route, using extra quote keys for separate pages. Use master required to exclude. Verify the current call, country, institution recognition, graduation year restrictions, all other conditions, English waiver and applicability to this applicant before mapping. Reassess mappings after profile edits. Only include eligible tracks from mixed calls.

The worker checks quote presence with whitespace normalization, not meaning. It trusts the reviewer's interpretation. A changed quote suppresses that review until updated. Added restrictions elsewhere may escape detection. Never rely on a digest alone. No application submission, document upload, model provider or university contact is implemented.

## Optional keys and test delivery

Copy .env.example to .env locally, restrict permissions and edit with quoted shell values. Use a verified Resend sender and one bare recipient address. Never commit secrets.

```sh
cp -n .env.example .env
chmod 600 .env
set -a
source .env
set +a
.venv/bin/python finder.py dry-run --live --search
# Only the next command sends an actual fictional test email
.venv/bin/python finder.py send-test
```

Brave receives up to ten university-domain searches defined in discovery.py. Six target general CS titles and four target associated funding. Registered hosts can enter the follow-up queue. Other results remain unverified leads for manual registry review. No paid fallback. Missing keys or quota leave registry monitoring active. Test delivery reserves a hash of recipient, IST date and slot in private/demo.db before posting. An uncertain failure also blocks retries for that slot. Check the provider before another slot. Keep the database intact.

## Optional scheduling

After checking previews and testing delivery, use a user LaunchAgent for **local previews only**. Match the profile slots (09:00 and 19:00 by default) to the Mac's local clock, converting from IST if necessary. The evening boundary selects PM. Save this example as ~/Library/LaunchAgents/local.scholarship.plist with your absolute paths. macOS may require access to Documents.

```xml
<plist version="1.0"><dict>
<key>Label</key><string>local.scholarship</string>
<key>WorkingDirectory</key><string>/Users/YOUR_NAME/Desktop/Scholarship Finder</string>
<key>ProgramArguments</key><array>
<string>/Users/YOUR_NAME/Desktop/Scholarship Finder/.venv/bin/python</string>
<string>finder.py</string><string>preview</string><string>--live</string>
</array>
<key>StartCalendarInterval</key><array>
<dict><key>Hour</key><integer>9</integer><key>Minute</key><integer>0</integer></dict>
<dict><key>Hour</key><integer>19</integer><key>Minute</key><integer>0</integer></dict>
</array></dict></plist>
```

Load with `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.scholarship.plist`. Unload with `launchctl bootout gui/$(id -u)/local.scholarship`. Sleep, lost connectivity or power-off can delay or prevent runs. No automatic email is enabled. For future off-Mac use, a private GitHub Actions workflow could schedule the same commands at 03:30 and 13:30 UTC, inject private settings from secrets, disable public logs of results, serialize runs and restore encrypted durable history. This would move private data off the Mac and requires a separate decision.

## Desktop dashboard

Double-click Start Scholarship Finder.command on macOS. Keep the Terminal window open while using the localhost dashboard. Close it with Control-C. The first launch uses uv to set up Python 3.12 if the environment is absent. A local copy of the editable profile belongs at private/profile.json. Keep the folder out of iCloud Desktop sync if local-only storage is essential.

Refresh sources runs the autonomous portal crawler (24 pages), a university queue batch (12 pages) and targeted verification. Run only one dashboard at a time. The dashboard never sends mail. It uses the local SQLite databases. Application progress is manual and saved in private/applications.db keyed by programme, URL and known intake. Unknown intakes share progress until identified. The tracker supports notes and stages and never submits a form.

The evidence score is a heuristic, not an acceptance probability. The review pane shows the components. Confirmed funding contributes 35 points, subject 15, admission 10, fee 15, MOI evidence 10 and reviewed eligibility 15. Exclusions score zero. Deadlines show past and upcoming dates in separate filters. Date-only cutoffs do not establish a precise time.

The scout follows relevant same-host links from portals.csv independently of the university registry. Leads and their last checked dates are saved in private/scout.json. It extracts public excerpts and can miss context, contradictory terms or JS-only results. PhD leads require separate evidence of bachelor entry and funding. Review before promoting a new candidate to targeted validation. No search key is required.

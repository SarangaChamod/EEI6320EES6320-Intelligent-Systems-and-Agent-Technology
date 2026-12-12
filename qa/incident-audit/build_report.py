"""Render the initial audit archive; the re-audit builder writes the current report."""
import json,html,collections,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
read=lambda f:json.loads((OUT/f).read_text(encoding='utf8'))
api=read('api-results.json');integrity=read('integrity-results.json');env=read('environment-results.json');live=read('live-after.json')
manual=[]
def m(id,description,expected,actual,status='PASS'):
    manual.append(dict(id=id,description=description,expected=expected,actual=actual,status=status))
m('UI-01','Initial incident page','Empty state when DB empty','No incidents reported yet.; API list []')
m('UI-02','Open / cancel / reopen create dialog','Open and close without writing; fresh defaults','Location empty on reopen; defaults Flood, first district Colombo, High, zero counts')
m('UI-03','Required location','Native validation prevents empty submit','validationMessage: Please fill out this field.; dialog remained open')
m('UI-04','Every create control','Selectors and numeric/text inputs accept values','Selected Gampaha; entered QA Browser Ragama, 350 affected, medical 4, vulnerable 12, description; POST succeeded')
m('UI-05','Creation success and list','New row appears after save','Incident created successfully.; row #1, Flood, Gampaha, High, 350, Open')
m('UI-06','Details fields','Correct ID, district, location, severity, counts, status, description, risk and reported time','Viewed #1; counts 350/4/12; description and risk 57/100 present; created/updated timestamps and priority_level are not shown')
m('UI-07','Populate edit','All existing editable values preserved','Gampaha selected; counts 350/4/12; description retained')
m('UI-08','Save edit and preserve other fields','New location/status, unchanged counts/description','QA Browser Kelaniya / Responding saved; SQLite retained 350/4/12 and description')
m('UI-09','Whitespace location validation feedback','Readable field error in open dialog','[object Object] appeared in role=alert outside dialog, under blurred overlay','FAIL')
m('UI-10','Negative count validation','Reject negative counts','Affected -1 invalid; Value must be greater than or equal to 0.')
m('UI-11','Delete cancellation','Confirm dialog; cancel leaves row','Native confirm detected and dismissed; QA Browser Kelaniya row count remained 1')
m('UI-12','Delete confirmation','Delete selected row only','Confirmed QA Slow Save #3; row disappeared; QA Browser Kelaniya remained')
m('UI-13','Loading with 2-second QA latency','Visible loading state','Loading incidents... visible before list; fault wrapper outside application code')
m('UI-14','Saving with 2-second QA latency','Prevent ordinary duplicate submissions','Saving... button isEnabled=false; exactly one QA Slow Save row in SQLite')
m('UI-15','Real backend outage','Error without misleading empty-state assertion','Failed to fetch AND No incidents reported yet. shown together; actual stored records existed','FAIL')
m('UI-16','Failed create (QA 503)','Useful error visible within form; no write','QA simulated API unavailable text outside dialog; dialog remained open; record not inserted','FAIL')
m('UI-17','Failed update (QA 503)','Useful error visible within form; no write','QA simulated API unavailable outside dialog; record unchanged; dialog remained open','FAIL')
m('UI-18','Failed delete (QA 503)','Visible error; retain record','QA simulated API unavailable shown; #3 retained until successful retry')
m('UI-19','Desktop 1440 x 900','Usable register and controls without page overflow','documentElement.scrollWidth=1440; viewport=1440; rows/actions and form usable')
m('UI-20','Tablet 768 x 1024','Usable form','Two-column form, visible labelled controls, aligned Cancel/Save; screenshot inspected')
m('UI-21','Mobile 390 x 844','Usable form and table access','One-column scrollable modal; Cancel/Save reachable; register has horizontal table scrollbar; screenshot inspected')
m('UI-22','Modal initial keyboard focus','Move focus into modal','document.activeElement remained + Add incident outside role=dialog','FAIL')
m('UI-23','Modal focus confinement and name','Trap focus and expose accessible name','Shift+Tab on Close moved focus to underlying Delete; aria-label and aria-labelledby both null','FAIL')
m('UI-24','Escape dismissal','Escape closes modal','Close dialog locator press(Escape) dismissed dialog; no submission')
m('UI-25','Mobile navigation labels','Meaningful accessible button names at mobile size','DOM snapshot exposed buttons only as symbols: ▦, ⌖, ♧, ⬡, ≡; source hides text and provides no aria-label/title','FAIL')
m('UI-26','Long spaced description','Readable wrapping','1500-character spaced LONG text wrapped; paragraph width=scrollWidth=854')
m('UI-27','Long unbroken description','Readable without horizontal overflow','400 Z characters: paragraph clientWidth=854, scrollWidth=2738; modal gained horizontal scrolling','FAIL')
m('UI-28','Stored HTML/XSS in details','Render as text without executing markup','Literal <img src=x onerror=alert(1)> displayed; imgsInDialog=0; no alert dialog')
m('UI-29','Header New report persistence','New incident saved to same persistent register','QA Global Lost Report returned success toast; absent from register and SQLite; disappeared on refresh','FAIL')
m('UI-30','Reported timestamp stability','Same displayed instant across refresh','Browser-created #1 initially 12:38:52 PM; after GET/reload 7:08:52 AM, same date; UTC suffix lost','FAIL')
m('UI-31','Refresh / navigate away and return','Persistent records reload','QA API Gampaha appeared after refresh; QA API Updated appeared after API edit/restart; navigation reloaded register')
m('UI-32','Production console','No unexpected app errors in normal workflows','No application-origin console errors captured; two unrelated Zotero extension errors excluded; expected fault responses were deliberate')
m('UI-33','Development startup and API','Development server starts and renders QA API data','Disposable source copy served on 3101; GET / 200; register showed #1 and #2; dev error/warn log empty')
m('UI-34','Prototype source comparison','Preserve approved light design language','Compared final Clean light theme overrides, sidebar/cards/teal buttons, scrollable table and responsive form rules with screenshots of running UI; broad visual language preserved')
m('UI-35','Direct browser rendering of prototype file','Open reference for side-by-side visual inspection','Browser policy rejected file: protocol; no bypass attempted; source comparison performed','BLOCKED')
m('UI-36','Missing optional description','Readable fallback','QA Slow Save created with empty description; API accepts optional description; fallback rendering code inspected, not separately opened in browser','NOT TESTED')
m('UI-37','Dialog backdrop dismissal','Close without submitting','Escape, Cancel and Close executed; outside-backdrop click not executed','NOT TESTED')
m('UI-38','Post-delete restart in browser','Deleted records remain absent','After actual API process restart, register showed No incidents reported yet.; live HTTP response 200 []')
(OUT/'browser-observations.json').write_text(json.dumps(manual,indent=2),encoding='utf8')

# Defects are adjudicated separately from exploratory assertions.
bugs=[
('QA-001','High','Configuration / persistence','Working-directory-dependent DB paths split application data',
'From project root and backend directory instantiate Settings() and resolve database_path. Compare the existing three DB inventories and GET http://localhost:8000/api/districts.',
'All supported launch/setup instructions resolve the intended root data/database/disaster_response.db and the seeded districts.',
'Root default resolves root data/database/disaster_response.db; backend default resolves backend/data/database/disaster_response.db; .env.example adds data/app.db. The root file has 5 districts/4 resources; backend duplicate has 0/0; running existing API returned 0 districts.',
'environment-results.json; database-baseline.json; backend/app/core/config.py:11; backend/.env.example:4',
'Relative Path defaults and a conflicting sample environment; shared DB library instead anchors its default to project root. Active file of the pre-existing process was not directly introspected; counts alone do not prove which file it opened.',
'Anchor one canonical absolute path to project root; align sample environment, seeding, API, and documented launch commands.'),
('QA-002','High','Alembic','Fresh migration fails on duplicate incident counter column',
'With a fresh QA-only SQLite URL, run command.upgrade(Config(database/alembic.ini with QA URL), head); repeat against the same QA file. audit_integrity.py performs both calls.',
'Fresh install reaches head; repeating succeeds without changes.',
'Both calls fail OperationalError: duplicate column name: medical_needs.',
'integrity-results.json: MIG-FRESH-1, MIG-FRESH-2; database/migrations/versions/0001_initial_schema.py:14; 0002_incident_management_fields.py:12',
'Revision 0001 calls current Base.metadata.create_all, which already includes counters; 0002 unconditionally adds them again.',
'Make historical revision 0001 immutable with explicit original columns; make the upgrade chain coherent for fresh and legacy databases.'),
('QA-003','High','Alembic transaction lifecycle','Legacy upgrade reports success but schema/revision are not retained',
'Create a legacy QA DB with one incident and no counters; command.stamp(...,0001_initial_schema); command.upgrade(...,head); close and inspect schema and alembic_version.',
'Both counter columns and head revision persist; legacy row remains.',
'Upgrade returned normally but both columns were absent and alembic_version was empty. Existing QA incident was preserved.',
'integrity-results.json: MIG-LEGACY; database/migrations/env.py:28',
'The PRAGMA executed on a SQLAlchemy Connection starts an implicit transaction before Alembic transaction setup. The observed rollback matches the missing persisted version and DDL; transaction ownership is the likely cause, not independently instrumented.',
'Make transaction ownership explicit and verify migrations from a separate reopened connection, including revision stamping and repeatability.'),
('QA-004','High','Frontend integration','Header New report shows success without persistent save',
'On Incident Register click header + New report. Enter QA Global Lost Report, population 25, and a description; submit Run agent assessment ->. Check register, DB, then refresh.',
'Incident is saved to the persistent incident register, or simulation is clearly separated before submission.',
'Success toast Report assessed successfully by all three agents.; persistent table unchanged; SQLite matched 0 rows; report lost on refresh.',
'browser-observations.json: UI-29; live-before.json global_report_rows=0; frontend/app/page.tsx:33,38,40',
'Header opens legacy simulation dialog; submitIncident writes only DashboardPage state. IncidentManagement uses separate API-backed state.',
'Route the incident entry action through the persistent workflow, or label and isolate the simulation so it cannot masquerade as a saved incident. Agent implementation remains outside audit scope.'),
('QA-005','Medium','API update contract','Partial updates rejected; omitted optional fields reset',
'Create counts 4/8, status Responding, title Keep title, description Keep description. PUT only location; then PUT all five required fields with changed location but omit optional fields.',
'Requested audit acceptance: allow one-field update and preserve omitted values.',
'One-field request returned 422. Required-fields-only PUT returned 200 but counters became 0/0, status Open, description null, title regenerated.',
'api-results.json: PUT-02; integrity-results.json: UPDATE-OMITTED; incidents.py:80',
'Update shares IncidentInput with create and uses model_dump including defaults. Conventional full-replacement PUT can justify this behavior; it still fails the explicit omission-preservation acceptance in this audit, and no PATCH endpoint exists.',
'Agree and document replacement versus partial semantics. If omission preservation is required, use a dedicated partial-update schema and only supplied fields, with regression tests.'),
('QA-006','Medium','API validation','Oversized integers cause HTTP 500',
'Submit a valid incident with affected_population=10**30; repeat for district_id, medical_needs and vulnerable_people. GET/PUT/DELETE /api/incidents/1000000000000000000000000000000.',
'Reject out-of-range input with a controlled 4xx response.',
'All oversized integer probes returned 500 with generic Internal server error. Backend trace established OverflowError: Python int too large to convert to SQLite INTEGER.',
'api-results.json: BOUND-affected_population-1000000000000000000000000000000; integrity-results.json: HUGE-*',
'Integer schemas impose lower bounds only; resource identifier parameters have no SQLite-range upper bound; OverflowError is outside SQLAlchemyError handlers.',
'Validate integer bounds before persistence and define appropriate domain limits; bound identifier parameters and normalize client validation failures.'),
('QA-007','Medium','API response validation','Valid maximum inputs generate an invalid title and HTTP 500',
'POST disaster_type of 50 X characters, location of 255 Y characters, other required fields valid, omit title.',
'Valid declared input yields 201 and a title within the response constraint.',
'500 Internal server error; generated title exceeds 200 characters and response validation fails.',
'integrity-results.json: TITLE-GENERATED; incidents.py:31,81',
'Generated fallback combines independently allowed field lengths without enforcing title maximum before response serialization.',
'Bound generated titles and validate derived values before flush/serialization; verify transaction rollback when response validation fails.'),
('QA-008','Medium','Database constraints / availability','Negative stored counters are accepted and break the whole list',
'In an isolated QA DB use the project SQLAlchemy engine to set medical_needs=-5, then vulnerable_people=-5; call GET /api/incidents after each; restore values.',
'DB rejects negative counters consistently with API and reference SQL schema.',
'Writes committed; each resulting list request returned 500 because the response model requires nonnegative counters.',
'api-results.json: DB-NEG-*; integrity-results.json: POISON-*; database/models/incident.py:13; database/schema/tables.sql:19',
'ORM metadata contains checks for affected_population and risk_score only. Reference SQL has counter CHECK constraints that create_all and migration 0002 do not install.',
'Add and migrate equivalent DB constraints, validate existing data safely, and test ORM/DDL parity. Direct SQL corruption was tested only in QA; API itself rejected -1.'),
('QA-009','Medium','API / UI validation parity','API accepts disaster types absent from the UI vocabulary',
'POST a valid body with disaster_type AlienAttack, then lowercase flood.',
'Reject unsupported type or normalize to an agreed supported vocabulary.',
'Both requests returned 201; UI only offers Flood, Landslide, Storm, Other.',
'api-results.json: BOUND-disaster_type-AlienAttack, BOUND-disaster_type-flood; incidents.py:32; incident-management.tsx:21',
'disaster_type is a free string with only blank/length validation. Exact original approved type vocabulary was unavailable; confirmed inconsistency is between the running UI and API.',
'Share a defined type vocabulary or explicitly support arbitrary types throughout the form and detail views.'),
('QA-010','Medium','Frontend error feedback','Validation errors become object text and are hidden by modal',
'Open Add incident, enter three spaces for Location, submit. Also simulate 503 for POST or PUT and submit a valid open form.',
'Readable error inside the modal with actionable field guidance.',
'Whitespace error became [object Object]. The role=alert is outside the modal and visually obscured by overlay; 503 string errors have the same placement.',
'browser-observations.json: UI-09, UI-16, UI-17; frontend/lib/api.ts:17; incident-management.tsx:37',
'apiRequest assumes detail is string; FastAPI returns validation detail arrays. One shared error node is rendered on underlying register.',
'Normalize FastAPI error arrays, show mutation errors within their modal, associate field messages, and clear stale success/error state on workflow transitions.'),
('QA-011','Medium','Timestamps / UI','Reported time shifts by 5 hours 30 minutes after reload',
'Create via browser in Asia/Colombo, open details, reload register, reopen same incident.',
'Same reported instant displayed consistently.',
'QA #1 initially showed 12:38:52 PM; after GET/reload showed 7:08:52 AM. Created response had UTC Z; retrieved SQLite datetime lost timezone.',
'browser-observations.json: UI-30; api-results.json: TIME-02; live-after.json',
'SQLite returns naive datetimes despite DateTime(timezone=True); serialization mixes aware just-assigned values with naive reloaded values; JS parses naive strings as local time.',
'Normalize API timestamps to explicit UTC on every response and use a consistent storage/serialization policy; test non-UTC browsers across create/get/update.'),
('QA-012','Medium','Dialog accessibility','Dialog lacks accessible name, initial focus and focus confinement',
'Open Add incident; inspect activeElement and aria naming; focus Close and press Shift+Tab.',
'Named modal receives initial focus and keeps keyboard interaction inside until dismissed.',
'Focus stayed on underlying Add incident; Shift+Tab reached underlying Delete; aria-label and aria-labelledby were null despite aria-modal=true.',
'browser-observations.json: UI-22, UI-23; frontend/components/ui/dialog.tsx:5,7',
'Custom dialog renders overlay/role and Escape listener without focus handling, inert background, or accessible heading association.',
'Use accessible dialog behavior with heading association, initial focus, focus trap, inert background and focus restoration; retain existing design.'),
('QA-013','Low','Details layout','Unbroken descriptions force horizontal scrolling',
'Set a QA incident description to 400 Z characters through API; refresh and View at 1440x900.',
'Text wraps within details content.',
'Description width=854px but scrollWidth=2738px; dialog developed a horizontal scrollbar.',
'browser-observations.json: UI-27; live-after.json contains the probe description',
'Details text lacks word-breaking/overflow wrapping.',
'Apply safe long-token wrapping to descriptions and other user-controlled text; retest mobile.'),
('QA-014','Low','Mobile accessibility','Collapsed navigation exposes symbols without descriptive names',
'Set viewport 390x844; inspect navigation accessibility snapshot.',
'Each icon-only button retains a readable accessible label.',
'Buttons were named only ▦, ⌖, ♧, ⬡, ≡; visible text is hidden below md and no aria-label/title is supplied.',
'browser-observations.json: UI-25; frontend/components/layout/sidebar.tsx:19',
'Text label uses hidden md:inline; icon remains exposed without an alternative accessible name.',
'Provide stable aria-labels and mark decorative glyphs appropriately.'),
('QA-015','Low','Failure state UX','Unavailable API is also described as an empty database',
'With existing QA incidents stop only QA backend; reload register.',
'Unavailable/error state distinct from verified empty response.',
'Failed to fetch displayed together with No incidents reported yet.; Add incident remained enabled without district data.',
'browser-observations.json: UI-15; incident-management.tsx:32,37',
'Error handler clears loading but leaves initial empty array; empty-state rendering does not exclude errors.',
'Separate error and empty states and offer retry; disable dependent operations when district loading fails.'),
('QA-016','Informational','Raw SQLite helper','Raw connection helper does not enable foreign keys',
'Use backend get_connection against extra-api.db; inspect PRAGMA foreign_keys; temporarily update a QA district reference to 999999, then restore.',
'Project connection helpers consistently enforce relational integrity.',
'PRAGMA foreign_keys=0; invalid district accepted. The ORM engine separately enables FK enforcement and incident API writes use that safe engine.',
'relationship-results.json; backend/app/db/database.py:59',
'initialize_database enables PRAGMA only on one short-lived raw connection; get_connection does not enable it for every new connection.',
'Enable FK enforcement in every raw connection helper before any writes; add coverage. No API-level FK bypass was observed.'),
]
(OUT/'defects.json').write_text(json.dumps([dict(zip(['id','severity','component','title','steps','expected','actual','evidence','cause','recommendation'],b)) for b in bugs],indent=2),encoding='utf8')
def cell(v,maxlen=460):
    s=v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,default=str)
    if len(s)>maxlen:s=s[:maxlen]+' … [full evidence in JSON]'
    return html.escape(s).replace('|','&#124;').replace('\n','<br>')
def matrix(rows,evidence):
    lines=['| Test ID | Test Description | Expected Result | Actual Result | Status | Evidence |','|---|---|---|---|---|---|']
    for r in rows:
        lines.append('| '+' | '.join([cell(r['id']),cell(r['description']),cell(r['expected']),cell(r['actual']),r['status'],f'[{evidence}](qa/incident-audit/{evidence}) — `{r["id"]}`'])+' |')
    return '\n'.join(lines)+'\n'
def title(s):return '\n## '+s+'\n\n'
counts=collections.Counter(b[1] for b in bugs)
text='# Incident Management QA Audit\n\nDate: 2026-12-12 (Asia/Colombo). Auditor: Codex. Scope: Stage 1 Incident Management.\n\n**Overall QA verdict: FAIL.**\n'
text+=title('1. Executive summary')
text+=f'The original suites passed independently: backend **5/5**, database **13/13**, frontend **3/3**. TypeScript and production builds passed (default configuration, isolated QA configuration, then restored default configuration). An additional **{len(api)} API/DB/security probes** and **{len(integrity)} migration/integrity probes** ran, followed by real Chrome workflows against isolated production and development frontends. These results do not establish readiness: **{len(bugs)} unresolved findings** comprise '+', '.join(f'{counts[s]} {s}' for s in ['Critical','High','Medium','Low','Informational'] if counts[s])+'.\n\n'
text+='Principal blockers are split database configuration, broken fresh and legacy Alembic migrations, and the header incident workflow claiming success without persistent storage. Additional failures concern update semantics, numeric boundaries, derived title validation, counter constraints, error messages, timestamps and keyboard accessibility. No fixes or new product features were implemented. Existing application source, prototype and original data were preserved. QA servers were stopped and disposable database/source copies are removed after evidence extraction.\n\n'
text+='Raw exploratory assertions are not identical to confirmed defects: numeric-string coercion and conventional full-replacement PUT semantics have policy ambiguity. Those probes remain recorded honestly; the register explains the acceptance interpretation rather than turning every failed strict expectation into a security claim.\n'
text+=title('2. QA scope and acceptance basis')
text+='Covered all six reported API paths, create/list/detail/update/delete, districts, SQLite relationships and migrations, restart persistence, validation bypass attempts, safe injection probes, CORS, production/development startup, responsive forms, keyboard navigation, error states, build and test execution. No production records were mutated, no destructive penetration or denial-of-service test was run, and agent/resource features were not implemented.\n\n'
text+='Acceptance basis: the supplied EXTREME QA AUDIT request, recovered `.plan`, source and reference prototype. The original separate Task 1 request was not present as a standalone artifact; no missing business rule is invented. Optional descriptions/zero affected population, duplicate POST behavior, arbitrary disaster-type policy and strict numeric-string policy are called out where interpretation matters. Browser tests used the same source, with a QA-only external fault wrapper for latency/503 simulation; real outage and process restarts were also executed.\n'
text+=title('3. Environment and architecture')
versions=read('versions.json')
text+='Windows / PowerShell; Python '+versions['python'].split(' (')[0]+'; Node '+env['node_versions']+'. Backend package versions: '+', '.join(k+' '+v for k,v in versions['packages'].items() if k!='alembic')+'. Frontend versions: '+', '.join(k+' '+v for k,v in env['installed_frontend_packages'].items())+'.\n\n'
text+='Alembic was initially absent from the backend venv; the already-declared dependency was installed (Alembic 1.20.1, Mako 1.4.3) solely to execute migration checks. No requirements/lockfile/source changes were made. Existing services on 3000/8000 were left running; the existing API was queried read-only for district count. QA used API 8100, production UI 3100 and disposable-copy development UI 3101; both UI modes communicated with the QA API. Default build was first verified, then rebuilt with NEXT_PUBLIC_API_BASE_URL=http://localhost:8100/api to isolate browser writes. After QA the normal default build was restored successfully so future production starts do not target the stopped QA API. That environment value is compiled into the client build; runtime-only environment changes were not assumed equivalent.\n\n'
text+='| Existing DB | Bytes | Districts | Incidents | Resources | Observation |\n|---|---:|---:|---:|---:|---|\n'
for name,v in read('database-baseline.json').items():
    text+=f'| `{name}` | {v["bytes"]} | {v["counts"].get("districts","—")} | {v["counts"].get("incidents","—")} | {v["counts"].get("resources","—")} | '+('Empty file, no tables' if not v['tables'] else 'Separate SQLite file')+' |\n'
text+='\nAll original DB SHA-256 hashes matched after API testing and during environment verification; final verification is recorded in `cleanup-results.json`. Secrets and private environment values were not read or included. Only database-path and env-file-presence settings were examined. Read-only inventory and config resolution establish duplicate files and conflicting supported paths; the exact open file of the pre-existing 8000 process was not directly introspected.\n\n'
text+='The shared metadata has five expected entity tables. Fresh QA startup created them; existing root DB additionally has an empty alembic_version table. Backend auto-upgrade safely added counters to a preserved legacy QA incident on two startups, while the separate documented initializer did not upgrade an old table. See QA-001 through QA-003 and the migration matrix.\n'
text+=title('4. Backend API test results')
c=collections.Counter(r['status'] for r in api)
text+=f'Additional API harness: {len(api)} recorded probes; '+', '.join(f'{c[s]} {s}' for s in ['PASS','FAIL','BLOCKED'] if c[s])+'. Complete request/response evidence is retained in `qa/incident-audit/api-results.json`. Tables below abbreviate long bodies; no abbreviated field is intended as the full payload.\n\n'
text+='Coverage includes individually missing required fields, empty/blank/null/object/array inputs, all numeric counters, district references, lengths, duplicate requests, response fields, invalid IDs, timestamps, malformed JSON, unexpected content types, mass assignment, delete-repeat/not-found/relationships, CORS and documentation.\n\n'
text+=matrix(api,'api-results.json')
text+='\nThe COERCE numeric-string probes intentionally expected strict JSON integers and received 201. That is an exploratory strictness mismatch, **not an established contractual defect** without an approved strict-type requirement. Boolean acceptance likewise needs a defined type policy; avoid claiming SQL injection or mass-assignment compromise from coercion alone. Supplied protected fields were ignored and risk was recomputed. Duplicate requests created distinct IDs, which is standard POST behavior unless idempotency is required; no accidental browser double-submit was observed.\n'
text+=title('5. Frontend manual/browser results')
text+='Chrome was controlled through the browser tool against actual HTTP services. The following is a saved transcription of the observed DOM, read-only DOM measurements and screenshots inspected in this chat; it is not a browser-generated trace/video archive. Screenshots remain in the chat evidence; standalone screenshots were not exported. Exact relevant observations and reproduction steps are retained for independent reruns.\n\n'
text+=matrix(manual,'browser-observations.json')
text+=title('6. Database integrity and migrations')
text+=matrix(integrity,'integrity-results.json')
text+='\nForeign-key enforcement through the project SQLAlchemy engine passed; invalid references were rejected. The SQLite integrity_check returned ok and foreign_key_check returned no violations. API-side deletion was restricted for BOTH allocation and backup-request relationships, returning 409 and preserving the incident. The raw sqlite helper was a distinct exception (QA-016); SQLite FK enforcement is connection-specific and the safe ORM behavior must not be generalized to every helper. Counters persist on ordinary create/update/restart, but missing DB CHECK constraints permit invalid direct writes and model/API schema disagreement.\n\n'
text+='| Test ID | Test Description | Expected Result | Actual Result | Status | Evidence |\n|---|---|---|---|---|---|\n| DB-BACKUP | Delete incident referenced by backup request | 409; retain incident | 409; subsequent GET 200 | PASS | [relationship-results.json](qa/incident-audit/relationship-results.json) |\n| DB-RAW-FK | Raw helper rejects invalid FK | FK enabled/reject update | PRAGMA=0; invalid reference accepted then restored in QA | FAIL | [relationship-results.json](qa/incident-audit/relationship-results.json) |\n'
text+=title('7. Security and negative testing')
text+='Safe probes used bounded payloads and isolated records. SQL-looking text survived as literal data; tables remained queryable. HTML/XSS text was returned in JSON and rendered as literal text in actual details UI with zero img elements created. No application-origin stack trace, SQL or internal path appeared in the tested HTTP 500 bodies; they returned generic Internal server error. Server-side audit logs did contain diagnostic traces, which is different from exposing them to an API caller.\n\n'
sec=[r for r in api if r['id'].startswith(('SEC-','JSON-','MASS-','CORS-','GET-ID-','LEN-'))]
text+=matrix(sec,'api-results.json')
text+='\nConfigured origin 3100 passed preflight; untrusted HTTPS origin and unconfigured 127.0.0.1 origin were rejected. This proves the tested CORS policy behavior, not authentication or protection from a non-browser HTTP client. No auth/authorization requirement was supplied, so their absence is not promoted into an invented in-scope defect. The direct API bypasses UI disaster-type restrictions and coercion policies; counter lower bounds are enforced at the API boundary. No reflected-HTML endpoint was identified; stored rendering was tested, not a hypothetical reflected-XSS surface.\n'
text+=title('8. Cross-component integration scenarios')
integration=[]
def i(n,d,e,a,s='PASS'):integration.append(dict(id='INT-'+str(n),description=d,expected=e,actual=a,status=s))
i(1,'Create through frontend -> DB','Persist matching values','SQLite #1: QA Browser Kelaniya after edit, 350 affected, medical 4, vulnerable 12; pre-edit browser creation observed')
i(2,'Create through API -> frontend','API row visible after reload','API POST #2 201; browser showed QA API Gampaha')
i(3,'Update through frontend -> DB','Persist changed fields; preserve others','SQLite #1 location QA Browser Kelaniya, Responding, 350/4/12; description unchanged')
i(4,'Update through API -> frontend','Show changed API values on reload','API update #2 200; browser showed QA API Updated in production and development')
i(5,'Delete QA row -> frontend + DB','Selected row absent, unrelated remain','UI deleted #3; SQLite retained #1/#2; final cleanup deleted remaining QA rows only')
i(6,'Restart actual backend process','Create/update/delete persist','Stopped PID 26276 -> restarted PID 19036; rows/edits retained. After deletion, restarted PID 13028; HTTP 200 [] and browser empty')
i(7,'API outage / failed operations','Useful error without data corruption','Real outage showed error + misleading empty state; 503 POST/PUT errors behind modal; failed DELETE preserved row','FAIL')
i(8,'Direct API validation bypass','Reject invalid data with controlled 4xx','Negative counters rejected, but unsupported disaster types accepted and oversized integers returned 500','FAIL')
(OUT/'integration-observations.json').write_text(json.dumps(integration,indent=2),encoding='utf8')
text+=matrix(integration,'integration-observations.json')
text+=title('9. Performance and reliability observations')
perf=next(r for r in api if r['id']=='PERF-01')['actual']
text+=f'Bounded in-process reliability sample: created 60 extra incidents sequentially; final list contained {perf["count"]} QA incidents. Twenty sequential list calls completed, observed median {perf["median_ms"]:.2f} ms and max {perf["max_ms"]:.2f} ms. Real HTTP sample after restart: 15 sequential calls over one httpx client, median {live["median_ms"]:.2f} ms and max {live["max_ms"]:.2f} ms; the first request dominated the maximum. This includes client/network startup and must not be attributed solely to SQL execution.\n\n'
text+='The list endpoint returns the entire collection; pagination/large-scale performance was not specified. Two-second injected latency showed loading and disabled saving controls. Development first compilation was observed at 8.5s and first GET at 9843ms; production builds completed successfully. Sessions are created per request and closed; the source constructs/disposes an engine per request, but no connection leak or memory claim is established without instrumentation. No formal concurrent load, sustained soak, memory profiling, network flapping or browser crash recovery test was performed.\n'
text+=title('10. Defect register and recommended fixes')
text+='All findings remain unresolved; recommendations below are separate from the audit and were not implemented. Severity reflects demonstrated impact in the local university demonstration, not an assumed Internet production deployment.\n\n| Bug ID | Severity | Component | Finding |\n|---|---|---|---|\n'
for b in bugs:text+='| '+ ' | '.join(cell(x) for x in [b[0],b[1],b[2],b[3]])+' |\n'
for b in bugs:
    ident,severity,component,name,steps,expected,actual,evidence,cause,recommend=b
    text+=f'\n### {ident} — {name}\n\n- **Severity / component:** {severity} / {component}.\n- **Reproduction:** {steps}\n- **Expected:** {expected}\n- **Actual:** {actual}\n- **Evidence:** {evidence}. Evidence JSON files are under `qa/incident-audit/`; source paths are project-relative.\n- **Root cause:** {cause}\n- **Recommended fix (not implemented):** {recommend}\n'
text+=title('11. Failed, blocked and unexecuted checks')
text+='Confirmed failures are documented above and in the per-test matrices. Initial attempts were blocked by restricted process launching/temp-file access; reruns outside that restriction completed. The first combined root-level pytest attempt used the wrong import context and failed collection (ModuleNotFoundError: app); corrected independent suite invocations passed. npm forwarding of extra CLI options was incompatible in this environment; standard npm test and direct local Next CLI commands completed. These setup failures are not application test failures.\n\n'
text+='Direct reference-file browser rendering was BLOCKED by browser policy disallowing file: URLs; no alternate surface or indirect serving workaround was used. Source-based comparison and running-app screenshots still proceeded. Optional-description fallback was source-inspected but not independently opened with missing description; backdrop click was not executed. Formal load/soak/memory checks and additional-browser/screen-reader/device testing are NOT TESTED. None of these ancillary gaps overrides the demonstrated FAIL verdict; essential CRUD, integration, restart, API, build and migration checks were executed.\n\n'
text+='Exploratory assertion counts: API '+str(dict(collections.Counter(r['status'] for r in api)))+'; migration/integrity '+str(dict(collections.Counter(r['status'] for r in integrity)))+'; manual '+str(dict(collections.Counter(r['status'] for r in manual)))+'. Counts refer to recorded probes, not distinct defects; security tables repeat selected API rows for navigation.\n'
text+=title('12. Automated results and coverage gaps')
auto=[]
for filename,label in [('backend-tests.xml','Backend'),('database-tests.xml','Database')]:
    root=ET.parse(OUT/filename).getroot()
    for idx,t in enumerate(root.iter('testcase'),1):
        failure=t.find('failure') is not None or t.find('error') is not None
        auto.append(dict(id=f'AUTO-{label}-{idx}',description=t.attrib.get('classname','')+'::'+t.attrib['name'],expected='Pass existing test unchanged',actual=f'{label} test completed in '+t.attrib.get('time','?')+' seconds',status='FAIL' if failure else 'PASS'))
for idx,desc in enumerate(['Dashboard renders existing page','Incident rows from mocked API render','Empty state and required attributes render'],1):
    auto.append(dict(id=f'AUTO-Frontend-{idx}',description=desc,expected='Pass unchanged Vitest test',actual='PASS; 2 files / 3 tests; duration 26.77s',status='PASS'))
for ident,desc,actual in [('AUTO-TypeScript','npm run typecheck','tsc --noEmit exited 0'),('AUTO-Build-default','npm run build with default API base','Next 15.5.29; static pages 4/4; exit 0'),('AUTO-Build-QA','Build with QA API base 8100','Next 15.5.29; static pages 4/4; exit 0; served in real browser'),('AUTO-Build-restore','Restore normal default production build after QA','Next 15.5.29; static pages 4/4; exit 0; default API localhost:8000/api restored')]:
    auto.append(dict(id=ident,description=desc,expected='Exit 0',actual=actual,status='PASS'))
(OUT/'automated-observations.json').write_text(json.dumps(auto,indent=2),encoding='utf8')
text+=matrix(auto,'automated-observations.json')
text+='\nBackend tests exercise one CRUD flow, one small validation test, missing records, health and DB initialization. Their persistence assertion reads the SQLite file header; it does not itself restart a backend. Frontend tests mock fetch and assert rendering/required attributes; they do not submit/create/edit/delete, test server error arrays, keyboard focus, timestamp reloads, slow saves, or connect real API/DB. Database tests cover foundational constraints/relationships/initialization; they missed the new counter constraints and Alembic chain. No prior test was changed to pass. New harnesses expose failures and retain their original strict-probe expectations.\n\n'
text+='Suggested future regression coverage: fresh and legacy Alembic upgrades reopened in new connections; canonical DB resolution from supported launch directories; header entry persistence; explicit update/omission contract; integer/derived-title boundaries; ORM/reference-DDL parity; raw helper PRAGMA; timestamp zone roundtrips; rendered validation errors; modal keyboard behavior; mobile accessible names. Exact test coverage percentage was not rerun; prior 92% claim is not independently reaffirmed.\n'
text+=title('13. Overall verdict and completion evidence')
text+='**FAIL — unresolved High and Medium defects prevent approval for the next development stage.** Ordinary dedicated CRUD works and the existing suites/builds pass, but that is insufficient against the demonstrated migration, configuration, integration, validation and integrity failures. No Critical security exploit, production data loss or SQL injection was demonstrated.\n\n'
text+='Recommended remediation order: canonical database setup; migration chain/transaction correctness; persistent header workflow; update semantics and validation bounds; database constraints/timestamp serialization; form feedback and accessibility. Then rerun the same isolated audit. Do not apply migrations or cleanup commands to original data as part of a fix without a reviewed preservation plan.\n\n'
text+='Evidence index: [API probes](qa/incident-audit/api-results.json), [migration/integrity probes](qa/incident-audit/integrity-results.json), [browser observations](qa/incident-audit/browser-observations.json), [integration observations](qa/incident-audit/integration-observations.json), [database baseline](qa/incident-audit/database-baseline.json), [environment](qa/incident-audit/environment-results.json), [relationship checks](qa/incident-audit/relationship-results.json), [live restart results](qa/incident-audit/live-after.json), [post-delete restart](qa/incident-audit/deleted-after-restart.json), [automated observations](qa/incident-audit/automated-observations.json), [backend JUnit](qa/incident-audit/backend-tests.xml), [database JUnit](qa/incident-audit/database-tests.xml), [cleanup and final preservation checks](qa/incident-audit/cleanup-results.json). Browser screenshots and detailed terminal output are in this chat; JSON observations are the portable record.\n\n'
text+='Reproduction harnesses are QA-only and refuse to overwrite their main fresh databases. From project root use `backend/.venv/Scripts/python.exe qa/incident-audit/audit_api.py` and `... audit_integrity.py`; backend tests run from `backend` and database tests from root. The live harness is explicitly isolated in `serve_qa.py` on 8100; configure frontend API base at build time. `build_report.py` only renders saved evidence and never executes tests. Local transient DBs are deleted after evidence export; do not mistake their absence for original-data cleanup.\n'
(ROOT/'INCIDENT_MANAGEMENT_QA_AUDIT_INITIAL.md').write_text(text,encoding='utf8')
print(json.dumps({'report_bytes':len(text.encode()),'api_probes':len(api),'integrity_probes':len(integrity),'browser_checks':len(manual),'automated_rows':len(auto),'defects':len(bugs),'severity_counts':counts},indent=2))

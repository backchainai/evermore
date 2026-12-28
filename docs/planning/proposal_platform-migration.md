# Proposal: move Profile Writing and Analytics onto Evermore

Status: proposal, not yet accepted. Written 2026-12-28 from a read of the code, data shapes, the live setup, and current Cloudflare documentation. The shelter is the design partner and is not named here.

Evidence tags used throughout: **[code]** read in a repository, **[data]** counted in the project directory, **[live]** read from the running artifact or Cloudflare account on 2026-12-28, **[docs]** current Cloudflare documentation, **[operator]** answered by the operator in this session. Anything else is marked **UNKNOWN**. Repositories: `tools` = the private adoption-tools repository, `evermore` = this repository (public), `project dir` = the private data directory the tools read and write.

## 1. Summary

**Today.** Two pages serve the design-partner shelter. Profile Writing lets volunteers claim a dog and work three steps (filters, photos, description); it keeps their claims, notes, and progress in the artifact's own database: 38 small documents, 15 KB, written by 3 people [live, data]. Analytics gives leadership and intake staff five read-only views and stores nothing shared [code]. Both are single HTML files with all data embedded, built on one Mac by a ten-step `make refresh` that pulls nine sources, makes model calls, and is then published by hand through a Claude Code session [code]. Nothing in the pipeline is multi-shelter: the shelter's values are constants in about twenty places [code].

**Evermore today** is a running prototype, not a foundation for this work: a portal on Cloudflare Pages and two Python services on Cloudflare Containers, backed by an outside Postgres, with email-and-password login, one hard-coded tenant, no shelter or membership table, no user management, and no code that pulls ShelterLuv [code, live]. It uses no D1, R2, queues, schedules, or Cloudflare sign-in [live]. Only the operator uses it [operator].

**Where to go.** A small set of Workers behind Cloudflare Access with Google sign-in. A Core service owns shelters, people, roles, and per-shelter settings. Each outside system sits behind one integration module that pulls on a schedule and stores data in the shape Evermore needs. Profile Writing and Analytics become two apps that read from those modules. Each shelter gets its own D1 database and R2 bucket. Roles live in Evermore only, managed in an admin panel; Google proves who someone is, Evermore decides what they may do.

**Order.** Foundation, then Analytics (nothing to lose), then Profile Writing with its state, then one integration module at a time starting with Pet Data, then the hosted build, which retires the Mac. Until its module ships, each source keeps being pulled on the Mac, and each module exports files in today's shape so the existing, tested pipeline keeps working unchanged.

**Volunteers' work** moves by copying the 38 documents one-to-one into D1, keeping the legacy fields exactly as they are, checking every dog's status with the page's own status code on both sides, and holding the artifact untouched as the way back.

**Biggest risks.** The Adopt-a-Pet pull needs a logged-in browser and can lock the account; Cloudflare's hosted browser always identifies itself as a bot [docs], so this source may stay on the Mac longest. Moving Google data access off the operator's personal login needs someone with admin rights at the shelter. This repository is public, so shelter-identifying values must stay out of it.

**Remaining unknowns** are listed in section 7.6; none blocks the foundation.

## 2. Where we are today

### 2.1 Profile Writing

- **For whom:** every volunteer profile writer. Three people have written state so far [data].
- **What it does** [code: the tools' page package]: tabs for profiles, observations, help, sources. Per dog, a three-step walkthrough (filters, photos, description), a grade and journey panel, photo contact sheets, and copy-to-clipboard requests to staff.
- **What it writes** (the only shared state anywhere in either page):

| Action | Field written |
|---|---|
| Claim or take over a dog | `owner` = user ID |
| Release | `owner` = null |
| Set a step's status | `walk.<step>` = `{status, by, at}`; status is none, progress, waiting, or done |
| Team note | `note`, up to 500 characters |

- **Where:** one collection, one document per dog, keyed `s<ShelterLuv ID>` with an older `p<ID>` fallback. A legacy `steps` object of five ticks is still read to derive status when no `walk` entry exists [code: `assets/scripts/logic/checklist.js:19-29`].
- **Live facts:** 38 documents, 15 KB, default access rules, capabilities are a database plus user profile, shared with named people including guests outside the organization [live]. The latest local backup holds 37 documents: 26 carry an `owner` field (16 claimed), 16 have `walk`, 25 have legacy `steps`, 4 have a note [data].
- **Weak points to carry or fix:** last write wins, no history, `owner` has no timestamp, `note` has no author; permission rules are enforced only in the browser; user IDs are opaque claude.ai IDs with no names or emails stored [code, data].
- **Browser-only state:** remembered view and "seen release" flags in local storage [code]. These will not follow users to a new address.

### 2.2 Analytics

- **For whom:** leadership, intake staff, the operator.
- **What it shows** [code]: Overview (36 months of arrivals, adoptions, dogs in care, returns, foster), Marketing Funnel (three months plus a per-dog table), Capacity (weekly open kennels for 180 days plus a planner), Results (in development), help, sources.
- **Writes nothing shared.** The capacity planner's rows live in the browser's local storage [code].
- **Not aggregate-only:** the embedded data carries dog names and IDs [code], and writers must never see this page [data: project guide]. This drives the role split in section 3.
- **Live facts:** no capabilities, guests outside the organization invited [live].

### 2.3 Data sources

| Source | How it authenticates today | What it yields | Size [data] |
|---|---|---|---|
| ShelterLuv API | API key header | Daily publishable and custody snapshots, identity table, stays, events, descriptions | 52 + 46 snapshots; 151 identities; 2,356 stays for 2,150 animals; 8,552 events |
| Adopt-a-Pet partner stats | Username and password in a real browser (Playwright); one attempt per run because failures can lock the account | Weekly views and clicks per pet | 61 snapshots, 5,475 rows |
| Google Analytics 4 and Search Console | The operator's own Google login file | Page-day traffic and search rows | 57,376 rows, 1,356 pages, since 2025-07 |
| The shelter's volunteer-app Google Sheets and Drive | Same Google login | Walker feedback (names and free text) and media index | 786 feedback rows, 5,205 media rows |
| The shelter's website (WordPress public API) | None | Profile pages for grading | 52 pages current |
| Adopt-a-Pet, Petfinder, Chewy listings | Firecrawl command-line login | Listing links and counts | 50 snapshots |
| Photos | None | Thumbnails | 2,790 cached, 389 currently referenced |
| Hand-kept files | n/a | Kennel capacity, partner names, attribute reviews, example photos | 4 small files |
| Claude API | API key | Profile judge (3 runs per changed page) and Description reader (1 call per changed text) | 662 cached judge results |

All [code: the tools' source modules and grader]. Limits: ShelterLuv allows about 300 calls a minute per key (measured by the operator, not published); a daily pull is about 90 calls and the first history pull about 2,740 [code docs]. A full re-judge of 67 dogs took 201 calls and 21 minutes [code docs].

### 2.4 How it is built and published

1. `make refresh` on the Mac runs ten steps in order: Google pulls, ShelterLuv, volunteer app, Adopt-a-Pet, listings, stay history, read Descriptions, grade, build, capacity report. Each pull runs at most once a day [code: `tools/Makefile:69-92`].
2. The build cuts one template into two pages and embeds the data as inline JSON. Profile Writing is 5.25 MB, 71% of it base64 photos, embedded because the artifact blocks outside image hosts. Analytics is 490 KB. 53 contact-sheet images (7.4 MB) ship beside the page [data, code].
3. Publishing needs an interactive Claude Code session: back up the collection, publish each page to its own artifact, check the document count [code: publish skill].
4. Cadence: 52 pull days in 80 [data].
5. Mac-only pieces: `sips` for thumbnails, the Firecrawl command line, a local browser, an interactive Google login, whole-file JSON state [code].
6. Heavy Python pieces: a survival model (lifelines, pandas, numpy), Pillow, Playwright [code]. Tests: 1,013 Python and 155 JavaScript test functions [code].

### 2.5 What is custom to this shelter

Each becomes a per-shelter setting. Full file list is in the investigation notes; the groups are:

| Group | Examples |
|---|---|
| Identity and addresses | Organization name, website domain and URL patterns, intake-year page naming |
| Shelter system vocabulary | Status names, attribute list, location field, in-state transfer rule, species shown (dogs only on the pages) |
| Account identifiers | Analytics property, search site, sheet IDs and columns, listing-site shelter IDs, postal code |
| Website shape | Page type, section headings, photo host, banner rules |
| Writing standards | Rubric weights and bands, judge prompt, boilerplate and program messages |
| Thresholds | Long-stay days, funnel cut-offs, note counts, capacity percentages, history start date |
| Locale | Time zone |
| Hand-kept facts | Kennel counts, partner names |

Several of these are duplicated between Python and the page's JavaScript [code], so each must have one home after the move.

### 2.6 Evermore's real state

| Fact | Evidence |
|---|---|
| Portal on Cloudflare Pages; two Workers each forwarding to a Python container; last deployed 2026-12-26 | [live] |
| No D1 databases, no KV, no queues, no schedules; Access has no applications and only one-time-PIN login configured; R2 listing was refused to this session | [live] |
| Database and login are an outside Postgres service; login is email and password, no Google | [code] |
| One boolean admin flag; no invite or user-management screen | [code] |
| No shelter, organization, or membership table; every row defaults to one fixed tenant ID; per-shelter settings are not modeled | [code] |
| Pet Data service is a read-only API with nothing that fills it; ShelterLuv exists as notes, not code | [code] |
| The chat service is the only substantial backend and depends on Postgres vector and text search that D1 lacks | [code] |
| A grader service is a health check only | [code] |
| No reference to Profile Writing, Analytics, Google Analytics, or Search Console | [code] |
| Only the operator uses it; it is still in design | [operator] |
| The repository is public; shelter-identifying values must stay out of it | [code] |

Conclusion: nothing in the running Evermore has to be preserved for this migration, and nothing in it yet supplies shelters, roles, admin, or integrations. The chat service is out of scope here and can keep running as it is.

## 3. Where we should go

### 3.1 Services

| Service | Responsibility | Owns |
|---|---|---|
| **Core** | Who is signed in, which shelter, which roles; shelters, people, memberships; per-shelter settings; admin panel; audit log | Core D1 (global) |
| **Pet Data** | ShelterLuv: pull, normalize, keep history; animals, stays, events, descriptions, photos | Shelter D1 tables, shelter R2 |
| **Web Analytics** | Google Analytics and Search Console page-day rows | Shelter D1 tables |
| **Website** | Public profile pages from the shelter's site | Shelter D1 tables, R2 |
| **Field Notes** | The shelter app's sheets and media index | Shelter D1 tables, R2 |
| **Listings** | Partner stats and listing-site presence (Adopt-a-Pet, Petfinder, Chewy) | Shelter D1 tables |
| **Profile Grader** | Judge and Description reader; scores and history | Shelter D1 tables, R2 cache |
| **Profile Writing app** | The writers' page and the worklist: claims, notes, progress | Shelter D1 tables |
| **Analytics app** | The leadership page and its derived models | Shelter R2 (derived datasets) |

Rules for every module:

- One Worker per service, each deployed on its own. Services call each other through service bindings, never over the public internet.
- An integration module is the only code that knows its outside system. It exposes three things: a scheduled `sync`, a run log (when, how many rows, errors), and a typed read interface in Evermore's own terms. Adding a second shelter system later means a second module behind the same read interface, not changes in the apps.
- Only today's systems are built. The read interface is the room left for others.
- During the migration each module also writes an **export in today's file shape** to R2, so the existing pipeline can read it without change (section 5).

### 3.2 Where compute runs

This is expensive to undo, so three options were compared.

| Option | For | Against |
|---|---|---|
| A. Rewrite everything in TypeScript on Workers | One runtime; native D1, R2, schedules | Throws away 1,013 passing Python tests; the survival model has no ready equivalent; long freeze before anything moves |
| B. Lift the whole Python pipeline into one container on a schedule | Fastest way off the Mac | No modules, no multi-shelter; every credential moves to the cloud at once, including the Adopt-a-Pet login |
| C. Workers for serving, state, and each integration pull; the existing Python kept for derivation and the model, run in one container, until a part earns a rewrite | Each step is small and reversible; tests keep their value; modules arrive one at a time | Two languages for a while; a compatibility export per module |

**Recommendation: C.** Pulls are fetch-and-transform work that fits Workers, schedules, and Workflows (steps may wait without limit; CPU per step up to 5 minutes) [docs]. The model, contact sheets, and the build stay in Python, in a container fronted by a Worker, a pattern this account already runs [live].

**What would change this:** if the survival model runs under Python Workers (experiment E10), the container goes away. If the two-language cost bites before the modules are done, switch to B for the remainder. If a second shelter arrives with different systems before the modules exist, finish the module interfaces first.

### 3.3 Data storage

| Kind | Store | Notes |
|---|---|---|
| Shelters, people, memberships, roles, settings, audit | One global Core D1 | Small; read on every request |
| Each shelter's module tables | One D1 database per shelter, tables prefixed by module | Largest table today is 57,376 rows; everything else under 10,000 [data]. D1 allows 10 GB per database [docs] |
| Photos, contact sheets, raw pull snapshots, derived datasets, model cache | One R2 bucket per shelter, prefixes per module | Replaces base64 photos in the page |
| Secrets (API keys, Google credentials) | Worker secrets, named per shelter | Never in D1 or the repository |
| Backups | D1 Time Travel (30 days on the paid plan [docs]) plus a nightly export to R2 | Replaces git commits of data |

Raw snapshots are kept because most sources report only current state; the dated history is not rebuildable [data]. The grader's edit history and the worklist are the two datasets with no source of truth elsewhere.

### 3.4 Keeping shelters apart

| Option | For | Against |
|---|---|---|
| Shared database, `shelter_id` on every row | One migration run; easy cross-shelter queries | One missed filter leaks a shelter's volunteer names; export and delete per shelter are row surgery |
| **A database and bucket per shelter** | Hard wall; per-shelter restore, export, and delete; matches how D1 is meant to scale [docs] | Migrations run once per shelter; adding a shelter means adding bindings and redeploying |
| A whole deployment per shelter | Strongest wall | Operations multiply; no shared admin |

**Recommendation: a database and bucket per shelter**, resolved in one place: Core turns the signed-in person into a shelter, and a single data-access layer hands each request only that shelter's bindings. No module ever picks a database itself.

**What would change this:** more than a few dozen shelters, or a real need for cross-shelter benchmarks, argues for the shared database. Experiment E2 checks the onboarding cost.

### 3.5 Sign-in

| Option | For | Against |
|---|---|---|
| **Cloudflare Access in front, Google as the identity provider** | No sign-in code to write or secure; a Worker reads the verified identity directly [docs]; one-time PIN is already available on the account for later non-Google users [live]; free up to 50 users [docs] | Paid per user past 50 (price not verified); login screen branding is limited; all shelters share one Access organization |
| Evermore runs its own Google sign-in | No seat limit; full control of the screens | Sessions, token checks, and account recovery become Evermore's to build and defend |
| Keep the current outside login service and add Google | Already wired into the prototype | Keeps a dependency outside Cloudflare for the one piece everything relies on |

**Recommendation: Cloudflare Access with Google.** Expected users are under 50 [operator]. Access answers one question only: is this a real Google account from an allowed domain. Evermore answers the rest. Evermore keys people by verified email in its own table, so replacing Access later does not touch roles or data.

- Each shelter's Google Workspace is added as its own identity provider, or all use the generic Google provider with an allowed-domain rule; the generic provider needs no shelter-side admin work [docs].
- A person who passes Access but has no active membership sees a "not yet invited" page and nothing else.
- Magic links and non-Google accounts later: turn on one-time PIN for named emails. No design change.

**What would change this:** sign-ins heading past 50, or a need for public or adopter-facing accounts.

### 3.6 Roles: Google Workspace groups or Evermore only

| Question | Bind Workspace groups to roles | Roles only in Evermore |
|---|---|---|
| Who changes a role | Someone with Google admin or group-manager rights, in Google's console | Any Evermore shelter admin, in the admin panel |
| How fast it takes effect | Up to 24 hours on Google's side, and not until the person's session ends unless it is revoked by hand [docs] | Next request |
| Setup at each shelter | A Workspace super administrator must approve directory access [docs] | None |
| What the admin panel is | A read-only mirror, or it needs write access to the shelter's Google directory | The source of truth; add, invite, remove all work there |
| Shelters without Workspace, or later non-Google users | Cannot be covered | Covered the same way |
| Offboarding | One place: remove from Google | Two places, though a deleted Google account can no longer sign in at all |
| Technical catch | Groups are not in the token by default and are trimmed when large; a second lookup is needed [docs] | None |

**Recommendation: roles only in Evermore.** It is the only option under which the admin panel described in the goal actually does the adding and removing, it takes effect at once, and it works for the next shelter whatever they use. Google stays the proof of identity and the outer gate.

Later, if a shelter asks, add an optional mapping that reads a Workspace group as a suggestion for a role; it layers on top without changing the model.

**What would change this:** the shelter requiring that access be controlled solely from Google, with an administrator willing to own it.

### 3.7 Roles and the admin panel

| Role | Can |
|---|---|
| Platform operator | Everything, all shelters; create shelters; edit settings and secrets |
| Shelter admin | Add, invite, change, and remove people in their shelter; see the audit log |
| Profile writer | Open Profile Writing; claim, note, set progress |
| Analytics viewer | Open Analytics |

Roles are per shelter and can be combined. Writers do not get Analytics, matching today's rule.

Admin panel, first version: list people with role and last sign-in; add a person by email with roles (this is the invite; they then sign in with Google); change roles; deactivate. Every change is written to the audit log. Deactivation is checked on every request, so it is immediate.

### 3.8 Per-shelter settings

The groups in section 2.5 become one settings document per shelter in Core, versioned, read by modules through Core. The first version is edited by the operator, not through a screen. Because `evermore` is public, the shelter's values live only in the database and in a private seed file kept outside that repository; the public code holds neutral defaults and made-up test values.

## 4. What must be built first, and what can wait

### 4.1 Foundation (before anything moves)

| # | Item | Done when |
|---|---|---|
| F1 | Account readiness: confirm the plan, enable R2 if needed, create staging and production | A test Worker reads and writes D1 and R2 in both |
| F2 | Access application with Google sign-in on the Evermore address | An allowed-domain account gets in; any other account does not |
| F3 | Core: shelters, people, memberships, roles; the request context every service uses | A service can ask "who, which shelter, which roles" and get a verified answer |
| F4 | Per-shelter database and bucket resolution in one layer | A request for shelter A cannot be handed shelter B's bindings, proven by a test |
| F5 | Admin panel, first version, with audit log | An admin adds, changes, and removes a person without the operator |
| F6 | Settings store with the shelter's values seeded from a private file | Modules read settings from Core; no shelter value in public code |
| F7 | Module contract: schedule, run log, read interface, legacy-shape export | Written down and exercised by one stub module |
| F8 | Deploy path, logs turned on, nightly D1 export to R2, a restore drill | A restore from last night's export has been done once |
| F9 | Front door: one address, routes to each app by path and role | Signed-in users land on the apps their roles allow |

### 4.2 Can wait

- Magic links and non-Google accounts.
- Workspace-group mapping.
- A settings screen for shelter admins; a self-serve way to add a shelter.
- Billing and subscriptions.
- Email notifications for invites (first version: the admin tells the person).
- Anything for the existing chat service, including its database and login.
- Rewriting Python that works.
- Cats on the pages, a second shelter system, cross-shelter reporting.
- Live push updates in Profile Writing if polling proves enough (E5).

## 5. Order of moves

Principle: every move has a shadow period where old and new run side by side on the same inputs, a single switch, and a way back that needs no data repair.

| # | Move | Needs | How we know it is right | Switch | Way back |
|---|---|---|---|---|---|
| 0 | Foundation | Section 4.1 | Each "done when" | n/a | Nothing depends on it yet |
| 1 | **Analytics page** | F1-F9; the Mac build gains a second output: page assets and the data file to R2 | Same build feeds both; data file identical byte for byte; layout check at phone, tablet, laptop; a writer account is refused | Give leadership the new address; artifact stays current for two weeks, then is frozen with a pointer | Keep publishing to the artifact; nothing to restore |
| 2 | **Profile Writing page and worklist** | Move 1; worklist tables and API; photos and contact sheets served from R2; people mapped (section 6) | Section 6 checks; the page's 155 JavaScript tests pass against the new store; two writers try it on staging data | Freeze, final copy, verify, new address (section 6) | Artifact database untouched; reverse export if work was done after the switch |
| 3 | **Pet Data module** (ShelterLuv) | ShelterLuv key as a secret; schedule; legacy-shape export | Shadow for a week: module export and Mac pull from the same day differ only in pull time | The Mac pipeline reads the module's export in place of its own pull | Flip the pipeline back to its own pull; daily stamps already allow it |
| 4 | **Web Analytics module** | A Google credential not tied to a person (U3) | Same shadow diff, including the 14-day rewrite window | As move 3 | As move 3 |
| 5 | **Website and Profile Grader modules** | Claude key through the existing AI gateway; judge cache moved to R2 | Same pages give the same deterministic counts; judge results come from the moved cache with zero new calls | As move 3 | As move 3; the grader backup routine stays until this is stable |
| 6 | **Field Notes module** | Same Google credential; the shelter's agreement on where walker names and notes are stored (U8) | Row counts and per-dog note counts match | As move 3 | As move 3 |
| 7 | **Listings module** | Firecrawl over HTTP in place of the command line; Adopt-a-Pet per experiment E8 | Same matches and links for the same day | As move 3. Adopt-a-Pet partner stats may stay a manual upload from the Mac | As move 3 |
| 8 | **Hosted build** | Moves 3-7 exporting; the Python derivation and build in a container on a schedule; apps read module interfaces and derived data from R2 | A week of hosted builds matching Mac builds | Stop running `make refresh` on the Mac | Run it again; exports and inputs are unchanged |
| 9 | Retire the compatibility exports, one module at a time | Apps and derivation read module interfaces directly | Tests | Per module | Re-enable the export |

Notes on the order:

- Analytics goes first because it has no shared state, the smallest audience, and exercises sign-in, roles, and delivery end to end.
- Profile Writing goes second so volunteers move once, early, and the riskiest data (their work) is settled while everything else is still familiar.
- After move 2 both pages are on Evermore. Moves 3-8 change where data comes from, not what users see.
- Pet Data leads the modules because every other source joins on its animal ID [code].
- Move 8 can come earlier if getting off the Mac becomes urgent; only sources whose modules are not ready would still be pulled by hand.
- Code stays in the private `tools` repository until a piece has had its shelter values moved to settings; only then does it go to public `evermore`.

## 6. How claims, notes, and progress survive

**What must survive:** 38 documents [live]; per dog an owner, up to three step entries, legacy ticks, and a note; 3 distinct user IDs [data].

**Design choice: copy, do not convert.** The new worklist stores each dog's document in the same shape, including the legacy `steps` ticks, and the page keeps using its existing status logic. Converting ticks into step statuses during the move would be a second change hidden inside the first.

| Step | What happens |
|---|---|
| 1. Map people | The three opaque user IDs are matched to email addresses by hand, by the operator, and each person confirms their own. An ID that cannot be matched is kept as a named placeholder person, never dropped. |
| 2. Rehearse | Import the latest of the 158 local backups into staging, as many times as needed. No contact with the live artifact. |
| 3. Announce and freeze | Tell writers the time. At the freeze, the operator makes the artifact read-only with a pointer to the new address. This is the one planned publish to the artifact and is done by the operator, not automated. |
| 4. Final copy | Export the collection with each document's ID, version, and last-updated time, using the existing backup routine. |
| 5. Import | One row per document into the shelter's D1: animal ID from the key (`s` or `p` form), owner as a person, note, the three step entries, legacy ticks verbatim, plus the original document kept whole in an import table. |
| 6. Verify | See below. Any mismatch stops the switch. |
| 7. Switch | Writers get the new address. |
| 8. Hold | The artifact and its database are left intact for two weeks. |

**Checks at step 6:**

- Document count in equals row count out.
- For every dog, the status of each of the three steps, computed by the page's own status code from the old document and from the new API's answer, is identical.
- Count of claimed dogs matches; every note is equal byte for byte.
- Completion dates used by the Results view are equal.
- Each mapped person, signed in on the new site, sees their own claims under "Claimed by me".

**Behaviors the new store must reproduce** [code]: a status write merges into `walk` without wiping the other steps; a claim overrides the current holder; writes to an adopted dog are refused, now on the server as well as in the page; a failed write is undone in the page.

**Added from day one, without changing behavior:** an append-only log of every write (who, when, what changed). It supplies the history, claim times, and note authorship the artifact never had, and is the audit trail if anything is disputed.

**Way back:** before the hold ends, returning means pointing writers at the artifact again. If work was done on Evermore after the switch, a reverse export writes the documents back in their original shape, which is cheap because the shape never changed.

**What does not carry over:** each browser's remembered view and "seen release" flag, and the Analytics capacity planner's rows, because they live in the browser under the old address. Users are told; planner rows are re-entered.

**Interim detail:** today's build reads completion dates from the newest backup [code]. From move 2 until move 8, the worklist writes an export in that backup shape so the Mac build keeps working.

## 7. Open questions, risks, experiments

### 7.1 Risks

| Risk | Why it matters | Handling |
|---|---|---|
| Adopt-a-Pet login from the cloud | Needs a real browser; repeated failures can lock the account; Cloudflare's hosted browser always identifies as a bot [docs] | Move it last; test only public pages first (E8); accept a manual upload from the Mac as the steady state if needed |
| Google access tied to one person | The pulls use the operator's own login; a hosted pull needs a credential that is not a person | Ask the shelter for a service account with read access (U3); until then Web Analytics and Field Notes stay on the Mac |
| Shelter identity in the public repository | The repository is public; old history and new code could both carry shelter-identifying values | Decide on a history rewrite separately; keep all the shelter values in settings and private seeds; add a check that fails a pull request containing the shelter's names |
| Volunteer names and free text in the cloud | Walker feedback names people [data] | Get the shelter's agreement first (U8); the page keeps showing counts only; create the database in the US jurisdiction [docs] |
| Two copies of logic | Thresholds and the stay model exist in Python and JavaScript [code] | Each setting gets one home in Core; the model keeps its existing cross-check test |
| Losing the dated history | Sources report current state only | Raw snapshots go to R2 from each module's first day; the git history of the project dir is kept as the archive of everything before |
| Scope pull from the existing prototype | Its chat service needs Postgres features D1 lacks | Out of scope; it keeps running unchanged |
| Access seat growth | Free tier ends at 50 | Email-keyed people table makes the identity layer replaceable |
| Unpublished ShelterLuv limits | About 300 calls a minute is a measurement; one endpoint has started refusing | Throttle as today; module run log raises a failure the same day |

### 7.2 Experiments (each under a day, none touches the live artifact or runs a real pull)

| # | Experiment | Settles |
|---|---|---|
| E1 | A test Worker with static files and one service binding behind Access with Google; read the identity in each | Whether identity reaches static assets and bound services, which the documentation flags as limited |
| E2 | Two per-shelter databases with one migration set and one resolver | Onboarding cost and whether the wall holds under test |
| E3 | Serve the current Analytics build from R2 behind Access | Load time and whether anything in the page assumed the artifact |
| E4 | Import a local checklist backup into a local D1 and run the status parity check | That section 6 works before any freeze |
| E5 | Profile Writing against a polled API at a few seconds' interval, two browsers | Whether live push is needed at this team size |
| E6 | Run only the build and model steps in a container against a copy of the project dir, no pulls | Run time and memory, which are unmeasured today |
| E7 | Read one day of analytics data with a non-personal Google credential | That U3's answer actually works |
| E8 | Open Adopt-a-Pet's public shelter page from Cloudflare's hosted browser, no login | Whether the site serves it at all; a login test happens only as one coordinated attempt afterward |
| E9 | The roughly 90-call ShelterLuv daily pull from a Worker into staging, compared with the same day's Mac pull | Module feasibility and the shadow-diff method |
| E10 | Load the survival-model libraries under Python Workers | Whether the container is needed at all |

### 7.3 Decisions already made in this plan, and what would reverse them

| Decision | Reverse if |
|---|---|
| Workers for serving and pulls, Python kept in a container | E10 succeeds (drop the container), or the two-language cost stalls the modules |
| A database and bucket per shelter | Dozens of shelters, or cross-shelter reporting becomes a goal |
| Cloudflare Access with Google | More than 50 sign-ins, or public accounts |
| Roles only in Evermore | The shelter requires Google to be the single place access is controlled |
| Copy worklist documents unchanged | Never during the move; convert later, behind the write log |

### 7.4 Questions for the operator later (none blocks the foundation)

- Which address volunteers should use, and whether each shelter gets its own.
- Whether to rewrite the public repository's history.
- How long the artifacts stay after each switch (this plan assumes two weeks).

### 7.5 Answered in this session

- Expected sign-ins in the first year: under 50.
- Users of the live Evermore portal: the operator only; it is still in design.

### 7.6 Remaining unknowns

| # | Unknown | Changes |
|---|---|---|
| U1 | Whether R2 is enabled on the account (listing was refused to this session) | F1 only |
| U2 | The account's plan and subscriptions (refused to this session); containers imply the paid Workers plan | F1 only |
| U3 | Who administers the shelter's Google Workspace and analytics property, and whether they will grant a service account read access to Analytics, Search Console, and the sheets | When moves 4 and 6 can happen |
| U4 | Whether every current writer already has a shelter Google account | Timing of move 2 |
| U5 | Whether Adopt-a-Pet can be reached from Cloudflare without risking the account | Whether move 7 automates partner stats |
| U6 | The exact people each artifact is shared with (guests outside the organization are invited to both) | The invite list for moves 1 and 2 |
| U7 | End-to-end refresh time and peak memory | Container size in move 8 |
| U8 | The shelter's position on storing walker names and note text in Cloudflare, and the terms of the outside dataset's data-use agreement | Moves 6 and 8 |
| U9 | Access price per user beyond 50 | Only if growth is expected |
| U10 | Whether identity is available to static assets and bound services as needed | F2, F9 (E1) |
| U11 | Whether the survival model runs under Python Workers | Move 8 (E10) |
| U12 | Whether the worklist has changed since the last local backup (live shows 38 documents, the backup 37) | Nothing; the final copy is taken at the freeze |
| U13 | Whether the ShelterLuv key's rate limit is shared with other users of the same key | Throttle setting in move 3 |
| U14 | Whether Firecrawl's HTTP service gets past Petfinder's bot defense any better than today's one-in-three misses | Quality of move 7 |
| U15 | The second shelter's systems | Nothing now; no assumption is built in |
| U16 | Whether the prototype's Pet Data service works in production (code reading suggests signed-in requests fail) | Nothing; it is replaced |

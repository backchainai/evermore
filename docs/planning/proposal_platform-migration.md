# Proposal: move Profile Writing and Analytics onto Evermore

Status: the operator's working plan. The decisions in section 7.3 are made; implementation has not started. The shelter is the design partner and is not named here.

Version 2, 2026-12-28. Evidence tags: **[code]** read in a repository, **[data]** counted in the project directory, **[live]** read from the running artifact or Cloudflare account, **[docs]** Cloudflare's or Firecrawl's own documentation read on 2026-12-28, **[operator]** decided or answered by the operator. Anything else is marked **UNKNOWN**. Repositories: `tools` = the private adoption-tools repository, `evermore` = this repository (public), `project dir` = the private data directory the tools read and write.

**What changed from version 1** [operator]:

- Google groups now decide both who a user is and what they may do. Evermore only maps groups to roles.
- AI work runs on Cloudflare's AI layer. The operator alone sets models and effort, for every shelter.
- Every pull is cache-first, and can run on a schedule or on demand.
- Firecrawl is a valid tool where it fits better; Cloudflare is the bias, not a rule.
- Leaving the outside Postgres service is now part of the plan.
- Each component names the Cloudflare product considered first (section 3.9).
- Each shelter has its own address under `backchain.app`, and that address maps to a deployment (section 3.10).
- The rubric, its weights, and the judge prompt are the operator's for every shelter, for now.
- The prototype's outside database is to be shut down now, not kept until chat is rebuilt.

## 1. Summary

**Today.** Two pages serve the design-partner shelter. Profile Writing lets volunteers claim a dog and work three steps (filters, photos, description); it keeps their claims, notes, and progress in the artifact's own database: 38 small documents, 15 KB, written by 3 people [live, data]. Analytics gives leadership and intake staff five read-only views and stores nothing shared [code]. Both are single HTML files with all data embedded, built on one Mac by a ten-step refresh over nine sources, and published by hand [code]. The shelter's values are constants in about twenty places [code].

**Evermore today** is a running prototype: a portal on Cloudflare Pages, two Python services on Cloudflare Containers, an outside Postgres service for data and login, one hard-coded tenant, no shelters, roles, or admin screen, and no code that pulls ShelterLuv [code, live]. Only the operator uses it, and it is still in design [operator]. Nothing in it needs preserving.

**Where to go.** Workers behind Cloudflare Access, signing in with each shelter's Google Workspace. Membership of the shelter's Google groups (for example "Evermore Profile Writers", "Evermore Admins") sets each person's role; Evermore holds only a group-to-role mapping per shelter. Each outside system sits behind one integration module that checks cheaply whether anything changed before it pulls. AI jobs run on Cloudflare's AI layer with models and effort set by the operator. Each shelter gets its own address under `backchain.app`, its own deployment, and its own D1 database, R2 bucket, and search instance. The outside Postgres service goes away, starting now.

**Order.** Foundation, Analytics, Profile Writing with its state, then one integration module at a time starting with Pet Data, then the hosted build that retires the Mac, then the chat feature rebuilt on Cloudflare AI Search. Until its module ships, each source keeps being pulled on the Mac.

**Volunteers' work** moves by copying the 38 documents one-to-one into D1 with legacy fields unchanged, checking every dog's status with the page's own code on both sides, and holding the artifact untouched as the way back.

**Biggest risks.** Role changes made in Google can take up to 24 hours to reach Evermore unless the person is signed out [docs]. Group-based sign-in needs a Workspace super administrator at each shelter [docs]. The Adopt-a-Pet pull needs a kept login session and must never retry a failed login. Whether Claude's structured output passes through Cloudflare's binding is unconfirmed [docs]. This repository is public, so shelter-identifying values must stay out of it.

**Remaining unknowns** are in section 7.5. None blocks starting the foundation.

## 2. Where we are today

### 2.1 Profile Writing

- **For whom:** every volunteer profile writer. Three people have written state so far [data].
- **What it does** [code]: tabs for profiles, observations, help, sources. Per dog, a three-step walkthrough, a grade and journey panel, photo contact sheets, and copy-to-clipboard requests to staff.
- **What it writes** (the only shared state in either page) [code]:

| Action | Field written |
|---|---|
| Claim or take over a dog | `owner` = user ID |
| Release | `owner` = null |
| Set a step's status | `walk.<step>` = `{status, by, at}`; status is none, progress, waiting, or done |
| Team note | `note`, up to 500 characters |

- **Where:** one collection, one document per dog, keyed `s<ShelterLuv ID>` with an older `p<ID>` fallback. A legacy `steps` object of five ticks is still read to derive status when no `walk` entry exists [code].
- **Live facts:** 38 documents, 15 KB, default access rules, shared with named people including guests outside the organization [live]. The latest local backup holds 37 documents: 26 carry an `owner` field (16 claimed), 16 have `walk`, 25 have legacy `steps`, 4 have a note [data].
- **Weak points:** last write wins, no history, `owner` has no timestamp, `note` has no author; rules are enforced only in the browser; user IDs are opaque claude.ai IDs with no names or emails [code, data].
- **Browser-only state:** remembered view and "seen release" flags [code]. These will not follow users to a new address.

### 2.2 Analytics

- **For whom:** leadership, intake staff, the operator.
- **What it shows** [code]: Overview (36 months of arrivals, adoptions, dogs in care, returns, foster), Marketing Funnel, Capacity (weekly open kennels for 180 days plus a planner), Results (in development), help, sources.
- **Writes nothing shared.** The planner's rows live in the browser [code].
- **Carries dog names and IDs**, and writers must never see it [code, data]. This is why Analytics needs its own group.

### 2.3 Data sources

| Source | How it authenticates today | What it yields | Size [data] |
|---|---|---|---|
| ShelterLuv API | API key header | Daily publishable and custody snapshots, identity table, stays, events, descriptions | 52 + 46 snapshots; 151 identities; 2,356 stays for 2,150 animals; 8,552 events |
| Adopt-a-Pet partner stats | Username and password in a real browser; a saved session is reused; one login attempt per run | Weekly views and clicks per pet | 61 snapshots, 5,475 rows |
| Google Analytics 4 and Search Console | The operator's own Google login | Page-day traffic and search rows | 57,376 rows, 1,356 pages, since 2025-07 |
| The shelter's volunteer-app Google Sheets and Drive | Same Google login | Walker feedback (names and free text) and media index | 786 feedback rows, 5,205 media rows |
| The shelter's website (WordPress public API) | None | Profile pages for grading | 52 pages current |
| Adopt-a-Pet, Petfinder, Chewy listings | Firecrawl command-line login | Listing links and counts | 50 snapshots |
| Photos | None | Thumbnails | 2,790 cached, 389 currently referenced |
| Hand-kept files | n/a | Kennel capacity, partner names, attribute reviews, example photos | 4 small files |
| Claude API | API key | Profile judge (3 runs per changed page) and Description reader (1 call per changed text) | 662 cached judge results |

All [code]. ShelterLuv allows about 300 calls a minute per key (measured, not published) [code docs].

### 2.4 How it is built and published

1. `make refresh` on the Mac runs ten steps in order; each pull runs at most once a day, gated by a stamp file [code].
2. The build cuts one template into two pages with data inline. Profile Writing is 5.25 MB, 71% of it base64 photos. Analytics is 490 KB. 53 contact sheets (7.4 MB) ship beside the page [data].
3. Publishing needs an interactive Claude Code session [code]. Cadence: 52 pull days in 80 [data].
4. Mac-only pieces: `sips` for thumbnails, the Firecrawl command line, a local browser, an interactive Google login, whole-file JSON state [code].
5. Heavy Python pieces: a survival model (lifelines, pandas, numpy), Pillow, Playwright. Tests: 1,013 Python and 155 JavaScript test functions [code].

### 2.5 What is custom to this shelter

| Group | Examples |
|---|---|
| Identity and addresses | Organization name, website domain and URL patterns, page naming |
| Shelter system vocabulary | Status names, attribute list, location field, in-state transfer rule, species shown |
| Account identifiers | Analytics property, search site, sheet IDs and columns, listing-site shelter IDs, postal code |
| Website shape | Page type, section headings, photo host, banner rules |
| Shelter wording | Program messages, boilerplate lists |
| Thresholds | Long-stay days, funnel cut-offs, note counts, capacity percentages, history start date |
| Locale | Time zone |
| Hand-kept facts | Kennel counts, partner names |

Several are duplicated between Python and the page's JavaScript [code]; each gets one home.

**Not per shelter** [operator]: models, effort, the rubric, its weights, and the judge prompt. They define the application's quality and belong to the operator for every shelter, for now. Program messages and boilerplate lists stay per shelter.

### 2.6 Evermore's real state

| Fact | Evidence |
|---|---|
| Portal on Cloudflare Pages; two Workers each forwarding to a Python container; last deployed 2026-12-26 | [live] |
| No D1, KV, queues, or schedules; Access has no applications and only one-time-PIN login configured | [live] |
| Data and login are an outside Postgres service; login is email and password | [code] |
| One boolean admin flag; no user management | [code] |
| No shelter or membership table; every row defaults to one fixed tenant ID | [code] |
| Pet Data is a read-only API with nothing that fills it; ShelterLuv exists as notes only | [code] |
| The chat service uses Postgres vector and text search and a heavy Python document parser | [code] |
| Only the operator uses it; still in design | [operator] |
| The outside Postgres service has been expensive; the operator wants off it | [operator] |
| The repository is public; shelter-identifying values must stay out of it | [code] |

## 3. Where we should go

### 3.1 Services

| Service | Responsibility | Built on |
|---|---|---|
| **Front door** | The only Worker on a shelter's public address. Confirms the Access sign-in, reads the person's Google groups, resolves roles, then calls the right service | Worker (no static assets), KV |
| **Core** | Group-to-role mapping, shelter settings, admin panel, audit log | Worker, shelter D1 |
| **Operator registry** | Which shelters exist, their addresses, and the version each runs | A small global D1, operator only |
| **Pet Data** | ShelterLuv: animals, stays, events, descriptions, photos | Worker, Workflows, shelter D1, R2 |
| **Web Analytics** | Google Analytics and Search Console page-day rows | Worker, Workflows, shelter D1 |
| **Website** | Public profile pages from the shelter's site | Worker, Workflows, shelter D1 |
| **Field Notes** | The shelter app's sheets and media | Worker, Workflows, shelter D1, R2 |
| **Listings** | Partner stats and listing-site presence | Worker, Workflows, Firecrawl, shelter D1 |
| **Profile Grader** | Judge and Description reader; scores and history | Worker, Workflows, AI layer, shelter D1, R2 |
| **Profile Writing app** | The writers' page and the worklist | Worker with static assets, shelter D1 |
| **Analytics app** | The leadership page and its derived models | Worker with static assets, R2; Python in a Container for now |
| **Chat** (later) | Question answering over a shelter's documents | Agent, AI Search |

Rules for every integration module:

- It is the only code that knows its outside system.
- It offers four things: `check` (cheap: has anything changed?), `sync` (pull what changed), a run log, and a typed read interface in Evermore's own terms.
- `sync` runs on a schedule or on demand, for the whole source or one animal.
- Only today's systems are built. The read interface is the room left for others.
- During the migration it also writes an export in today's file shape to R2, so the existing pipeline reads it unchanged.

**Why a front door.** A Worker that serves static assets, and any Worker reached through a service binding, does not receive the Access identity [docs]. So one Worker without assets sits in front, confirms identity once, and passes the resolved person and roles to the services as an explicit argument. Services trust only that argument. The shelter is never looked up: it is fixed by which deployment the address points at (3.10).

### 3.2 Sign-in and roles

Decided [operator]: Google groups dictate identity and roles.

**How it works**

1. Each shelter's Google Workspace is added to Cloudflare Access as its own identity provider. The Google Workspace type, not plain Google, is the one that reads groups, and a Workspace super administrator must approve it once [docs]. Several Workspace organizations can sit on one Access setup [docs].
2. The shelter creates its groups in Google. Suggested names: "Evermore Admins", "Evermore Profile Writers", "Evermore Analytics".
3. The Access policy admits only members of a mapped group from that shelter's provider; Access supports a Google-group rule directly [docs]. People outside those groups never reach Evermore and never take a seat.
4. On each request the front door reads the person's groups through Access's identity lookup, not the sign-in token, which drops groups when they are large [docs]. It caches the result briefly in KV.
5. The shelter's mapping turns groups into roles. A person in several groups gets the union.

**Roles, first version**

| Role | Can | Typical group |
|---|---|---|
| Admin | Administrative actions: edit the group mapping, see members and the audit log, sign a person out | Evermore Admins |
| Profile writer | Open Profile Writing; claim, note, set progress | Evermore Profile Writers |
| Analytics viewer | Open Analytics | Evermore Analytics |
| Platform operator | Everything, all shelters; shelter settings, secrets, models, rubric | The operator's own account |

**Admin panel, per shelter**

- The group-to-role mapping.
- A read-only list of people who have signed in, with their groups at last sign-in. Evermore cannot list group members who have never signed in without separate directory access.
- The audit log.
- "Sign this person out now". It calls Access's revoke, and tokens stop working in 20 to 30 seconds [docs].
- No add, invite, remove, or per-person setting. Those happen in Google.

The first mapping for a new shelter (which group is its admins) is set by the operator at onboarding.

**Costs of this choice** [docs]

| Cost | Handling |
|---|---|
| Google can take up to 24 hours to report a group change, and Access keeps a person's identity for the length of their session | Set the Access session to 8 hours in place of the 24-hour default; use "sign out now" when someone is removed |
| A Workspace super administrator must approve group reading, once per shelter | A named prerequisite of onboarding (U3) |
| A shelter without Google Workspace cannot use this | Not a problem for today's shelter; the later path is below |
| Seats: one per person on first sign-in, kept until removed; the free tier covers 50 across all shelters together | Under 50 expected [operator]; remove departed users' seats as part of offboarding |
| Whether Access returns group names, emails, or IDs is not stated | Experiment E1; the mapping stores whatever comes back plus a display name |

**Later: magic links and non-Google accounts.** Access's one-time PIN is already available on the account [live]. Such a person has no Google group, so the mapping gains a second kind of entry: a named email mapped to a role. That is the only place per-person settings would appear, and it can wait.

### 3.3 The AI layer

Decided [operator]: Cloudflare's agent and model layer does the AI work, and the operator sets models and effort.

- **One layer.** Workers AI through its single binding, with its gateway features on: logging, policies with budgets, fallback. The same binding reaches Cloudflare-hosted models and outside ones [docs]. The plan does not treat the gateway as a separate component.
- **Model and effort** are constants owned by the operator, stored with the prompts and rubric, versioned together, identical for every shelter. No tenant setting exists for them.
- **No outside model is required by the design.** Whether a Cloudflare-hosted model is good enough is a quality decision for the operator, made by experiment E11.
- **Start on today's model** so grades do not shift during the move. Calling Claude through the binding needs prepaid Cloudflare credits (5% fee) or a stored key [docs].

**Which building block for which job** [docs: Cloudflare separates Agents, for open-ended work, from Workflows, for fixed sequences]

| Job | Shape | Built as |
|---|---|---|
| Profile judge: same prompt, three runs, schema output | Fixed sequence | A Workflow step calling the model through the Agents SDK's model layer, which supports schema output for every model kind |
| Description reader: one call, quotes checked against the text | Fixed sequence | Same |
| Chat over a shelter's documents | Open-ended, keeps a conversation | An Agent with AI Search |
| Future writing help for volunteers | Open-ended | An Agent |

**Three things to get right**

- The gateway's cache matches on the exact request [docs]. Three identical judge runs would return one cached answer, so the judge sets a distinct cache key per run or skips the gateway cache. Evermore's own content-hash cache (below) is the one that saves money.
- Whether Claude's schema output passes through the binding is not shown in the docs. Experiment E12 settles it before move 5.
- Cloudflare's JSON-mode page lists six hosted models, none of them the newest [docs]. A hosted trial may be limited to those.

### 3.4 Cache-first pulls

Decided [operator]: pulls respect caching and check before they work.

**The pattern, for every module**

1. `check` asks the source the cheapest question that reveals change and compares the answer with a stored fingerprint.
2. Nothing changed: record the check and stop. No pull, no analysis, no model call.
3. Something changed: `sync` fetches only the changed items.
4. Analysis and model calls are keyed by a hash of their exact input, so unchanged input never costs twice. The tools already do this for the judge and the reader [code].
5. On-demand refresh uses the same path, with a minimum interval per source so repeated clicks do not hit the source.
6. Schedules live on the Workflow itself; Queues spread per-animal work under the source's rate limit [docs].

**Per source** [code unless marked]

| Source | Cheap check | Today | Opportunity |
|---|---|---|---|
| ShelterLuv animals | The list pages (1 to 2 calls) return every listed animal's last-updated stamp and Description | A daily stamp; about 90 calls per pull, including one events call per animal | Fetch events only for animals whose stamp moved: a routine check drops from about 90 calls to about 2 |
| ShelterLuv history | Same stamp, per animal | Already skips unchanged animals; re-reads any entry older than 14 days | Keep; the notes say the stamp "fits, but does not prove" that events moved, so the 14-day re-read stays |
| One animal on demand | 1 record call and 1 events call | Exists as `make dog` | Becomes the module's on-demand path; no longer needs a full website fetch first |
| Website pages | A list call without content returns each page's modified time (1 call per 100 pages) | The grader fetches all pages with content every run, then compares a content hash | Gate on the cheap list; fetch content only for moved pages; keep the hash, since a save with no change still moves the time |
| Analytics and Search Console | None exists; totals for recent days keep changing | Re-pulls the trailing 14 days daily | No cheaper check; once a day, minimum interval one day |
| Sheets | Drive's modified time, 1 call per workbook | Already used | Keep |
| Drive media | A checksum per file | 1 call per photo every run, even unchanged | Look for a single listing call that returns all checksums (E13) |
| Adopt-a-Pet stats | None; a weekly cumulative report | Daily stamp; about 4 page loads | At most daily; see 3.5 |
| Listing sites | None; Firecrawl's cache is deliberately bypassed for fresh counts | About 5 credits a run | Daily; allow Firecrawl's cache for on-demand views |
| Photos | Stored by a hash of the address, fetched once | Never revalidated | Same in R2; whether a photo's address is stable is unstated, so recheck when the animal's stamp moves |

Two facts that limit HTTP-level caching: the shelter's website sends no ETag or Last-Modified [code], and whether a Worker's outbound request surfaces a 304 is not documented [docs]. The checks above therefore use fields in the data, not HTTP headers.

### 3.5 Firecrawl where it fits

Decided [operator]: Firecrawl is a valid tool; Cloudflare is the bias.

**Adopt-a-Pet partner stats.** Cloudflare's hosted browser is always identified as a bot and does not keep a login permanently [docs]. Firecrawl documents named browser profiles that keep a logged-in state across runs, called over plain HTTPS with an API key [docs]. Recommended design:

1. The operator creates the profile once and logs in by hand through Firecrawl's live view, so the password is typed by a person, not sent in a prompt.
2. The scheduled pull loads the profile and fetches the report pages (about 4).
3. If a login page comes back, the pull stops, marks the source "needs sign-in", and alerts the operator. It never logs in by itself. This preserves today's rule of one attempt, never retried.
4. The Mac upload stays as the fallback.

Not stated in Firecrawl's docs and to be settled first (E8): how long a saved profile is kept, whether profiles are encrypted, whether read-only reuse lets the site's session lapse, and whether a profile can be deleted. The session is held by Firecrawl in the United States [docs], which the shelter should agree to (U8).

**Listing sites.** Firecrawl over HTTP replaces the command-line tool. Same results, callable from a Worker.

### 3.6 Data storage and keeping shelters apart

| Kind | Store | Notes |
|---|---|---|
| Group mapping, settings, audit | The shelter's own D1 | Small |
| Operator registry of shelters, addresses, versions | One small global D1 | Operator only |
| Each shelter's module tables | One D1 database per shelter, tables prefixed by module | Largest table 57,376 rows [data]; D1 is designed for a database per tenant, 10 GB each [docs] |
| Photos, contact sheets, raw snapshots, derived datasets | One R2 bucket per shelter | Replaces base64 photos in the page |
| Documents for chat | One AI Search instance per shelter, created at runtime | Cloudflare's recommended per-tenant pattern [docs] |
| Role cache, minimum-interval stamps | KV | Short-lived |
| Secrets | Secrets Store for shared ones; Worker secrets per shelter | Secrets Store is open beta, 100 secrets per account [docs] |
| Backups | D1 Time Travel (30 days) plus a nightly export to R2 by a Workflow | [docs] |

**Shelter isolation.** A database, bucket, and search instance per shelter, bound only to that shelter's deployment (3.10). Code serving one shelter holds no binding to another's data, so there is no per-request lookup to get wrong.

**What would change this:** dozens of shelters or a need for cross-shelter reporting argues for one shared deployment and a shared database with a shelter column.

### 3.7 Where compute runs

| Work | Runs on | Why |
|---|---|---|
| Serving, state, pulls, AI jobs | Workers and Workflows | Native bindings to D1, R2, the AI layer; steps can wait without limit [docs] |
| Thumbnails and contact sheets | Cloudflare Images binding from R2 | It resizes and draws several images onto one [docs]; replaces the Mac-only tool and Pillow. 5,000 unique transformations a month free [docs]. Confirm with E14 |
| Survival model and remaining derivation | The existing Python, in one Container started by a Workflow | Python Workers do not state support for pandas or lifelines [docs]; the 1,013 tests keep their value. Revisit after E10 |
| Portal | Workers with static assets | Cloudflare directs new apps to Workers, not Pages [docs] |

**What would change this:** E10 succeeding removes the Container.

### 3.8 Leaving the outside Postgres service

Decided [operator]: get away from it.

| What it holds today | Goes to |
|---|---|
| Login and sessions | Cloudflare Access with Google (3.2) |
| Pet Data tables (empty of real data) | Shelter D1, filled by the Pet Data module |
| Subscription table | Dropped; billing can wait |
| Chat: document chunks, vector and keyword search | Cloudflare AI Search: hybrid search on by default, OCR, built-in storage, citations per chunk [docs] |
| Chat: document parsing (a heavy Python container) | AI Search's own indexing |
| Chat: message history | The chat Agent's own storage |

**Decided [operator]: shut it down now, with no export; nothing in it is needed, including the existing chat data.** The two options considered:

| Option | For | Against |
|---|---|---|
| **A. Shut the prototype's database now, rebuild chat later (chosen)** | Stops the cost immediately; nobody but the operator uses it [operator] | The live prototype stops working until rebuilt |
| B. Keep it running until chat is rebuilt | Prototype stays demonstrable | Keeps paying through the whole migration |

Steps, in this order. Status on 2026-12-28: the three database projects for the prototype (auth, core, petdata) were deleted on the operator's instruction, with no export; the account now holds none [live]. Step 2 is merged (evermore#369). Step 3 is done: the two backend Workers, their containers, the portal's Pages project, its custom domain, and its DNS record were deleted the same day, which also removed the Workers' database secrets [live]. The email-sending subdomain set up for the prototype's address, and the six DNS records Cloudflare managed for it, were deleted as well; no DNS record for the prototype's address remains, and Evermore cannot send email until a sending subdomain is set up again [live]. Nothing of the prototype is deployed. The portal deploy job, left with no project to deploy to, is switched off (evermore#370). Still to do: remove the dead database secrets from the repository's deploy secrets.

1. No export [operator]. Move 9 therefore has no way back to the old chat data, by choice.
2. Stop the deploy workflow from touching it: today every backend deploy runs database migrations against it first [code], so deploys would fail once it is gone. Disable the two backend deploy jobs.
3. Take down or leave idle the two container services and the portal's login, which stop working without it [code, live].
4. Delete the database project and remove its secrets from the Workers [live] and from the repository's deploy secrets.

**To confirm before rebuilding chat (E15):** AI Search file limits are 4 MiB for most formats and 10 MiB for PDFs with OCR [docs]; the shelter's handbooks must fit or be split. Billing began 2026-12-01 with a free monthly allowance [docs]. Vectorize is used directly only if AI Search does not fit.

### 3.9 Cloudflare catalog pass

Every product in Cloudflare's developer catalog that could apply, and the decision [docs].

| Product | Decision | Reason |
|---|---|---|
| Workers, static assets | Use | All services and both apps |
| Pages | Stop using | Cloudflare steers new apps to Workers |
| D1 | Use | Per-shelter relational data |
| R2 | Use | Photos, snapshots, derived data |
| KV | Use | Role cache, interval stamps |
| Workflows | Use | Pulls, AI jobs, backups; own schedules |
| Queues | Use | Per-animal fan-out under rate limits |
| Durable Objects | Use if needed | Live worklist updates; first try polling (E5) |
| Agents | Use | Chat and later assistants; its model layer for all AI calls |
| Workers AI with gateway features | Use | The one AI layer |
| AI Search | Use | Chat's search and indexing |
| Vectorize | Hold | Only if AI Search does not fit |
| Access | Use | Sign-in and group reading |
| Cloudflare Images | Use | Thumbnails and contact sheets |
| Secrets Store | Use lightly | Shared secrets; beta and capped at 100 |
| Containers | Use for now | The Python model |
| Workers Logs | Use | Turned on for every Worker; off on today's two [live] |
| Resource Tagging | Use | Tag each resource with its shelter |
| Browser Run | Not used | Always identified as a bot; no kept login |
| Email Service | Not used | No invites under group-based access; beta. The prototype's sending subdomain was removed on 2026-12-28 |
| Flagship | Not used | A settings row covers cutover switches |
| Agent Memory | Not used | Private beta |
| Workers for Platforms, Tenant | Not used | For running customers' code and for reseller accounts |
| Basin, Analytics Engine | Not used | Far beyond 60,000 rows; Analytics Engine keeps three months only |
| Hyperdrive | Not used | No Postgres remains |
| Turnstile | Not used | Everything is behind sign-in |
| Python Workers, Sandboxes | Test | E10 |

### 3.10 Addresses and deployments

Decided [operator]: Evermore uses the `backchain.app` domain. A shelter's identity is a stable address such as `foo.backchain.app`, and that address maps to a deployment, the way Cloudflare gives each deployment its own immutable address and lets a stable name point at one.

**How this plan reads that** (confirmed by the operator):

- Every build of Evermore is an immutable deployment with its own address.
- Each shelter's address is an alias that points at exactly one deployment.
- Moving a shelter to a new version, or back, means repointing its alias. Shelters can be on different versions.

**How to build it.** Three options were compared [docs].

| Option | For | Against |
|---|---|---|
| **A. One set of Workers per shelter, each on that shelter's address (recommended)** | Matches the model directly; each set binds only its own database, bucket, search instance, and secrets, so isolation is structural; a shelter is upgraded or rolled back alone; the Access application and identity provider are per address | Workers multiply by shelter; deploys take longer; schedules multiply (100 Workflow schedules per account [docs]) |
| B. A few release channels (stable, next), each a full set of Workers; a shelter's address maps to a channel | Fewer deployments than shelters | Every channel must bind every shelter's data, so isolation is by lookup again |
| C. One deployment for all addresses; the address only selects the shelter | Fewest moving parts | Shelters cannot be on different versions; Cloudflare's per-version addresses exist only on its own `workers.dev` domain, and gradual rollout is by percentage, not by address [docs] |

**Recommendation: A**, using one Wrangler environment per shelter, which Cloudflare describes as separately named Workers with their own settings, routes, and custom domains [docs].

- The deployment a shelter points at is a recorded version per shelter; "repointing" is deploying that version to the shelter's environment, and rollback is Cloudflare's own per-Worker rollback.
- Schedules: one scheduling Workflow per shelter fans out to its modules, so 100 schedules means about 100 shelters.
- The group-to-role mapping and settings live in each shelter's own database. Only a small operator registry is global.
- Previews of unreleased work use Cloudflare Previews on a custom domain, which give a stable preview address and a per-deployment address [docs].
- Shelter environments stay out of the public repository [operator]. The public repository holds the code and one template environment for a made-up shelter. Each real shelter's environment (address name, database and bucket identifiers, identity provider) lives in private configuration that the deploy applies on top of the template.
- `backchain.app` is already on the account, with the prototype at `evermore.backchain.app` [live]. Each shelter address is added explicitly, not by wildcard, so other names on the domain are untouched.

**What would change this:** dozens of shelters, where option B's channels cost less to run; or if deploy time per shelter becomes a burden.

## 4. What must be built first, and what can wait

### 4.1 Before the foundation: from the shelter

- A Workspace super administrator approves group reading for Evermore.
- The three groups exist and hold the right people.
- Agreement on where volunteer names and note text may be stored (U8).

### 4.2 Foundation

| # | Item | Done when |
|---|---|---|
| F1 | Account readiness: confirm the plan, enable R2 if needed, staging and production | A test Worker reads and writes D1 and R2 in both |
| F2 | Access: a hostname-based application on the shelter's address, the shelter's Workspace as its only identity provider, a group-based policy, 8-hour sessions | A group member gets in; a non-member is refused at Access |
| F3 | Front door: confirms Access, reads groups, resolves roles, passes them on | A service receives a verified person and role set, and refuses a request that did not come through the front door |
| F4 | Core: group-to-role mapping, settings, and audit log in the shelter's database; a small operator registry of shelters, addresses, and versions | Changing the mapping changes what a test user can open |
| F5 | One environment per shelter: its address, Workers, database, bucket, and secrets; a second, empty test shelter to prove it | The test shelter's deployment has no binding to the first shelter's data; each can be deployed and rolled back alone |
| F6 | Admin panel: mapping, signed-in members, audit log, sign out now | A shelter admin changes a mapping and signs a person out without the operator |
| F7 | Settings store seeded from a private file; platform constants (models, effort, rubric) in the operator's hands only | No shelter value in public code; no tenant screen shows a model |
| F8 | Module contract: check, sync, run log, read interface, legacy export, minimum interval | Exercised by one stub module |
| F9 | Deploy path, logs on, nightly D1 export, one restore drill | A restore from last night's export has been done |

The Access application is hostname-based from the start because the per-Worker kind refuses WebSocket connections [docs], which live updates would need later.

### 4.3 Can wait

- Magic links and non-Google accounts.
- A settings screen for shelter admins; self-serve shelter onboarding.
- Billing and subscriptions.
- Live push updates, if polling proves enough.
- Rewriting Python that works.
- Cats on the pages, a second shelter system, cross-shelter reporting.
- A Cloudflare-hosted model in place of Claude.

## 5. Order of moves

Principle: every move has a shadow period on the same inputs, a single switch, and a way back that needs no data repair.

| # | Move | Needs | How we know it is right | Switch | Way back |
|---|---|---|---|---|---|
| 0 | Foundation | 4.1, 4.2 | Each "done when" | n/a | Nothing depends on it yet |
| 1 | **Analytics page** | Foundation; the Mac build also writes page assets and the data file to R2; the Analytics group filled | Data file identical byte for byte; layout check at three sizes; a writer is refused | Leadership gets the new address; artifact stays current two weeks, then is frozen with a pointer | Keep publishing to the artifact |
| 2 | **Profile Writing and worklist** | Move 1; worklist tables and API; photos from R2 through Images; writers in their group; legacy IDs mapped (section 6) | Section 6 checks; the page's 155 JavaScript tests pass against the new store | Freeze, final copy, verify, new address | Artifact database untouched; reverse export |
| 3 | **Pet Data module** | ShelterLuv key as a secret; cache-first check | A week of shadow runs: export and Mac pull differ only in pull time; routine check costs about 2 calls | The Mac pipeline reads the module's export | Flip back to its own pull |
| 4 | **Web Analytics module** | A Google credential not tied to a person (U4) | Same shadow diff, including the 14-day rewrite | As move 3 | As move 3 |
| 5 | **Website and Profile Grader** | AI layer; E12 passed; judge cache moved to R2 | Same deterministic counts; zero new model calls on unchanged pages; three distinct judge runs, not one cached | As move 3 | As move 3; grader backups stay until stable |
| 6 | **Field Notes module** | Same Google credential; U8 answered | Row counts and per-dog note counts match | As move 3 | As move 3 |
| 7 | **Listings module** | Firecrawl over HTTP; E8 passed for the kept session | Same matches and links; a forced "login page" test stops without logging in | As move 3 | Mac upload for partner stats; as move 3 for the rest |
| 8 | **Hosted build** | Moves 3-7 exporting; Python derivation in a Container started by a Workflow | A week of hosted builds matching Mac builds | Stop running the refresh on the Mac | Run it again |
| 9 | **Chat on AI Search** | E15; one search instance per shelter; an Agent for the conversation | Test questions return answers citing the right documents | Portal points at the new chat | None needed; nothing precedes it |
| 10 | Retire the compatibility exports | Apps read module interfaces directly | Tests | Per module | Re-enable the export |

Notes:

- Analytics first: no shared state, small audience, exercises sign-in, groups, and delivery end to end.
- Profile Writing second, so volunteers move once and their work is settled early.
- Pet Data leads the modules because every other source joins on its animal ID [code].
- Move 9 is independent of 3-8 and can come any time after the foundation.
- Code stays in the private `tools` repository until a piece has had its shelter values moved to settings; only then does it go to public `evermore`.

## 6. How claims, notes, and progress survive

**What must survive:** 38 documents [live]; per dog an owner, up to three step entries, legacy ticks, and a note; 3 distinct user IDs [data].

**Design choice: copy, do not convert.** The worklist stores each document in the same shape, legacy ticks included, and the page keeps its existing status logic.

| Step | What happens |
|---|---|
| 1. Map people | The three opaque user IDs are matched by hand to the Google addresses those people will sign in with; each confirms their own. An unmatched ID is kept as a placeholder, never dropped. |
| 2. Rehearse | Import the latest of the 158 local backups into staging, as often as needed. No contact with the live artifact. |
| 3. Announce and freeze | At the freeze, the operator makes the artifact read-only with a pointer to the new address. This is the one planned publish to the artifact. |
| 4. Final copy | Export the collection with each document's ID, version, and last-updated time, using the existing backup routine. |
| 5. Import | One row per document into the shelter's D1: animal ID from the key (`s` or `p` form), owner, note, three step entries, legacy ticks verbatim, and the original document kept whole. |
| 6. Verify | Below. Any mismatch stops the switch. |
| 7. Switch | Writers get the new address. |
| 8. Hold | The artifact and its database stay intact for two weeks. |

**Checks at step 6:**

- Documents in equals rows out.
- For every dog, each step's status computed by the page's own code from the old document and from the new API's answer is identical.
- Claimed-dog count matches; every note is equal byte for byte.
- Completion dates used by the Results view are equal.
- Each mapped person, signed in with Google, sees their own claims under "Claimed by me".

**Behaviors to reproduce** [code]: a status write merges into `walk` without wiping other steps; a claim overrides the current holder; writes to an adopted dog are refused, now on the server too; a failed write is undone in the page.

**Added from day one:** an append-only log of every write (who, when, what changed). It supplies the history, claim times, and note authorship the artifact never had.

**Way back:** during the hold, point writers at the artifact again. If work was done on Evermore after the switch, a reverse export writes the documents back in their original shape.

**What does not carry over:** each browser's remembered view and "seen release" flag, and the capacity planner's rows. Users are told.

**Interim detail:** the Mac build reads completion dates from the newest backup [code]. From move 2 until move 8, the worklist writes an export in that shape.

## 7. Open questions, risks, experiments

### 7.1 Risks

| Risk | Why it matters | Handling |
|---|---|---|
| Role changes lag | Up to 24 hours from Google plus the session length [docs] | 8-hour sessions; "sign out now"; documented offboarding steps |
| Group reading needs a super administrator | Blocks the foundation at each shelter | First prerequisite; ask early |
| Adopt-a-Pet session | A failed login can lock the account | Hand-made session; never auto-login; Mac fallback |
| Third party holds a partner session | Firecrawl stores the logged-in state | The shelter's agreement; E8 answers retention and deletion |
| Claude schema output through the binding unconfirmed | The judge depends on it | E12 before move 5; fallback is a stored key calling the provider through the same layer |
| Gateway cache collapsing judge runs | Three runs would silently become one | Distinct cache key per run; verified in move 5 |
| Google access tied to one person | Pulls use the operator's own login | A service credential from the shelter (U4) |
| Shelter identity in the public repository | Old history and new code could both carry shelter-identifying values | The operator decided not to rewrite history. Going forward, a check that fails a pull request containing shelter names |
| Volunteer names and free text in the cloud | Walker feedback names people [data] | The shelter's agreement; page shows counts only; US data location |
| Two copies of logic | Thresholds and the stay model exist in Python and JavaScript [code] | One home per setting; existing cross-check test |
| Losing dated history | Sources report current state only | Raw snapshots to R2 from each module's first day |
| Beta products | Secrets Store and AI Search's newer parts are young [docs] | Light use; Worker secrets and Vectorize as fallbacks |

### 7.2 Experiments

Each under a day; none touches the live artifact or runs a real pull.

| # | Experiment | Settles |
|---|---|---|
| E1 | A front-door Worker behind a hostname-based Access app with a Workspace provider: read groups through the identity lookup, pass context over a service binding to a Worker with static assets | The whole sign-in design, and whether groups arrive as names or IDs |
| E2 | Two shelter environments from one codebase, defined in private configuration over the public template, each on its own address with its own database; deploy and roll back one without the other | The address-to-deployment model, onboarding cost, and that the wall holds |
| E3 | Serve the current Analytics build from R2 behind Access | Load time; hidden artifact assumptions |
| E4 | Import a local checklist backup into a local D1 and run the status parity check | Section 6 before any freeze |
| E5 | Profile Writing against a polled API, two browsers | Whether live push is needed |
| E6 | Build and model steps in a Container against a copy of the project dir, no pulls | Run time, memory, and whether a long run is allowed |
| E7 | Read one day of analytics with a non-personal Google credential | U4 |
| E8 | Firecrawl profile on a harmless test site: create, reuse read-only, let it expire, list, delete | Retention, expiry behavior, and that an expired session is detectable. Only then one coordinated real login |
| E9 | The ShelterLuv list-only check from a Worker into staging against the same day's Mac pull | The 2-call check and the shadow-diff method |
| E10 | Load the survival-model libraries under Python Workers | Whether the Container is needed |
| E11 | Run a Cloudflare-hosted model over the 662 cached judge inputs and compare scores | Whether the operator can drop the outside model |
| E12 | One judge call to Claude through the binding with schema output, three times with distinct cache keys | Schema pass-through and cache behavior |
| E13 | One Drive listing call that returns checksums for a folder | Replacing one call per photo |
| E14 | Build one contact sheet and one thumbnail with the Images binding from R2 | Replacing the Mac tool and Pillow |
| E15 | Upload the chat feature's sample documents to an AI Search instance; ask the test questions | File-size fit, citation shape, answer quality |

### 7.3 Decisions and what would reverse them

| Decision | Made by | Reverse if |
|---|---|---|
| Google groups set identity and roles | Operator | A shelter without Workspace, or the lag proves unworkable |
| Models and effort set only by the operator | Operator | Not expected |
| Cloudflare's AI layer for all AI work | Operator | E12 fails and no workaround exists |
| Leave the outside Postgres service | Operator | Not expected |
| Firecrawl for the kept Adopt-a-Pet session | Plan | E8 fails; then Mac upload stays |
| Front-door Worker resolves identity | Plan | Cloudflare starts passing identity to asset Workers and bindings |
| Shelter addresses under `backchain.app`, each mapped to a deployment | Operator | Not expected |
| One set of Workers per shelter | Plan | Dozens of shelters, or deploy time becomes a burden |
| Shelter environments and address names kept in private configuration | Operator | Not expected |
| Rubric, weights, and judge prompt owned by the operator | Operator | "For now"; revisit when a second shelter asks |
| Shut the prototype's database now, without an export | Operator | Not reversible once done |
| Leave the public repository's history as it is | Operator | Not expected |
| Workflows for the judge and reader, Agents for chat | Plan | The judge becomes interactive |
| Python kept in a Container | Plan | E10 succeeds |
| Copy worklist documents unchanged | Plan | Never during the move |

### 7.4 Questions for the operator

None open.

### 7.5 Remaining unknowns

| # | Unknown | Changes |
|---|---|---|
| U1 | Whether R2 is enabled on the account (listing was refused to this session) | F1 only |
| U2 | The account's plan and subscriptions; containers imply the paid Workers plan | F1 only |
| U3 | Who the shelter's Workspace super administrator is and whether they will approve group reading and create the groups | Start of the foundation |
| U4 | Whether the shelter will grant a service credential read access to Analytics, Search Console, and the sheets | When moves 4 and 6 can happen |
| U5 | Whether Access returns Google group names, emails, or IDs | Mapping screen (E1) |
| U6 | The exact people each artifact is shared with | Who goes in which group |
| U7 | End-to-end refresh time, peak memory, and the Container's maximum run time | Move 8 (E6) |
| U8 | The shelter's position on storing walker names and notes in Cloudflare, a partner session at Firecrawl, and the outside dataset's terms | Moves 6, 7, 8 |
| U9 | Access price per user beyond 50 | Only if growth is expected |
| U10 | Whether Claude's schema output passes through the binding | Move 5 (E12) |
| U11 | Whether the survival model runs under Python Workers | Move 8 (E10) |
| U12 | Firecrawl profile retention, encryption, deletion, and expiry behavior | Move 7 (E8) |
| U13 | Whether ShelterLuv offers a "changed since" parameter; its help site is behind a staff login | Could make the check cheaper still |
| U14 | Whether the ShelterLuv rate limit is shared with other users of the key | Throttle in move 3 |
| U15 | Whether a Worker's outbound request surfaces a 304 | Nothing now; checks use data fields |
| U16 | Whether the shelter's documents fit AI Search's file limits | Move 9 (E15) |
| U17 | Whether a hosted model matches Claude on the judge | The operator's model choice (E11) |
| U18 | Whether the worklist changed since the last local backup (live 38, backup 37) | Nothing; the final copy is taken at the freeze |
| U19 | The second shelter's systems | Nothing now |
| U20 | The account's limit on the number of Workers, and deploy time for one shelter's full set | How far option A in 3.10 scales |

# job-radar

Every evening, job-radar collects new internship and part-time postings, scores
each one against what your Obsidian vault proves you can do, and emails you a
report: which jobs to apply for, which are a stretch, and which skills the
market keeps asking for.

**Status: build step 1 of 5 done.** The vault contract, the checker and the
secrets setup exist. Nothing runs on a schedule yet.

## Demo (concept)

![job-radar concept: inputs, daily dataflow, one scored job, and the 9pm email](docs/demo/job-radar-concept.gif)

> **Concept preview with sample data.** It shows the planned dataflow, inputs and
> output. Company names are placeholders and the numbers are made up. It will be
> replaced with a recording of a real run after build step 5.
> Full quality: [docs/demo/job-radar-concept.mp4](docs/demo/job-radar-concept.mp4) ·
> regenerate with `python docs/demo/render_concept.py`.

---

## How it works

```
20:00 Hanoi   GitHub Actions
                sources: Seek/Jobstreet/JobsDB, Prosple, GradConnection, company sites
                → fetch → validate against schema/job.schema.json
                → data/jobs/DATE.jsonl → commit
                        │
                        ▼
~20:35        Claude scheduled task  ◄──── your vault repo (structured per docs/VAULT_GUIDE.md)
                → read new jobs + vault
                → extract the skills each job asks for
                → score + tier: Apply now / Stretch / Skip
                → reports/DATE.md → commit
                        │
                        ▼
~20:50        GitHub Actions
                → email the report to REPORT_TO
```

- **Fetching** runs in GitHub Actions, because it needs to reach many job sites.
- **Scoring** runs as a Claude scheduled task. It reads plain files, so any other AI could do the same job.
- **Everything is files in Git:** jobs as JSON Lines, reports as Markdown. You own the schemas in `schema/`.

## Decisions so far

| Topic | Decision |
|---|---|
| Sources | Seek (+ Jobstreet SG, JobsDB HK if one adapter covers them), Prosple, GradConnection, company career sites (Greenhouse / Lever / Ashby / Workday APIs, plus custom pages). **No LinkedIn.** |
| Roles | Internships for mid-2027 (May–Aug) and summer 2027–28, part-time, research assistant |
| Locations | Hong Kong, Singapore, all Australian cities |
| Companies | Quant / trading, Big Tech, AI labs and startups, Asia employers. List kept in `config/companies.yaml`, edited by you. |
| Vault | Refactored by you using [docs/VAULT_GUIDE.md](docs/VAULT_GUIDE.md), pushed to a private repo |
| Report | Email, 9pm Hanoi time. Apply now / Stretch (with gap + how to close it) / Skip, plus a skill-demand summary. |
| Storage | JSON files in this private repo |

## Repo layout

```
job-radar/
├── README.md                     ← you are here
├── docs/
│   ├── VAULT_GUIDE.md            ← how to structure your vault  (done)
│   └── SECRETS.md                ← every secret/setting and how to set it  (done)
├── schema/
│   └── vault-note.schema.json    ← contract for vault frontmatter  (done)
├── tools/
│   └── lint_vault.py             ← checks your vault against the contract  (done)
├── vault-templates/              ← copy into your vault as templates/  (done)
├── tests/                        ← pytest for the checker  (done)
├── .env.example                  ← names of every setting, no real values  (done)
│
├── schema/job.schema.json        ← contract for a job record          (step 2)
├── config/companies.yaml         ← companies you track, edited by you (step 2)
├── config/search.yaml            ← keywords, locations, role types    (step 2)
├── src/fetchers/                 ← one adapter per source              (step 3)
├── data/jobs/                    ← daily job files                     (step 3)
├── .github/workflows/            ← fetch + email                       (step 4)
├── docs/SCORING.md               ← exact scoring formula               (step 5)
└── reports/                      ← daily Markdown reports              (step 5)
```

---

## ✅ Your to-do list

Work top to bottom. Each item says what it unblocks.

### Now

- [ ] **1. Let Claude push to this repo.** Install the Claude GitHub App on
      `job-radar` at <https://github.com/apps/claude/installations/select_target>.
      Pick "Only select repositories". Without this, Claude can read the repo but
      can't push. *Unblocks: every build step.*
- [ ] **2. Read [docs/VAULT_GUIDE.md](docs/VAULT_GUIDE.md).** Sections 2 and 5
      matter most: the four evidence levels, and how the scorer turns them into tiers.
- [ ] **3. Set up the checker on your laptop.**
      ```bash
      git clone https://github.com/baotichnguyenn/job-radar && cd job-radar
      python3 -m venv .venv && source .venv/bin/activate
      pip install -r requirements.txt
      pytest -q          # should print: 4 passed
      ```

### Vault refactor (the big one)

- [ ] **4. Copy `vault-templates/` into your vault** as `templates/`, and set it
      as the template folder in Obsidian's core Templates plugin.
- [ ] **5. Write `profile.md`.** It sets the hard filters: regions, availability, work rights.
- [ ] **6. Create about 30 skill notes** in `skills/`, with `category` and `aliases`.
- [ ] **7. Convert jobs → `experience/`**, then **projects**, **courses**, **achievements**, **learning**.
- [ ] **8. Run the checker until it reports 0 errors.**
      `python tools/lint_vault.py ~/path/to/vault`
      Then read the "Skill profile" it prints. Fix any level that looks wrong.
- [ ] **9. Push the vault to a new private repo** (e.g. `baotichnguyenn/vault`),
      install the Claude GitHub App on it too, and tell Claude its name.
      *Unblocks: build step 5 (scoring).*

### Email setup (≈10 minutes, any time before build step 4)

- [ ] **10. Turn on Google 2-Step Verification and create a Gmail app password.**
      Steps in [docs/SECRETS.md](docs/SECRETS.md#creating-the-gmail-app-password).
- [ ] **11. Add the 3 secrets and 4 variables** listed in [docs/SECRETS.md](docs/SECRETS.md).
      Check with `gh secret list` and `gh variable list`.

### Review (after build step 2)

- [ ] **12. Review `schema/job.schema.json`.** It's your schema. Rename, add or
      drop fields before any data exists, because changing it later means migrating old files.
- [ ] **13. Fill `config/companies.yaml`.** Add, remove and tag the firms you care about.

---

## Build roadmap (Claude's side)

| Step | What | Status |
|---|---|---|
| 1 | Vault guide, vault schema, checker, templates, secrets docs, this README | ✅ done |
| 2 | `schema/job.schema.json`, `config/companies.yaml` (seeded with your target firms, each with its ATS detected), `config/search.yaml` | next |
| 3 | Fetchers: Greenhouse, Lever, Ashby, Workday, Seek (+ Jobstreet/JobsDB), Prosple, GradConnection, custom pages. Dedupe, open/closed tracking, schema validation. Each source tested on its own. | |
| 4 | GitHub Actions: daily fetch at 20:00 Hanoi; vault check; email on new report. | needs to-do 1, 10, 11 |
| 5 | Scoring prompt + `docs/SCORING.md`, report template, the 9pm Claude scheduled task, end-to-end dry run. | needs to-do 9 |

## Known risks

- **Seek, Prosple and GradConnection have no official public API.** The fetchers
  will use the same JSON the sites' own pages load, at low volume, with a
  contact address in the `User-Agent`. They can break when a site changes, and
  you should read each site's terms. Company ATS APIs (Greenhouse, Lever,
  Ashby, Workday) are the stable core.
- **Scores rank jobs. They don't predict the outcome.** A score reflects your
  vault against the ad's text, not what the employer's own screening does.
- **The vault is the input.** Over-claimed levels produce over-optimistic tiers.

## Running the checker

```bash
python tools/lint_vault.py PATH/TO/VAULT                        # check + print skill profile
python tools/lint_vault.py PATH/TO/VAULT --export profile.json  # also write the profile as JSON
pytest -q                                                       # run the tests
```

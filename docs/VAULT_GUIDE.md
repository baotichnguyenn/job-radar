# Vault guide — how to structure your Obsidian vault for job-radar

Contract version: **1**. The machine-readable version of this guide is
[`schema/vault-note.schema.json`](../schema/vault-note.schema.json).
The checker is [`tools/lint_vault.py`](../tools/lint_vault.py).

---

## 1. Why the vault needs structure

Every evening the scorer reads 50–500 new job ads. For each one it must answer
one question many times: *"Does Bao have skill X, and how strongly can he prove it?"*

With freeform notes, the AI has to re-read all your prose for every job and
guess. Two problems follow:

- **It drifts.** The same note can be read as "knows C++" one day and
  "used C++ once" the next. So the same job can move between tiers for no reason.
- **It can't be checked.** You can't see what the scorer believes about you,
  so you can't correct it.

The fix is to split each note into two parts:

- **Frontmatter** (the YAML block at the top, shown as *Properties* in Obsidian).
  This holds the facts the scorer counts. It must follow this guide exactly.
- **Body** (everything below). This holds your story, in any format. The AI
  reads it for context and for writing the report, but never for counting.

Notes with no `type` in the frontmatter are ignored. So your existing freeform
notes can stay. You only add structure where it matters.

---

## 2. The one idea: every claim is skill + level + proof

A claim in the vault always has three parts:

| Part | Where it lives | Example |
|---|---|---|
| Skill | a name from your `skills/` folder | `Python` |
| Level | which list the skill sits in | `skills_shipped` |
| Proof | the note it sits in, plus `metrics` and `evidence` | your internship note, "cut run time from 4h to 15min" |

### The four levels

The level is set by **what the note proves**, not by how confident you feel.

| Level | List name | It means | Test |
|---|---|---|---|
| 1 | `skills_studied` | You learned it: course, tutorial, book, exercises. | Could you pass a quiz on it? |
| 2 | `skills_built` | You used it to make something that works, outside a tutorial. | Is there a repo or a demo you made? |
| 3 | `skills_shipped` | Other people used what you made: a job, production, a merged PR, real users. | Did someone besides you depend on it? |
| 4 | `skills_deep` | You owned design decisions, measured the result, and can explain the trade-offs. | Could you defend the "why" in a 30-minute interview? |

### Tiny example

You did an internship where you wrote AWS Lambda functions in Python. You also
designed how the data diff tool compares two large datasets, and you measured
how much faster it was.

- `Python` → `skills_deep`. You made design decisions and measured the result.
- `AWS Lambda` → `skills_shipped`. It ran in production, but the architecture was given to you.
- `Terraform` (say you only read the team's configs) → `skills_studied`.

Each skill goes in **one list per note**: the highest one that note proves.
Across notes, the scorer takes your **best** level for each skill.

---

## 3. Folder layout

```
vault/
├── profile.md          ← exactly one, type: profile
├── skills/             ← one note per skill; the file name is the official name
│   ├── Python.md
│   ├── C++.md
│   └── ...
├── experience/         ← jobs, internships, research roles, club roles
├── projects/
├── courses/            ← university units
├── achievements/       ← competitions, ratings, awards
├── learning/           ← skills you are working on now, with a target date
├── templates/          ← copy of vault-templates/ from this repo (never scanned)
└── anything-else/      ← freeform notes, ignored by the scorer
```

The checker finds notes by their `type`, not their folder. The folders are a
recommendation to keep things tidy. Folders named `templates`, `_templates`,
`.obsidian` and `.trash` are never scanned.

---

## 4. Note types

Ready-to-copy templates are in [`vault-templates/`](../vault-templates/).
Copy that folder into your vault as `templates/` and point Obsidian's core
**Templates** plugin at it.

Fields marked **required** fail the checker if missing.

### 4.1 `skill` — one per skill

```yaml
---
type: skill
category: language      # required
aliases: [cpp, modern C++]
---
```

- The **file name** is the official name: `skills/C++.md` → `C++`.
- `aliases` are other spellings job ads use. Obsidian also uses this field,
  so `[[cpp]]` links resolve to the same note.
- `category` is one of: `language`, `framework`, `library`, `infra`, `data`,
  `ml`, `math`, `systems`, `tool`, `domain`, `practice`.

Name skills the way job ads do. Use `PyTorch`, not `deep learning framework`.
Use `Linux`, not `operating systems knowledge`.

Skip soft skills like "communication" and "teamwork". Ads list them but no one
filters on them. The body of your experience notes shows them better.

### 4.2 `profile` — exactly one

**Required:** `name`, `university`, `degree`, `expected_graduation`, `regions`, `availability`.
Optional: `majors`, `wam`, `work_rights`.

These drive the **hard filters**: jobs outside your `regions` or your
`availability` windows get dropped before scoring. `regions` uses codes:
`AU`, `SG`, `HK`, `NZ`, `VN`, `US`, `UK`, `REMOTE`.

Write `availability` as `"YYYY-MM..YYYY-MM description"`, for example
`"2027-05..2027-08 full-time (winter internship)"`.

### 4.3 `experience` — jobs, internships, research, clubs

**Required:** `org`, `role`, `employment`, `start`, `end`.
Optional: `location`, the four skill lists, `metrics`, `evidence`.

`employment` is one of `internship`, `full_time`, `part_time`, `contract`,
`research`, `club`, `volunteer`. Set `end: present` if it is ongoing.

### 4.4 `project`

**Required:** `status`, `start`.
Optional: `end`, `repo`, `demo`, skill lists, `metrics`, `evidence`.

`status` is one of `idea`, `building`, `shipped`, `archived`.
An `idea` project should list no skills above `studied`. Nothing exists yet to prove more.

### 4.5 `course` — university units

**Required:** `code`, `name`, `term`.
Optional: `mark`, `grade`, skill lists (usually `skills_studied`).

`term` looks like `2026S2`, `2027S1`, `2027Summer`.
Most course skills are `studied`. Use `built` only when an assignment is a real
working thing you would show an employer. Better still, give it its own
project note.

### 4.6 `achievement` — competitions, ratings, awards

**Required:** `kind`, `date`, `result`.
`kind` is one of `competition`, `award`, `scholarship`, `certification`,
`rating`, `publication`, `other`. Put the number in `result`, for example
`"Codeforces 1650"` or `"Rank 12 of 400 teams"`.

### 4.7 `learning` — what you are working on now

**Required:** `skills_target` (at least one), `status`, `target_date`.
`status` is one of `active`, `paused`, `done`.

This note does **not** raise your level. It tells the scorer that a gap is
being closed, and by when. That decides whether a job is a realistic Stretch:
a gap you will close before the application deadline counts differently from
a gap with no plan.

### Fields shared by several types

| Field | Format | Notes |
|---|---|---|
| `start`, `end`, `date`, `target_date`, `expected_graduation` | `YYYY-MM` or `YYYY-MM-DD` | In Obsidian, set the property type to **Text** for `YYYY-MM`. |
| `skills_*` | list of skill names | Plain `Python` or a link `"[[Python]]"`. Links must be in quotes. |
| `metrics` | list of short sentences | Each one needs a number. "Improved performance" is not a metric. |
| `evidence` | list of URLs | Repos, demos, papers, certificates, result pages. |
| `schema_version` | `1` | Optional. Lets the checker spot old notes if the contract changes. |

Any other properties (`tags`, `cssclasses`, `created`, ...) are allowed and ignored.

---

## 5. How the scorer will use this

A worked example with made-up numbers, so you can see why each field matters.

**The job ad**, after the AI extracts its requirements:

| Must-have | Nice-to-have |
|---|---|
| C++, Linux, Data Structures & Algorithms | Python, Networking |

**Your vault** (hypothetical), at your best level for each skill:

| Skill | Best level | Counts? (needs `built` or higher) |
|---|---|---|
| C++ | built (limit order book project) | yes |
| Linux | studied (course) | **no** |
| Data Structures & Algorithms | built | yes |
| Python | deep | yes |
| Networking | — | no |

**Step 1: must-haves.** 2 of 3 count. Linux is missing.

**Step 2: coverage.** 3 of 5 listed skills count: 3 ÷ 5 = 60%.

**Step 3: tier.** These are the default rules (you can change them in the config later):

| Tier | Rule | This job |
|---|---|---|
| Apply now | every must-have counts **and** coverage ≥ 70% | no: Linux is missing, and 60% < 70% |
| Stretch | coverage 40–70%, **or** exactly one must-have missing | **yes** |
| Skip | everything else | — |

**Step 4: the gap.** The scorer checks `learning/` for Linux.
- If a learning note targets Linux before the application deadline, the report says
  *"Stretch — Linux gap, on track for 2027-02"*.
- If there is no learning note, it says *"Stretch — Linux at `studied`; one small
  Linux project would close this"*.

Within each tier, a 0–100 score sorts the jobs. Higher levels (`shipped`, `deep`)
and must-have skills weigh more. The exact formula comes with the scorer (build
step 4) and will be documented in `docs/SCORING.md`.

**What this example shows:**

- A skill name that doesn't match the ad's wording never counts. That's what
  `aliases` fix.
- A skill at `studied` never counts towards a tier. So putting skills at the
  right level matters more than listing many skills.
- Honest levels protect you. If you over-claim, the report sends you to apply
  for jobs you then fail at the interview.

---

## 6. Migrating your freeform vault — step by step

You don't need to convert everything. A first useful version needs:
1 profile, about 30 skills, your jobs, and your 3–5 best projects.

1. **Copy the templates.** Copy `vault-templates/` from this repo into your
   vault as `templates/`. In Obsidian: Settings → Core plugins → Templates →
   set the template folder location to `templates`.
2. **Create the folders** from section 3.
3. **Write `profile.md`** first. It sets the hard filters.
4. **Create skill notes.** Start with the skills you would put on your CV, plus
   the ones your target ads keep asking for. One file each, in `skills/`, with
   `category` and `aliases`. Aim for about 30. Add more whenever the checker
   says `unknown skill`.
5. **Convert experience.** For each job: create a note from the template, move
   your existing prose into the body, then fill the frontmatter. Decide each
   skill's level with the test column in section 2.
6. **Convert projects**, then **courses** (current and past units with good
   marks), then **achievements**.
7. **Add learning notes** for what you are working on during the summer.
8. **Run the checker** (section 7) and fix every `ERROR`. Read the "Skill
   profile" it prints. If any level looks wrong to you, fix the note, not
   the scorer.
9. **Push to GitHub** (section 8).

Your old freeform notes can stay where they are. Link to them from the new
notes' bodies if they hold useful detail.

---

## 7. Checking your work

From a clone of this repo:

```bash
python3 -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python tools/lint_vault.py ~/path/to/your/vault
```

Example output:

```
ERROR   projects/LOB.md: unknown skill 'Pyhton' — did you mean 'Python'?
WARNING experience/Club.md: no metrics — add at least one result with a number

6 typed notes checked, 41 freeform notes ignored.

Skill profile the scorer will see (highest level wins):
  deep     Python                       from: Internship (deep), Bot (built)
  shipped  AWS Lambda                   from: Internship (shipped)
  built    C++                          from: LOB (built), COMP2017 (studied)
  studied  Linux                        from: COMP2017 (studied)

Learning targets:
  Linux                        by 2027-02

1 errors, 1 warnings.
```

- **ERROR** means the scorer can't use the note correctly. Fix all of these.
- **WARNING** means the note works but is weak. Fix these when you can.
- `--export profile.json` writes the skill profile as JSON. That file is what the
  scorer will read.

The checker exits with code 1 when there are errors. So you can later run it in
GitHub Actions on every push to the vault, and get a red cross whenever a note
breaks the contract.

---

## 8. Putting the vault on GitHub

1. Create a **private** repository, for example `baotichnguyenn/vault`.
2. In the vault folder, add a `.gitignore`:
   ```
   .obsidian/workspace.json
   .obsidian/workspace-mobile.json
   .trash/
   .DS_Store
   ```
3. Commit and push. Optionally, install the community plugin **Obsidian Git**
   so the vault commits and pushes itself every few minutes.
4. Tell Claude the repository name, so the evening scoring task can read it.

---

## 9. Common mistakes

| Mistake | Why it hurts | Fix |
|---|---|---|
| Same skill in two lists in one note | Confusing; only the highest counts anyway | Keep the highest list only |
| Generic skill names ("backend", "AI") | Ads never match them | Use concrete names: `FastAPI`, `PyTorch` |
| Course skills marked `built` | Inflates scores; interviews expose it | `studied`, unless it's a real project |
| Metrics without numbers | The report can't show impact | "4h → 15min", "1.2M rows/day" |
| Many tiny skill notes for one thing | Splits evidence | One note, other names in `aliases` |
| A non-skill note named like a skill (`learning/Linux.md`) | `[[Linux]]` could point at either note | Skill notes own the bare name; call the other one `Learning Linux.md` |
| Editing the scorer to fix a wrong level | Hides the real problem | Fix the note |

---

## 10. Changing the contract

The schema is yours. To change it:

1. Edit `schema/vault-note.schema.json`.
2. Update this guide in the same commit.
3. If old notes stop passing, bump `schema_version` and note what changed below.

| Version | Date | Change |
|---|---|---|
| 1 | 2026-12-04 | First version |

# Secrets and settings

**Rule:** secret values never go into this repo, an issue, a commit message, or a
chat with an AI. You type them into GitHub yourself. Code reads them from
environment variables with the names below.

GitHub has two kinds of settings for Actions:

- **Secrets** are encrypted. Nobody can read them back after saving, and Actions hides them in logs.
- **Variables** are plain text. Use them for values that aren't sensitive.

Both are under: repo → **Settings → Secrets and variables → Actions**.

---

## What to set, and when

| Name | Kind | Value | Used by | Needed from |
|---|---|---|---|---|
| `SMTP_USERNAME` | Secret | your Gmail address, e.g. `you@gmail.com` | email workflow | build step 4 |
| `SMTP_PASSWORD` | Secret | Gmail **app password** (16 letters, see below). Not your normal password. | email workflow | build step 4 |
| `REPORT_TO` | Secret | where the daily report goes (can be the same address) | email workflow | build step 4 |
| `SMTP_HOST` | Variable | `smtp.gmail.com` | email workflow | build step 4 |
| `SMTP_PORT` | Variable | `465` | email workflow | build step 4 |
| `REPORT_TIMEZONE` | Variable | `Asia/Ho_Chi_Minh` (change to `Australia/Sydney` when you're back in Sydney) | report dates, schedule | build step 4 |
| `FETCH_CONTACT` | Variable | an email or URL, sent in the fetchers' `User-Agent` so site owners can contact you instead of blocking you | fetchers | build step 3 |

### Not needed now

| Name | When you would need it |
|---|---|
| `ANTHROPIC_API_KEY` (or another LLM key) | Only if scoring moves from the Claude scheduled task into GitHub Actions. |
| `VAULT_READ_TOKEN` | Only if a workflow in *this* repo must read your private vault (for example, to export `profile.json` on a schedule). It would be a fine-grained personal access token with **read-only Contents** access to the vault repo and nothing else. |

### Access that is not a secret

The evening scoring task runs as Claude and reaches GitHub through the
**Claude GitHub App**. Install it on these two repos only:

- `baotichnguyenn/job-radar` (read + write: it commits the report)
- your vault repo (read)

Install or change it at <https://github.com/apps/claude/installations/select_target>.

---

## Creating the Gmail app password

1. Go to <https://myaccount.google.com/security> and turn on **2-Step Verification**.
   Google only shows the app-password page once this is on.
2. Open <https://myaccount.google.com/apppasswords>.
3. Name it `job-radar` and click **Create**.
4. Copy the 16-letter code. Google shows it **only once**.
5. Paste it straight into the `SMTP_PASSWORD` secret (next section). Don't save it anywhere else.

If it ever leaks, delete it on the same page and create a new one. Your normal
Google password is unaffected.

---

## Adding secrets and variables

### Option A: GitHub website

Repo → **Settings → Secrets and variables → Actions**.
- **Secrets** tab → **New repository secret** → name + value → **Add secret**.
- **Variables** tab → **New repository variable** → name + value.

### Option B: GitHub CLI

```bash
# Secrets: gh asks you to paste the value, so it never lands in your shell history.
gh secret set SMTP_USERNAME --repo baotichnguyenn/job-radar
gh secret set SMTP_PASSWORD --repo baotichnguyenn/job-radar
gh secret set REPORT_TO     --repo baotichnguyenn/job-radar

# Variables: not sensitive, so passing the value inline is fine.
gh variable set SMTP_HOST       --body smtp.gmail.com   --repo baotichnguyenn/job-radar
gh variable set SMTP_PORT       --body 465              --repo baotichnguyenn/job-radar
gh variable set REPORT_TIMEZONE --body Asia/Ho_Chi_Minh --repo baotichnguyenn/job-radar
gh variable set FETCH_CONTACT   --body you@example.com  --repo baotichnguyenn/job-radar

# Check (shows names only, never values)
gh secret list   --repo baotichnguyenn/job-radar
gh variable list --repo baotichnguyenn/job-radar
```

---

## Running locally

For running fetchers or sending a test email from your laptop:

```bash
cp .env.example .env      # .env is in .gitignore, so it is never committed
# fill in .env, then:
set -a; source .env; set +a
```

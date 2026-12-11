**Discovery:** D12 — Can Someone Else Run Your App? Can someone who isn't you run your app from your repository, using only your README? Record every step that broke, and how you fixed it.
**Name:** [your name]
**Date:** [submission date]
**AI tool used:** Claude Code
**Conversation link(s):** [paste share link: the fresh-clone run, the README fixes, and Part 3]
**Time spent:** [roughly, in minutes]

### 1. What I did

- **No partner.** I couldn't find a classmate to swap with over the break, so I did this solo. Claude Code stood in as the classmate: it cloned fresh, followed my README and nothing else, and logged every break before fixing anything. That's weaker than a real swap in two ways, covered in section 3.
- **Part 1.** I checked my README against the assignment's five items. All five were there: Python 3.13 and PostgreSQL 17 with the brew commands, the `git clone` line, `.env.example` with every variable name, `runserver` and the address, and `pytest`. Before the run I predicted the first break: **`git clone`, because my repo is private and the README never says so.**
- **Part 2.** I cloned into a scratch folder, in a shell with nothing inherited (`env -i`, Homebrew on the `PATH` and nothing else, no virtualenv, no `PG*` variables). I ran each README command in order and then used the app as both people: barber and client.
- **Part 3.** I fixed the README and the test config and pushed, then cloned again into `~/fresh-test` and ran the fixed README from top to bottom. Then I deleted `fresh-test` and the throwaway databases.
- **Commits:** fixes https://github.com/10millii/nolimitcutz/commit/d16c469, Part 3 proof https://github.com/10millii/nolimitcutz/commit/f52161c, and the decision note https://github.com/10millii/nolimitcutz/commit/e813820 (ADR 0009).

### 2. Artifact

#### Part 2 · The run, from a fresh clone of `7d4531d`

| Step | What the README said | What happened | How it got fixed |
| --- | --- | --- | --- |
| 1. Clone | `git clone https://github.com/10millii/nolimitcutz && cd nolimitcutz` | **Broke.** `fatal: could not read Username for 'https://github.com'`. The repo is private, and to a stranger GitHub just says "not found". | README now opens with **Access first**: the repo is private, so ask for a collaborator invite, accept it, and sign in with `gh auth login`. The real fix is on GitHub: add the instructor as a collaborator. I carried on as an invited collaborator. |
| 2. Database | `createdb nolimitcutz` | **Broke.** `database "nolimitcutz" already exists`, exit 1. On my laptop that's because the database is already there, but anyone re-running the steps would hit it too and might stop. | README comment: `"already exists" is fine: carry on`. |
| 3. venv, pip | `python3.13 -m venv .venv`, `pip install -r requirements.txt` | Worked | Nothing |
| 4. .env | `cp .env.example .env`, `set -a; source .env; set +a` | Worked. Every line is commented out, so nothing changes. | Nothing |
| 5. migrate | `manage.py migrate` | Worked | Nothing |
| 6. Barber | `create_barber --email … --name …` | Worked. The password prompt isn't mentioned in the README, so it came as a surprise. | README: `# asks for a password` |
| 7. Tests | `.venv/bin/pytest` | Passed, but noisily: `138 passed, 88 warnings`. All 88 were `No directory at: …/staticfiles/`. Nobody running it can tell whether that's a problem. | `pyproject.toml` filters that one message, only under pytest (ADR 0009). README says to expect "138 passed". |
| 8. Server | `runserver`, open http://127.0.0.1:8000/ | Worked | Nothing |
| 9. Use it | "Sign in as the barber, set hours on **Hours**, add a service on **Services** … clients book under **Book**" | Worked end to end: set hours, added a 45-minute Fade, signed up a client, booked Tue Dec 1 at 9:00am, and the client's **My appointments** showed it. The README didn't say the front page *is* the sign-in form. | README: "The front page is the sign-in form. Sign in with the email and password you gave `create_barber`". |

#### Part 3 · Proof from `~/fresh-test` at `d16c469`

| Step | Result |
| --- | --- |
| `git clone … fresh-test` | OK |
| `createdb` | OK. I ran it a second time on purpose: "already exists", exit 1, and the README now says to carry on. |
| venv, `pip install`, `.env` | OK |
| `migrate` | OK |
| `create_barber` | OK, "Barber account created" |
| `pytest` | **`138 passed`**, no warnings |
| `runserver`, open http://127.0.0.1:8000/ | 200, the sign-in form. Barber sign-in went to **Hours**. |

#### Key part of the session

My messages are quoted as I sent them. Claude Code's replies are condensed.

> **Me:** i dont have someone to work with so just do this as mine only

Claude Code said first that it isn't a true outsider, because it can read my code. It agreed to run the README commands literally and only look at the code after something broke. It wrote the prediction into the hand-in before cloning anything. Its first unauthenticated clone failed exactly as predicted.

It also kept its own mistakes out of my break table. Two failures were its own fault: its scripted shell had no keyboard for the password prompt, and it didn't URL-encode the `+` in a booking time. It said so instead of logging them as README faults.

> **Me:** yes push it and do part 3

It pushed the fixes, cloned into `~/fresh-test`, ran every step and recorded the exit codes. Then it deleted the folder and the test databases, and pushed the Part 3 results.

### 3. Claim

Yes, someone else can run NOLIMITCUTZ from the repository using only the README, once they have access. The one break that would have stopped a grader cold was the first command: a private repo with no instructions for getting access. Everything after that worked. The other fixes were about whether a grader can *trust* what they see: an "already exists" error that's actually fine, 88 warnings that are actually harmless, and a front page that is the sign-in form.

What this run doesn't prove: it was my own laptop, so Python 3.13, Postgres 17 and Homebrew were already installed. The install steps never got a real test. And the "classmate" could read my code, so it wasn't a true stranger.

### 4. Question

Running it on my own machine, even in a clean shell, never tests the install steps. Is that good enough for the December grading, or should I find a clean machine (or a fresh macOS user account) and do the whole install from scratch?

### 5. Reflection

[Your own words. Some starting points from what happened: the prediction was right, but you only knew it after writing it down. The README already listed every step, yet "already exists" and 88 warnings would still have made a grader doubt it. And doing it solo meant you never saw the README through a real stranger's eyes.]

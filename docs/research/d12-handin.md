# D12 · Hand-in pack

Raw material for the Discovery Log. Not part of the log itself.

## How this was run

No partner was available over the break, so this is a solo run. Claude Code was the "classmate". It cloned fresh, followed `README.md` and nothing else, and logged every break below before fixing anything.

Limits of a solo run, to name in the log:

- **Same laptop.** Homebrew Python 3.13 and Postgres 17 were already installed, and a `nolimitcutz` database already existed. Install steps couldn't break the way they would on a clean machine. To stand in for one, the run used a clean shell: no virtualenv, no `PG*` variables, Homebrew on `PATH` only.
- **Not a stranger.** The agent can read the code. It ran the README commands literally and only read the code after something broke, to explain why.

## Part 1 · What the README covers

| Assignment asks for | README has it? |
| --- | --- |
| What to install, which versions | Yes: Python 3.13, PostgreSQL 17, the brew commands |
| How to get the code | Yes: `git clone https://github.com/10millii/nolimitcutz` |
| Secrets, names only, `.env.example` | Yes. `.env.example` lists every variable, and none is needed locally. Values are commented out, not `YOUR_KEY_HERE`; the file explains why (an empty `DJANGO_SECRET_KEY=` stops Django) |
| Commands to start, address to open | Yes: `runserver`, http://127.0.0.1:8000/ |
| How to run tests | Yes: `.venv/bin/pytest` |

**Prediction, written before the run:** the first break is `git clone`. The repo is private, and the README never says so or tells the grader to ask for access. A stranger would hit "Repository not found" on the very first command.

## Part 2 · The run

Run on Nov 30 from a fresh clone of `7d4531d` (origin/main) into a scratch folder, in a shell with nothing inherited (`env -i`, Homebrew on `PATH` only).

| Step | What the README said | What happened | How it got fixed |
| --- | --- | --- | --- |
| 1. Clone | `git clone https://github.com/10millii/nolimitcutz && cd nolimitcutz` | **Broke.** `fatal: could not read Username for 'https://github.com'`. The repo is private, and to a stranger GitHub just says "not found". | README now opens with **Access first**: the repo is private, ask for a collaborator invite, accept it, sign in with `gh auth login`. The real fix is on GitHub: add the instructor as a collaborator before Dec 11. Continued the run as an invited collaborator. |
| 2. Database | `createdb nolimitcutz` | **Broke (same-laptop only).** `database "nolimitcutz" already exists`, exit 1. A grader re-running the steps would hit this too and might stop. | README comment: `"already exists" is fine: carry on`. For the rest of the run I used a separate database (`PGDATABASE=nolimitcutz_d12`) so I didn't touch the real dev data. |
| 3. venv, pip | `python3.13 -m venv .venv`, `pip install -r requirements.txt` | Worked. Only a "new pip available" notice. | Nothing. |
| 4. .env | `cp .env.example .env`, `set -a; source .env; set +a` | Worked. Every line is commented out, so nothing changes. | Nothing. |
| 5. migrate | `manage.py migrate` | Worked. | Nothing. |
| 6. Barber | `create_barber --email … --name …` | Worked once given a password. (In my scripted shell it crashed with `EOFError`, because there was no keyboard to answer the prompt. A person gets the prompt, so this isn't a README fault.) `BARBER_PASSWORD`, which the README documents, skipped the prompt. | README now says `# asks for a password`. |
| 7. Tests | `.venv/bin/pytest` | Passed, but noisily: `138 passed, 88 warnings`. All 88 were WhiteNoise's `No directory at: …/staticfiles/`. A grader can't tell if 88 warnings means something's wrong. | `filterwarnings` in `pyproject.toml` ignores that one message (the folder only exists after `collectstatic` on deploy). Now `138 passed`, no warnings. README says to expect "138 passed". |
| 8. Server | `runserver`, open http://127.0.0.1:8000/ | Worked. | Nothing. |
| 9. Use it | "Sign in as the barber, set hours on **Hours**, add a service on **Services** … clients book under **Book**" | Worked end to end. Signed in as the barber, set Mon–Sun 9–6, added a 45-min Fade, signed up a client, booked Tue Dec 1 9:00am. The client's **My appointments** showed it. Today showed the empty state ("every time that fits is taken or has passed") because it was already evening. The README didn't say the front page *is* the sign-in form. | README: "The front page is the sign-in form. Sign in with the email and password you gave `create_barber`". |

Not covered by the README, and left alone: Windows. The README now says it's written for macOS, with a one-line note for Linux.

**Prediction vs reality:** right. The clone was the first break, and the only one that would have stopped a grader cold. Everything after that worked. The other fixes are about a grader *trusting* what they see ("already exists", 88 warnings).

## Part 3 · Proof from a fresh clone

Fixes pushed as `d16c469`. Then a fresh clone into `~/fresh-test`, in a clean shell (`env -i`), following only the fixed README. Each step's exit code:

| Step | Result |
| --- | --- |
| `git clone … fresh-test` | OK at `d16c469` (signed in as a collaborator) |
| `createdb` | OK. Run twice on purpose: the second time it says "already exists", exits 1, and the README now says to carry on |
| venv, `pip install` | OK |
| `cp .env.example .env`, source it | OK |
| `migrate` | OK |
| `create_barber` | OK, "Barber account created" |
| `pytest` | **`138 passed`**, no warnings |
| `runserver`, open http://127.0.0.1:8000/ | 200, the sign-in form. Barber sign-in goes to **Hours** |

It runs from a fresh clone using only the README. `fresh-test` and the throwaway databases were deleted afterwards.

**Still on me before Dec 11:** add the instructor as a GitHub collaborator. Nothing in the README can fix a private repo.

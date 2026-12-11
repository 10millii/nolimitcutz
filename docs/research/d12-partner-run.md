# D12 partner run: got-next-capstone

**Repo:** https://github.com/justinmartinez4040/got-next-capstone
**Run on:** 2026-12-01, my laptop, clean shell (`env -i`)
**Rule:** README only. Log the break before fixing it. Don't read their code to get unstuck.

## Prediction (before cloning)

First break will be: **the install step**, because it needs the right versions and settings, and the README may not say which ones a stranger needs.

## The run

| Step | What the README said | What happened | How I got past it |
| --- | --- | --- | --- |
| 1. Get the code | `git clone https://github.com/justinmartinez4040/got-next-capstone.git`, `cd got-next-capstone`. It also explains why the folder name differs from the app name (CrowdCall). | Worked. Public repo, no sign-in, 203 objects. | Nothing |
| 2. Install first | "Node.js 24 (built and tested on v24.13.1). Check yours with `node -v`. Version 20.6 or newer is needed for the helper scripts." Also Git. | **Broke.** `node -v` → `zsh: command not found: node`. Node isn't installed on my laptop at all (no Homebrew Node, no nvm/volta/fnm). The README says which version but not how to install it. **My prediction was right.** | `brew install node@24`, then `export PATH="/opt/homebrew/opt/node@24/bin:$PATH"`, because Homebrew's `node@24` isn't put on the PATH automatically. `node -v` → `v24.23.0`. That's newer than his tested v24.13.1, but the same major version. Suggested fix: add the install command, e.g. `brew install node@24` for Mac, or a link to nodejs.org. |
| 3. Install the packages | `npm install` | Worked, but noisily. 36 packages added, then: **"2 high severity vulnerabilities"** (both in `react-router` 7.18.4, fix available via `npm audit fix`), a warning that `fsevents` has install scripts that weren't allowed to run, and an npm upgrade notice. The README mentions none of it, so a stranger can't tell whether it's safe to carry on. | Carried on. I didn't run `npm audit fix`, because it would change his lockfile. Suggested fix: bump `react-router-dom` and commit the lockfile, and add a README line saying the `fsevents` warning is fine to ignore. |
| 4. Add your secrets | `cp .env.example .env`, then replace each `YOUR_KEY_HERE`. "Ask the project owner (Justin Martinez) to send you the keys privately." | **Blocked until the owner replied.** A stranger can't get past this alone. His first reply was the steps again without the keys; I had to ask a second time for the actual URL and anon key. | Justin sent the Supabase URL and anon key privately. I pasted them into `.env` and left `WEATHER_KEY` alone, as the README says. Suggested fix: say in the README how to reach him and that he'll send the two values. Or add a "make your own Supabase project" route, if there's a migration file to set one up. |
| 5. Check the connection | `npm run check-connection` | Worked: `connected`. | Nothing |
| 6. Start the app | `npm run dev`, open the address it prints (usually http://localhost:5173) | Worked. The app opened at http://localhost:5173. | Nothing |
| 7. Use it | **Nothing.** The README stops at "open the address". It doesn't say what to do first, who the users are, or what a working run looks like. | I made an event called "runs". The page then showed the event and a link, and nothing told me what the link was for or what to do next. Clicking the link opened the event page, which looked the same as the screen right after creating the event. As the event's creator I couldn't tell whether anything had changed or what I was meant to do there. Opened the same event in three windows (two Chrome, one Safari): each shows the name, place (Barnes), time, "Crowd: 0", the link, and an **Edit** button. There's no way to join or call next on any of them. | Couldn't get further. Justin confirmed joining isn't built yet and he's going to add it. Suggested fix: say in the README what works so far (create, view, edit an event) and that joining is coming. |
| 8. Run the tests | `npx playwright install`, load `supabase/test-seed.sql` in "your Supabase project" SQL Editor, `npm run test:e2e` | **Partly blocked.** (Run by Claude Code at my request, not by me.) `npx playwright install` worked but downloaded Chrome, Firefox and WebKit when the config only uses Chrome. I couldn't do the seed step: I only have the keys, not access to his Supabase dashboard. Ran the tests anyway: **15 passed, 1 failed, 4 did not run.** The failure was `Seed Delete Me missing: re-run supabase/test-seed.sql`, exactly what the README warns about. The other seed events were already in his database from his own runs. | Couldn't fix it without dashboard access. Suggested fix: invite testers to the Supabase project, or have a script load the seed with the keys, and use `npx playwright install chromium` to skip the unused browsers. |

## What my laptop did that their README didn't say

- Homebrew was already installed, so `brew install node@24` worked. A stranger without Homebrew would need another route (nodejs.org installer).
- Git was already installed.

## Used it as each kind of user

-

## Product notes for my partner (not README breaks)

- Spectators: if people in the gym are just watching and not playing, how does the app know who has next? Check this when using it as each kind of user.
- **No way to join** (Justin confirmed it isn't built yet). The event page shows "Crowd: 0" but has no button or form to add yourself, so the crowd can't change and there's no "who's next" list yet. So the spectator question can't be tested; it's a question for whatever join flow comes next.
- **Edit shows for everyone.** The Edit button appears in every window, including Safari, which is a different browser with no shared sign-in. If anyone with the link can edit the event, that's worth checking.
- **Stale time.** One window still shows Tue Dec 1, 4:21 PM; the other two show Wed Dec 2, 4:30 PM for the same event. Open pages don't update when the event is edited; you have to refresh.
- **Copy link button pushed off-screen** in the narrower Chrome windows. The long URL box takes the full width, so on a phone the button may be unreachable.
- Small: Chrome shows "Wed, Dec 2, 2026, 4:30 PM" and Safari "… at 4:30 PM". That's just browser date formatting and is fine.

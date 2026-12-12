# 0006 · Host on Heroku, paid for by the GitHub Student Pack credit

**Date.** 2026-10-22
**Status.** Decided. Closes architecture D2.

**Context.** The app needs a live URL by Dec 11 with real Postgres (the exclusion constraint, ADR 0002), deploys from git, and one long-running Python process. I have no hosting budget. Prices below are from third-party pages checked Sept 2026, not from the hosts' own pricing pages.

**Decision.** Heroku: one web process plus the smallest Heroku Postgres plan, paid for by the GitHub Student Developer Pack's Heroku credit (reported as $13 a month for 24 months). gunicorn serves the app, WhiteNoise serves static files, and migrations run in Heroku's release phase on every deploy.

**Why not the alternative.** Railway's Hobby plan never sleeps, but it costs real money: $5 a month plus usage, with no ceiling unless I set one. Render's free tier would cost nothing until its free Postgres expired 30 days after creation, partway through the semester, and was then deleted. What I give up with Heroku: headroom. The app runs on a Basic dyno, which stays awake but costs up to $7 a month (the cheaper Eco tier sleeps when idle). With Postgres at up to $5, that's $12 of the $13 credit. I'm also tied to a student verification I don't control.

**What would change my mind.** If the Student Pack verification fails or the credit no longer covers one app plus the smallest Postgres, I'd move to Railway with a hard spending limit. Nothing in the code is Heroku-specific except the `Procfile` and reading `DATABASE_URL`, so moving is an afternoon's work.

**Update, 2026-12-11.** The trade-off above originally said the app tier sleeps when idle and the site would need opening before any demo. That's only true of Eco dynos. The app went live on a Basic dyno, which doesn't sleep. Costs are from the Heroku CLI at deploy time.

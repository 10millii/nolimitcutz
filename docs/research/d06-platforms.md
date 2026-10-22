# D06 · What would actually run it?

## 1 · What has to exist behind my screens

Written before reading about any platform, in my own words.

1. need to have a schedule of times ranging from x to x from certain dates
2. need to be able to see if a time or day is booked
3. need to be able to choose what type or haircut
4. need to remember my haircut appointment even when i close the tab
5. need to remind me my appointment is coming up
6. need to remember the account of the person whos booking based on login
7. needs to go to the person who books it first and the for other should show that this time is taken when they try to book
8. they find out when they login. they see their appoinment for the day has been cancelled
9. the app would have to live online

## 2 · Platforms against my list

For each cell: covers it / partly / leaves it to me, plus a few words.

| My line | Django | Supabase | Firebase | React (front end) |
|---|---|---|---|---|
| 1. schedule of times | **Partly.** Stores the hours in a database table. Working out which times fit is my own code. | **Partly.** Stores the hours. Working out which times fit is my code, either in the browser or as a database function. | **Partly.** Stores the hours. Working out which times fit is my code, in the browser or a Cloud Function. | **Leaves it to me.** Can draw a list of times, but can't store or work out anything. |
| 2. see if booked | **Partly.** Easy to look up bookings, but deciding a time is "taken" is my code. | **Partly.** Easy to look up bookings, but deciding a time is "taken" is my code. | **Partly.** Easy to look up bookings, but deciding a time is "taken" is my code. | **Leaves it to me.** Shows whatever a back end tells it. |
| 3. choose haircut type | **Covers it.** A table of services, plus a free admin page where the barber can add them. | **Partly.** A table of services. The barber edits it in Supabase's dashboard or a page I build. | **Partly.** A collection of services. The barber edits it in Google's console or a page I build. | **Partly.** Draws the picker; the list itself has to come from a back end. |
| 4. remember my appointment | **Partly.** Saves to a database, but the database is a separate thing (Postgres or SQLite) I have to set up. | **Covers it.** The database is included and hosted for me (it's Postgres). | **Covers it.** The database is included and hosted for me (Firestore, not a SQL database). | **Leaves it to me.** Forgets everything when the tab closes. |
| 5. reminders (cut this semester) | **Partly.** Can send email, but sending it *at the right time* needs a separate scheduled job. | **Partly.** Has scheduled jobs and server functions, but sending email or texts needs another service. | **Covers it best.** Push notifications to phones are built in, and scheduled functions can send them. Needs the paid plan. | **Leaves it to me.** |
| 6. login | **Covers it.** Accounts, passwords and "remember me" are built in. | **Covers it.** Built-in login, including email and Google sign-in. | **Covers it.** Built-in login, including email and Google sign-in. | **Leaves it to me.** Needs a back end to check who you are. |
| 7. first one gets the slot | **Partly.** Django passes the rule to the database. Postgres can enforce it, SQLite can't. So it depends on which database I pick. | **Covers it, if I write the rule.** It *is* Postgres, so the same database rule that stops overlapping bookings works here. I'd write it in SQL myself. | **Partly.** It can make sure only one person claims a specific record, but it has no "these two time ranges overlap" rule. Every possible slot would have to be its own record, which breaks when haircuts are different lengths. | **Leaves it to me.** Two browsers can't decide who was first. |
| 8. client sees cancellation | **Covers it.** Next time they open their page it shows cancelled. It can't push it to their screen live without an add-on. | **Covers it, plus live.** Shows on next open, and can push the change to an open screen. | **Covers it, plus live.** Shows on next open, and updates open screens live. | **Leaves it to me.** Shows it once a back end says so. |
| 9. lives online | **Leaves it to me.** Django isn't a host. I need a separate service to run it and the database. | **Partly.** Hosts the database, login and API. My front end pages need hosting somewhere else. | **Covers it.** Hosts the database, login, functions and the front end pages. | **Leaves it to me.** Needs somewhere to be hosted. |
| **What can I build the front end in?** | Its own HTML pages (templates), which come built in. Or any front end (React, Flutter) if I add an API package. I'm free to choose. | Anything (React, Flutter, plain HTML, phone apps). But it gives me no front end at all, so I *must* build one separately. | Anything (React, Flutter, phone apps). It gives me no front end either, so I must build one. | It *is* the front end. Web only (React Native is a separate thing for phone apps). |
| **What doesn't it do?** | Hosting, the database itself, live updates, phone apps, scheduled jobs. | Front end, hosting the front end. The browser talks to the database directly, so "only the barber can close a day" has to be written as database security rules. A mistake there means anyone can do it. | Overlap rules (line 7), SQL. Same direct-from-browser security model, with Google's own rules language. | Everything except drawing the screen. |
| **What would it cost?** (money, time to start, hard to leave?) | Free and open source, but hosting and the database may cost money. The tutorial takes a few hours. Leaving means rewriting the code, but the data sits in a normal database I can take with me. | Free tier, but free projects can pause when idle, so check before demo day. Fast to start. Easy-ish to leave: it's standard Postgres and open source. | Free tier, but scheduled functions need a card on file. Fast to start. Hardest to leave: Google-only, and the data is in Firestore's own format. | Free. Takes a while to learn, and needs a build setup. Leaving means rewriting the screens. |

### Skimmed, one line each

 **FastAPI:** a Python framework for building APIs. It gives you less than Django (no built-in login, admin, or pages) and expects a separate front end.
**Streamlit:** a Python tool that turns a script into a web page, aimed at data dashboards. It gives you a user interface whether you wanted one or not, and isn't built for many users booking things.
 **Next.js:** a framework built *on top of* React that also runs code on a server, so it's front end and back end in one.
**Flutter:** Google's toolkit for building phone apps (and web) from one codebase. Front end only, and it pairs naturally with Firebase.

## 3 · Where the categories broke

 **Not everything on the list is the same kind of thing.** Django, FastAPI and Next.js are **frameworks**: I write the code and must host it myself. Supabase and Firebase are **services I rent**: the database, login and hosting already run, and I configure them. That split mattered more than "front end vs back end."
 **Some give a front end whether I want one or not.** Streamlit is entirely its own UI. Django has built-in HTML pages. Next.js is both halves.
**Two aren't alternatives at all.** Next.js is built on React, so it's "React plus a server," not a rival to it. Supabase isn't really a rival to Django either: it's Postgres, so it could be Django's database.
 **What I'd call them instead:** "write-and-host frameworks," "rented back ends," and "screen-only libraries."

## 4 · My two finalists, and what would decide between them

My two finalists are **Django** and **FastAPI**.

I'd pick Django because with FastAPI I'd have to build the admin panel and user authentication myself, and add and set up database migrations myself, all before writing a single booking feature. With five weeks to build, that's time I don't have.

I'd switch if NOLIMITCUTZ needed a phone app. Then the back end would mostly be an API that the app talks to, which is what FastAPI is built for, and Django's built-in pages would matter less.

*Both finalists and the first reason are mine. Claude helped tighten the wording and suggested the switch condition, after I'd tried two that didn't fit this product (high concurrency, microservices, serving ML models).*

**Discovery:** D09 — What Does Your App Actually Send? When your app saves or loads something, what does it actually send, and what comes back? Then call one outside service your product could use, for real.
**Name:** [your name]
**Date:** [submission date]
**AI tool used:** Claude Code
**Conversation link(s):** [paste share link: Part 1 request, curl replay and breakage; Part 2 Calendarific call and commit]
**Time spent:** [roughly, in minutes]

### 1. What I did

- **Part 1.** I picked the barber adding a service, the Create step from my D08 flow. I watched it in Chrome's Network tab, replayed it with curl using the `.env` variable names, and broke it on purpose with bad values, the wrong method and no session.
- **Part 2.** I chose Calendarific, a public holidays API, because the barber already closes days (US-01). I ruled out payments, SMS and email because they're cut from my MVP. I read the docs, signed up, and pasted the key into `.env` myself. I told Claude Code only the variable name. It wrote a `python manage.py holidays` command using Python's built-in `urllib` (no new dependency), and we made one real call, one bad request and one wrong-key call.
- **Commit.** I dictated the commit message. We searched the staged diff for the key before committing, then pushed: https://github.com/10millii/nolimitcutz/commit/ad932c5

### 2. Artifact

#### Part 1 · The request

```
Method:         POST
URL:            http://127.0.0.1:8000/barber/services/add/
What was sent:  Form data: name=D09 Browser, duration_minutes=45, price=40,
                csrfmiddlewaretoken=(hidden), plus my sessionid cookie
Status:         302 Found
What came back: No body. A Location header pointing to /barber/services/.
                The browser followed it with GET /barber/services/ (200),
                which showed "D09 Browser added." and the new service in the list.
```

*[Screenshot: Payload tab of the `add/` 302 row, token scribbled out]*

One click made 13 requests, but only one carried my data. There were two `add/` rows: a GET with status 200 (loading the empty form) and the POST with status 302 (submitting it). `popups-script.js` came from a Chrome extension, not from my app.

#### Part 1 · The same request with curl

```bash
JAR=$(mktemp)
csrf() { awk '$6=="csrftoken"{print $7}' "$JAR"; }
curl -s -c "$JAR" -o /dev/null http://127.0.0.1:8000/
curl -s -b "$JAR" -c "$JAR" -o /dev/null \
  --data-urlencode "csrfmiddlewaretoken=$(csrf)" \
  --data-urlencode "in-email=$BARBER_EMAIL" \
  --data-urlencode "in-password=$BARBER_PASSWORD" http://127.0.0.1:8000/
curl -s -b "$JAR" -c "$JAR" -o /dev/null http://127.0.0.1:8000/barber/services/add/
curl -s -b "$JAR" -D - -o /dev/null \
  --data-urlencode "csrfmiddlewaretoken=$(csrf)" \
  -d "name=D09 Fade&duration_minutes=30&price=35" \
  http://127.0.0.1:8000/barber/services/add/
```

```
sign in: 302 -> http://127.0.0.1:8000/barber/hours/
HTTP/1.1 302 Found
Location: /barber/services/
```

curl got the same 302 and Location as the browser. There were two differences:
- **One row instead of two.** curl only follows a redirect when you add `-L`.
- **Three extra requests first:** get a CSRF cookie, sign in, then get a fresh token. The browser had already done all of that.

#### Part 1 · Breakage

| What I changed | Status | What came back | Is that what a user should see? |
|---|---|---|---|
| Length 20 minutes | 200 | Form shown again: "Use 15 minute steps, like 30, 45 or 60." | Yes. It says how to fix it. |
| Price −5 | 200 | "The price can't be negative." | Yes |
| Name left empty | 200 | "Give it a name, like Cut." | Yes |
| PUT instead of POST | 403 | "CSRF verification failed. Request aborted. CSRF token missing." | No, but my app never sends PUT. Django only reads the token from a POST, so other methods are rejected before my code runs. |
| Signed out, edit service #999 | 302 | Redirect to sign in, not 404 | Yes. A stranger can't find out which IDs exist. |

#### Part 2 · Calendarific: three answers from the docs

**How do I prove who I am?** I pass my key directly in the URL as a query parameter (`?api_key=...`) with every request. Calendarific doesn't use HTTP headers like standard Bearer tokens. That makes it really simple to query with urllib, but it's also why the API key shows up in standard URL logs and why I had to sanitize my script to print `YOUR_KEY_HERE` instead.

**What are its limits, and what happens when I go over?** My free account gets 500 requests per month. Every single HTTP hit counts against the budget, including my bad request for country ZZ and the unauthorized key test. When I hit 500 calls, Calendarific rejects any further requests with 429 Too Many Requests (`rate_limit_exceeded`) until my monthly quota resets.

**What does one request look like?** It's a standard HTTPS GET request sent to their holidays endpoint with my key and target filters attached as URL parameters:

```
GET https://calendarific.com/api/v2/holidays?api_key=YOUR_KEY_HERE&country=US&year=2026&month=12
```

It sends back JSON: a `meta.code` and a `response.holidays` list, with a name, date and type for each holiday.

#### Part 2 · The real call

```
$ python manage.py holidays --country US --year 2026 --month 12
GET https://calendarific.com/api/v2/holidays?api_key=YOUR_KEY_HERE&country=US&year=2026&month=12
Status: 200
53 holidays
2026-12-01  World AIDS Day  (United Nations observance)
2026-12-05  Chanukah/Hanukkah (first day)  (Jewish holiday)
2026-12-24  Christmas Eve  (State Holiday)
2026-12-25  Christmas Day  (Federal Holiday)
2026-12-31  New Year's Eve  (State Holiday)
… (53 in all)
```

#### Part 2 · Breakage

| What I changed | Status | What came back |
|---|---|---|
| Bad request: country `ZZ` (doesn't exist) | **200** | `{"meta": {"code": 200}, "response": []}` |
| Wrong key | **401** | `"error_type": "auth failed"`, `"error_detail": "Missing or invalid api credentials."` |

#### Key part of the session

My messages are quoted as I sent them. Claude Code's replies are condensed.

> **Me:** the key is in CALENDARIFIC_KEY

Claude Code checked that the variable existed, had no stray spaces, and that `git status` didn't list `.env`. It never printed the key. It then made the three calls, printing `YOUR_KEY_HERE` in place of the key every time.

I dictated the commit message. Claude Code staged only the command and the hand-in doc, then searched the staged diff for my key, my barber password and any long key-like string before committing. Nothing was found. It pushed only when I said:

> **Me:** git push

### 3. Claim

In my stack, what carries the data is an ordinary HTML form POST answered by a 302 redirect, not a JSON API. The "response" is the next page. The server, not the browser, is what keeps bad data out: curl skipped every browser-side check, and every bad value was still rejected. Calendarific is the opposite case. It answered a request for a country that doesn't exist with `200` and an empty list, so a typo looks exactly like "no holidays".

### 4. Question

If holidays became a real feature, should the app call Calendarific every time the barber opens Close days, or fetch the year once and store it? The free plan allows 500 calls a month, errors count too, and a bad request can still come back as 200.

### 5. Reflection

Doing this assignment taught me two big things about working with outside APIs:

First, outside APIs don't always handle bad data the way you'd expect. In my own app, if someone types in bad info, the server catches it right away and shows an error. But when I asked Calendarific for holidays in a fake country (ZZ), it didn't throw an error at all—it just gave me a 200 OK with an empty list. It showed me that you can't just trust a success code; your own code has to be smart enough to check if the data actually makes sense.

Second, keeping secret keys safe takes extra effort. Putting the API key right in the URL query string makes it really easy to send requests using Python's built-in urllib, but it also means that key can easily leak into log files or terminal screens. Having the script print YOUR_KEY_HERE instead of the real key was a great lesson in making sure secret stuff doesn't accidentally get exposed when debugging or printing output.

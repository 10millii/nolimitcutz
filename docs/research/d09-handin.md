# D09 · Hand-in pack

Raw material for the Discovery Log. Not part of the log itself.

## Part 1 · Watch your own app

**Action:** the barber adds a service (the D08 Create flow).

### The request, as the browser showed it

Chrome DevTools, Network tab, Keep log on. Added *D09 Browser*, 45 minutes, $40.

```
Method:     POST
URL:        http://127.0.0.1:8000/barber/services/add/
What was sent:
            Form data (Payload tab):
              name              = D09 Browser
              duration_minutes  = 45
              price             = 40
              csrfmiddlewaretoken = (a CSRF token)
            Plus the sessionid cookie, which is how the server knows I'm the barber.
Status:     302 Found
What came back:
            No body (0.5 kB, all headers). A Location header: /barber/services/
            The browser followed it on its own with a GET /barber/services/ (200),
            which showed "D09 Browser added." and the new service in the list.
```

Screenshot: Payload tab of the `add/` 302 row, token scribbled out. Checked against the file above: name, duration_minutes and price match.

### What else was in the Network tab

13 requests for one click. Only one carried my data.

| Row | Status | What it is |
|---|---|---|
| `add/` | 200 | GET: loading the empty form when I clicked "Add a service" |
| **`add/`** | **302** | **POST: the request that carried my data** |
| `services/` | 200 | The browser following the redirect. Initiator column says `add/`. |
| `styles.css`, `app.css`, font, Google Fonts css | 200 | Files the page needs. Mostly from cache. |
| `popups-script.js` | 200 | Not from my app. A Chrome extension (initiator `helpers.js`). |

Why there's no JSON: my stack is Django with server-rendered templates. The browser sends an ordinary form POST and gets back a redirect, then a whole HTML page. There is no API in between returning data. The "data that came back" is the next page.

### Same request without the app (curl)

Credentials are read from `.env` by variable name (`BARBER_EMAIL`, `BARBER_PASSWORD`), never typed out.

```bash
JAR=$(mktemp)
csrf() { awk '$6=="csrftoken"{print $7}' "$JAR"; }

# 1. Load the sign-in page to get the csrftoken cookie
curl -s -c "$JAR" -o /dev/null http://127.0.0.1:8000/

# 2. Sign in as the barber -> 302 to /barber/hours/, sets sessionid
curl -s -b "$JAR" -c "$JAR" -o /dev/null \
  --data-urlencode "csrfmiddlewaretoken=$(csrf)" \
  --data-urlencode "in-email=$BARBER_EMAIL" \
  --data-urlencode "in-password=$BARBER_PASSWORD" \
  http://127.0.0.1:8000/

# 3. Load the add form again (signing in rotates the CSRF token)
curl -s -b "$JAR" -c "$JAR" -o /dev/null http://127.0.0.1:8000/barber/services/add/

# 4. The same request the app makes when I click "Add service"
curl -s -b "$JAR" -D - -o /dev/null \
  --data-urlencode "csrfmiddlewaretoken=$(csrf)" \
  -d "name=D09 Fade&duration_minutes=30&price=35" \
  http://127.0.0.1:8000/barber/services/add/
```

What came back:

```
sign in: 302 -> http://127.0.0.1:8000/barber/hours/
HTTP/1.1 302 Found
Content-Type: text/html; charset=utf-8
Location: /barber/services/
```

**Same as the browser?** Same request, same 302, same Location. Two differences:

- The browser showed two rows (POST then GET). curl stopped at the 302, because it doesn't follow redirects unless told to (`-L`).
- curl needed three requests first that the browser did for me without my noticing: get a CSRF cookie, sign in, get a fresh token. In the browser I was already signed in, and the form page already had the token in a hidden field.

First attempts failed (sign in returned 200, the form shown again with "That email and password don't match"). The password in `.env` had a leading space and didn't match the local barber account. Reset it with `python manage.py changepassword`.

### Breakage

All sent with curl, signed in as the barber unless noted.

| What I changed | Status | What came back | Is that what a user should see? |
|---|---|---|---|
| Length 20 minutes | 200 | Form shown again: "Use 15 minute steps, like 30, 45 or 60." | Yes. Plain words, says how to fix it. |
| Price −5 | 200 | "The price can't be negative." | Yes |
| Name left empty | 200 | "Give it a name, like Cut." | Yes |
| Length 99999 | 200 | "A service is between 15 minutes and 8 hours long." | Yes |
| Length "thirty" | 200 | "Enter a whole number." | Mostly. "Enter the minutes as a number" would be clearer. Django's default message. |
| PUT instead of POST | 403 | Django page: "CSRF verification failed. Request aborted. CSRF token missing." | No, but only a hand-made request can get here. Django only reads the token from a POST body, so any other method is turned away before my code runs. |
| DELETE instead of POST | 403 | Same CSRF page | Same as PUT |
| POST with no session and no token (signed out) | 403 | CSRF failure page | Only a forged request gets here. This is the protection working. |
| Signed out, GET the add page | 302 | Redirect to `/?next=/barber/services/add/` | Yes. Sign in, then land back on the form. |
| Signed out, edit a service that doesn't exist (`/barber/services/999/edit/`) | 302 | Sign-in redirect, not 404 | Yes. A stranger can't tell which IDs exist. |

**What I learned:** curl skips the browser's `min`/`step` checks on the number fields, and none of the bad values got in anyway. The server checks every field itself. Nothing in this table reached the database.

**A mistake worth noting:** one early "empty name" attempt actually sent "Fade". The script filled in a default when the name was blank, so it created a real service. Caught it by checking the database, deleted it (no bookings), reran with a truly empty name. A test can lie about what it sent.

## Part 2 · Someone else's service

### Service chosen

**Calendarific** (calendarific.com), public holidays by country and year. Why it fits: the barber already closes days (US-01). Knowing the holidays ahead is the obvious next question. Not a feature yet, just one call.

Payments, SMS and email were ruled out: CLAUDE.md cuts them for the semester. Maps was close to "shop discovery", also cut.

### Three answers from the docs

*In my own words, from calendarific.com/api-documentation.*

1. **How do you prove who you are?**
   I pass my key directly in the URL as a query parameter (`?api_key=...`) with every request. Calendarific doesn't use HTTP headers like standard Bearer tokens. That makes it really simple to query with urllib, but it's also why the API key shows up in standard URL logs and why I had to sanitize my script to print `YOUR_KEY_HERE` instead.

2. **What are its limits, and what happens when you go over?**
   - **Limit:** my free account gets 500 requests per month.
   - **Quota tracking:** every single HTTP hit counts against the budget, including my bad request for country ZZ and the unauthorized key test.
   - **Exceeding the limit:** when I hit 500 calls, Calendarific rejects any further requests with an HTTP error status (429 Too Many Requests, `rate_limit_exceeded`) until my monthly quota resets.

3. **What does one request look like?**
   It's a standard HTTPS GET request sent to their holidays endpoint with my key and target filters attached as URL parameters:

   ```
   GET https://calendarific.com/api/v2/holidays?api_key=YOUR_KEY_HERE&country=US&year=2026&month=12
   ```

   `api_key`, `country` and `year` are required; `month` is optional. It sends back JSON: `meta.code` (200 on success) and `response.holidays`, a list where each holiday has a name, description, date, type and the states it applies to.

### The real call

`python manage.py holidays --country US --year 2026 --month 12`, a management command in the capstone (`src/shop/management/commands/holidays.py`). Python's built-in `urllib`, no new dependency. Key read from `CALENDARIFIC_KEY`. The key travels in the URL, so the command replaces it before printing anything.

```
GET https://calendarific.com/api/v2/holidays?api_key=YOUR_KEY_HERE&country=US&year=2026&month=12
Status: 200
53 holidays
2026-12-01  World AIDS Day  (United Nations observance)
2026-12-05  Chanukah/Hanukkah (first day)  (Jewish holiday)
2026-12-24  Christmas Eve  (State Holiday)
2026-12-25  Christmas Day  (Federal Holiday)
2026-12-31  New Year's Eve  (State Holiday)
… (53 rows in all)
```

What I noticed: 53 is a lot for one month. Most are observances (UN days, GivingTuesday), not days anyone closes. Christmas Day appears five times, once per state-holiday entry. If this ever became a feature, it would need to filter to `Federal Holiday` and drop duplicates.

### Breakage: bad request, wrong key

| What I changed | Status | What came back | Is that what a user should see? |
|---|---|---|---|
| Country `ZZ` (doesn't exist) | **200** | `{"meta": {"code": 200}, "response": []}` | No. It says "success, no holidays". A typo in the country looks exactly like a country with no holidays. My code would have to check this itself. |
| Wrong key | **401** | `"error_type": "auth failed"`, `"error_detail": "Missing or invalid api credentials. See https://calendarific.com/api-documentation for details."` | No, a client should never see this. It's for me. The barber would need "Holidays aren't available right now". |

The surprise: a bad request is not always an error. My own app answers bad input with the form and a message. Calendarific answered a nonsense country with 200 and nothing.

Cost: 3 calls of the free 500 per month. Errors count too.

### Commit

| Commit | What | Link |
|---|---|---|

**Commit message:** dictated.

### Key part of the session transcript

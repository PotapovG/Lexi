# AI allowance and cost accounting

The signed-in shell shows **remaining percentages**, directly below the header.
Expand **AI limits** for the personal UTC-day request allowance, reservations,
reset time and funding-period information. The interface contains no dollar
balance. Ordinary lessons and progress remain usable when AI funding expires.

Lesson AI and A1 exams share one ledger and admission transaction. The display
counts settled tariff estimates plus unresolved reservations; a settled zero
does not retain its old reservation. Failed, superseded and deleted jobs still
count when they incurred cost. Known usage releases the excess reservation;
ambiguous usage never becomes a fabricated zero. Audio admission rounds decoded
duration up to a whole second to cover provider duration rounding; settlement
still uses the reported usage. A separate daily request-count limit can run out
before the financial allowance. Existing per-job, UTC-day,
calendar-month, queue, cohort and feature gates continue to apply.

## Optional promotional-credit period

`LEXI_AI_CREDIT_GRANT` is an optional **single-line JSON** environment value:

```json
{"limitMicroUsd":100000000,"externalUsedMicroUsd":900000,"startsAt":"2026-11-27T00:00:00Z","endsAt":"2026-12-27T20:01:31Z","checkedAt":"2026-11-29T11:00:00Z"}
```

This is a synthetic example, not a production balance. Amounts are integer
millionths of USD. Dates must have explicit timezones. The grant is shared by
all approved users and both job tables. Its remaining allowance is:

`grant limit − external usage offset − settled Lexi usage − Lexi reservations`

The grant window does **not** reset on the first of the month. At its end, new
paid admissions stop until an operator verifies the next grant and explicitly
updates the configuration. There is no automatic purchase, redemption or
renewal. Omit the variable to retain the existing monthly-budget behavior;
an empty, invalid, future or expired configured grant fails closed for new AI
jobs. Grant size does not replace the separate monthly/day/job ceilings.

To reconcile, inspect **OpenAI Platform → Billing → Credit grants**. Use the
specific promotional grant, not the combined purchased-credit balance or the
calendar-month spend chart. Record its period and remaining credit. Read the
settled Lexi total for that same period and calculate:

`externalUsedMicroUsd = grant consumed − settled Lexi total`

Do this only with no in-flight/unknown jobs and no concurrent external paid
probes, and account for provider reporting delay and displayed cent rounding.
Do not subtract original reservations or count a settled job twice. A negative
offset is a reconciliation discrepancy to investigate, not to silently clamp.
Preserve a private dated receipt and back up the configuration. Perform a normal
reviewed restart/release of both slots so they enforce the same funding window.

This is an **estimate**, not a live billing synchronization: future costs from
media preparation, validation scripts or other API clients are absent until
the next reconciliation. The UI says this, gives the check timestamp, and flags
checks older than one day. It never silently substitutes the local ledger for
the provider's wallet. Application caps cannot constrain other API clients.

## Prices and privacy

Prices checked 2026-11-29 against the official
[Terra model](https://developers.openai.com/api/docs/models/gpt-6.1-terra),
[transcription model](https://developers.openai.com/api/docs/models/gpt-transcribe)
and [pricing](https://developers.openai.com/api/docs/pricing) pages:
standard Terra input/output are $1/$5 per million tokens; cache reads $0.05,
30-minute writes $1.25 and 12-hour writes $2.50 per million. Transcription is
$0.0045 per minute. No tariff or model was changed by this feature.
Tariff estimates are not invoices; unknown model, tier or usage shapes retain
their conservative reservation. Local audio replay and pre-rendered exam
listening do not make a paid API call.

`GET /api/ai/budget` requires authentication. Unapproved accounts receive only
`visible:false` and their own opaque account key. Approved accounts receive
their own daily percentages and shared aggregate percentages, never another
learner's activity, identifiers, money amounts or API credentials. The UI drops
stale responses on logout/account changes and shows unavailability on a failed
refresh. No third-party billing call is made on page load or refresh.

Validation: offline Python allowance/admission/HTTP tests and browser tests for
six locales, mobile/RTL layout, pending reservations, stale/expired/failed reads
and account races. UI translations have not received a new native-speaker review.
No curriculum cards, chapter coverage, answer keys, learning grades or SRS changed.

# Job data

## Sources

| Provider | Kind | Key | How it is read |
| --- | --- | --- | --- |
| Greenhouse | Employer's own board | No | Public job board API |
| Lever | Employer's own board | No | Public postings API |
| Ashby | Employer's own board | No | Public job board API |
| SmartRecruiters | Employer's own board | No | Public postings API, details for technical jobs only |
| Remotive | Aggregator | No | Public API, credited and linked as its terms ask |
| Adzuna | Aggregator | Free key | Official API. Covers India and other countries. Texts are shortened, so matches are marked as less certain |
| Demo | Invented | No | Off by default. Every listing is labelled |

LinkedIn, Indeed, Glassdoor and Naukri are **not** used. They have no open API for this purpose and their terms do not allow scraping. Nothing here goes around logins, robots checks or rate limits.

The employers and their boards are in `backend/app/data/companies.py`. More can be added in the administration area.

Pages with listings do not need an account, because Remotive's terms do not allow a sign-up wall in front of them.

## From feed to page

1. **Claim.** The worker takes a 15-minute lease on a source.
2. **Read** with a timeout and three attempts for temporary errors. Errors have types: not found, limited, refused, unreadable.
3. **Filter.** Titles that are not technical roles are counted and skipped.
4. **Normalise** places, work style, dates, pay and links. Links must be `http` or `https`.
5. **Extract** skills, required or preferred, years, visa information and pay. Each skill keeps the sentence it came from.
6. **Remove duplicates.** The same company, title and place from two sources shows once, and the employer's own listing wins.
7. **Close.** A listing that is no longer in a complete feed is marked expired. It is kept for people who saved it. If a board with ten or more open listings suddenly answers with none, that is believed only after the third time. A listing past its closing date is no longer recommended.

When the reading rules improve, stored listings are read again at the next visit.

Sources are read every 12 hours by default. After failures the pause grows from 15 minutes to a day.

## Job Market

The Job Market page counts the stored listings of one role and country: skills, years, levels, work style, cities, employers and stated pay. Pay is shown only when at least three listings state it in the same currency. With fewer than ten listings the page says that they are examples and not a trend.

## What the labels mean

| Label | Meaning |
| --- | --- |
| Live | Confirmed at the source within the last 48 hours |
| Cached | Confirmed earlier. The source has not answered since |
| Expired | The source no longer lists it, or its closing date has passed |
| Demo | Invented or recorded data, never a real vacancy |

A job page shows the source, when it was published, when it was first retrieved, when it was last checked, and the link to the original. **Check now** asks the employer's board directly.

## Limits

- Extraction is based on rules. The titles, places and pay below were partly collected from mistakes on real listings, so they show that those are fixed, not how often a new one appears.

  | Read from a listing | Examples | Right |
  | --- | --- | --- |
  | Role and level from the title | 40 | 40 |
  | Country and city | 24 | 24 |
  | Pay, or that none is stated | 12 | 12 |

- On 32 hand-labelled texts it reached 0.991 precision and 0.991 recall, told required from preferred skills in 0.982 of the cases, and read the years of experience right in 18 of 18 sentences. That is a small set, so expect some mistakes on unusual listings.
- Only the listed boards are read. An employer without jobs here may still be hiring, and the company page links to its careers page.
- *Live* means that the source listed the job at the last check. An employer can fill a job without closing it.

## Adding a provider

Write a class in `backend/app/integrations/job_sources/adapters.py` with a `fetch` method that returns `RawJob` items, register it in `PROVIDERS`, and add a recorded response to `backend/tests/fixtures/providers`. The shared tests then cover it.

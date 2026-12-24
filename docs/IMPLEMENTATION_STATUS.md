# Implementation status

Last updated: 24 December 2026.

**Done** means it works end to end and has automated tests. **Partial** means it works with the stated limits. **Needs a key** means it is built and tested with recorded or simulated answers, but not with the real service.

| Area | Status | Notes |
| --- | --- | --- |
| Accounts, sessions, export, deletion | Done | No email verification or password reset |
| Profile, skills, projects, experience | Done | |
| Resume reading (PDF, DOCX) | Done | Text files only. A scanned page without text is refused with an explanation |
| GitHub import | Partial | Public repository details. Code is not analysed |
| Greenhouse, Lever, Ashby, SmartRecruiters, Remotive | Done | On 24 December 2026 all 19 feeds answered: 3,044 listings read, 564 technical jobs stored. The *Live sources* workflow repeats this every week |
| Adzuna | Needs a key | Tested with a recorded answer |
| Extraction, duplicates, expiry, freshness labels | Done | Rules, measured on a small labelled set |
| Matching, readiness, eligibility, comparison | Done | Thresholds are not calibrated on hiring outcomes |
| Company Insights | Partial | 38 companies, 18 with a job feed, 4 with officially published hiring steps. The others show common industry steps, labelled as such |
| Skill gaps and preparation effort | Done | Hours are assumptions |
| Learning plan, lessons, checks | Partial | 42 topics have lessons, 33 have checks. 91 skills are recognised in listings |
| Weekly planner | Done | No calendar export |
| Text interviews: technical, project, behavioural | Done | Rubric review |
| Coding interviews | Partial | 6 problems, Python only |
| Voice interviews | Not started | Needs a speech service |
| Resume Lab | Done | Gives suggestions and never edits the file |
| Applications, saved jobs, alerts | Done | Alerts appear in the app, not by mail |
| Progress and dashboard | Done | |
| Administration | Done | |
| Language model help | Needs a key | Tested with a simulated endpoint only |
| Docker stack, backup, restore | Done | Built and tried in CI |
| Public deployment | Not started | See [DEPLOYMENT.md](DEPLOYMENT.md) for what is missing first |

## Next steps, in order

1. Email: verification, password reset and alerts.
2. An Adzuna key, then a look at coverage for freshers in India.
3. More coding problems, and checks for the nine topics that have none.
4. A larger labelled set for skill extraction, taken from listings that were read wrongly.
5. A shared rate limiter, before running more than one API process.
6. Voice practice.

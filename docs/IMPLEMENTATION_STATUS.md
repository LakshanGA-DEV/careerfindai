# Implementation status

Last updated: 28 December 2026.

**Done** means it works end to end and has automated tests. **Partial** means it works with the stated limits. **Needs a key** means it is built and tested with recorded or simulated answers, but not with the real service.

| Area | Status | Notes |
| --- | --- | --- |
| Accounts, sessions, export, deletion | Done | No email verification. A lost password is reset on the command line |
| Profile, skills, projects, experience | Done | |
| Resume reading (PDF, DOCX) | Done | Skills, projects, and work with its length in months, all confirmed by you first. Text files only. A scanned page without text is refused with an explanation |
| GitHub import | Partial | Public repository details. Code is not analysed |
| Greenhouse, Lever, Ashby, SmartRecruiters, Remotive | Done | On 28 December 2026 all 19 feeds answered: 3,025 listings read, 584 technical jobs stored, 563 left after removing duplicates. The *Live sources* workflow repeats this every week |
| Adzuna | Needs a key | Tested with a recorded answer |
| Extraction, duplicates, expiry, freshness labels | Done | Rules, measured on a small labelled set. Stored listings are read again when the rules improve |
| Matching, readiness, eligibility, comparison | Done | Thresholds are not calibrated on hiring outcomes |
| Company Insights | Partial | 38 companies, 18 with a job feed, 4 with officially published hiring steps. The others show common industry steps, labelled as such |
| Skill gaps and preparation effort | Done | Hours are assumptions |
| How to raise a score, skills that open the most jobs | Done | The normal calculation, run again |
| Job Market | Done | Counts the listings that were read, which is a part of the market |
| Learning plan, lessons, checks | Partial | 57 topics have lessons, 56 have checks, and wrong answers come back as cards. 94 skills are recognised in listings |
| Weekly planner | Done | Export to any calendar as an `.ics` file. No live connection to a calendar |
| Text interviews: technical, project, behavioural | Done | Rubric review |
| Coding interviews | Partial | 14 problems, Python only |
| Voice in interviews | Partial | Questions read aloud and answers dictated with the browser's own speech functions. Dictation needs a browser with speech recognition, such as Chrome, Edge or Safari. Tested with a simulated recogniser, not with real voices |
| Resume Lab | Done | Gives suggestions and never edits the file |
| Applications, saved jobs, alerts | Done | Alerts appear in the app, not by mail |
| Progress and dashboard | Done | Includes a map of your skills |
| Search over pages, topics, companies and jobs | Done | |
| Animations | Done | Can be switched off, and follow the device setting for less motion |
| Administration | Done | |
| Language model help | Needs a key | Tested with a simulated endpoint only |
| Docker stack, backup, restore | Done | Built and tried in CI |
| Public deployment | Not started | See [DEPLOYMENT.md](DEPLOYMENT.md) for what is missing first |

## Next steps, in order

1. Email: verification, password reset by link and alerts.
2. An Adzuna key, then a look at coverage for freshers in India.
3. More coding problems, and practice in a second language.
4. A larger labelled set for skill extraction, taken from listings that were read wrongly.
5. A shared rate limiter, before running more than one API process.
6. Trying dictation with real voices and accents.

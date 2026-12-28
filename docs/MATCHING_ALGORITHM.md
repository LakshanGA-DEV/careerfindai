# Matching

The engine is `backend/app/modules/matching/engine.py`. It uses fixed rules, so the same profile and job always give the same result, and every number on the page can be explained.

## The score

| Part | Weight | What it measures |
| --- | --- | --- |
| Technical skills | 40% | Required skills count 80% and preferred skills 20% |
| Experience | 25% | Relevant years compared with what is asked |
| Role | 15% | 100 for your target role, 60 for a related one, 20 for a different direction |
| Evidence | 10% | Share of the needed skills backed by a project, a repository or a check |
| Preferences | 10% | Work style, place and stated pay |

A part without data is left out and the other weights are scaled up. A missing salary never lowers a score. The weights can be changed with `MATCH_WEIGHT_*`.

### Skills

The level a job needs depends on its seniority: beginner for internships and junior roles, intermediate for most, advanced for senior roles.

- You get credit for your level divided by the needed level, up to 1.
- A level you rated yourself counts 85%. A level from a check counts fully.
- A close relative of a skill, such as another web framework, gives 40%.
- "React or Vue" is one requirement, and your best option counts.
- Some skills imply others. Someone who knows FastAPI knows some Python.

### Experience

| Kind | One year counts as |
| --- | --- |
| Relevant professional work | 1 year |
| Freelance | 0.7 |
| Internship | 0.5 |
| Open source | 0.3 |
| Academic or personal | 0.2 |
| Work in another field | 0.25, up to 1 year in total |

Freelance, internships, open source, academic and personal work together add at most 1.5 years.

## Hard requirements

These are checked apart from the score, so a good score cannot hide them: work permission, citizenship, and an experience gap of three years or more. The result is *eligible*, *check this* or *blocked*. Sponsorship is reported only when the listing says something about it.

## Reach, Target, Accessible

| Group | Rule |
| --- | --- |
| Accessible | Score of 70 or more, at least 65% of required skills covered, no experience gap, and a listing that says which level it is for |
| Target | Score of 50 or more, at least 35% covered, gap of 1.5 years or less |
| Reach | Everything else, and every blocked job |

The type of company is not an input. A test checks that changing it never changes the result.

Because the groups also look at coverage and experience, a Reach job can have a higher score than a Target job. The job page gives the reason.

## Preparation effort

The estimate adds hours per missing skill, missing basics, one project and interview practice. It is shown as a range from 75% to 140% of the middle value, together with its assumptions. It describes study time and not the time until a job offer.

## What if

Two features run the same calculation again with one thing changed, so their numbers are never estimates of a different kind.

- **How to raise this score**, on a job, assumes that you learned one of its skills to the level it needs and confirmed it with a check. It shows the new score for each skill, and for the best three together.
- **Skills that open the most jobs**, on the skill gaps page, tests every required skill you are missing, one at a time, on every open job in your direction that is not blocked. A job counts when it moves to a better group. Skills that move no job are left out, unless none does; then the list shows average points.

Nothing is stored. The code is `backend/app/modules/matching/insight.py`.

## Limits

The thresholds were chosen by judgement and checked on example profiles. They have not been compared with real hiring outcomes, because no such data exists here. Use the score to order your options, not to decide whether to apply.

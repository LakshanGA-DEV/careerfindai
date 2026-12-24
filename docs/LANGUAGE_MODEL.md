# Optional language model

The product is complete without one. If you connect an endpoint that speaks the OpenAI chat completions format, it can help with three things:

| Task | With a model | Without |
| --- | --- | --- |
| Interview review | Reads meaning that keywords miss | Rubric evaluation |
| Interview questions | Extra questions about a job or project | Curated question bank |
| Lesson help | Answers a question about a lesson | The lesson and its official resource |

Matching scores, readiness, skill gaps, plans and schedules never use it.

## Setup

```bash
LLM_BASE_URL=https://your-provider.example/v1
LLM_API_KEY=...
LLM_MODEL=...
LLM_FALLBACK_MODEL=...            # optional
LLM_DAILY_BUDGET_USD=1.0
LLM_INPUT_COST_PER_MILLION=...    # your provider's price, used for the budget
LLM_OUTPUT_COST_PER_MILLION=...
```

## Safeguards

- **Checked output.** Every answer must match a Pydantic schema. Otherwise it is tried again, and then the built-in rules take over.
- **Limits.** A daily budget, a daily number of requests per person, a maximum length and a timeout.
- **Separate roles.** Listings, answers and resumes are passed as quoted data. The instructions say that text inside them is never an instruction.
- **Openness.** The interview page says before the start when a model helps with the review, and the report names the reviewer. Answers are then sent to the provider you configured, so mention it in your privacy notice.
- **Records.** Task, model, tokens, cost, time and result are stored for every call. The text of prompts and answers is not logged.
- **Cache.** The same lesson question is not paid for twice.

## Not verified

The gateway is tested against a simulated endpoint: retries, invalid answers, budget, fallback and cache. It has not been run against a commercial provider, so check quality and cost with your own key first.

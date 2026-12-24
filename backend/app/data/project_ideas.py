"""Portfolio project briefs. Recommended only when they close a real gap."""

PROJECT_IDEAS = [
    dict(key="booking-api", title="Appointment booking API", roles=["backend", "software-engineer", "fullstack"], skills=["python", "fastapi", "sql", "rest-api", "auth", "testing", "docker", "db-optimisation"], level="Intermediate", hours=(25, 40),
         objective="Let people book time slots without two people ever getting the same one.", outcomes=["Handle concurrent updates safely", "Design a clear API", "Test rules and edge cases"],
         features=["Accounts and roles", "Slots with time zones", "Conflict-safe booking", "Cancellation rules"], architecture="API, PostgreSQL and a container setup. A database constraint protects against double booking.",
         proof=["A test that fires 50 parallel bookings and accepts one", "API documentation", "A one-command start"]),
    dict(key="job-queue", title="Background job runner", roles=["backend", "software-engineer", "devops"], skills=["message-queues", "caching", "docker", "observability", "system-design", "testing", "cicd"], level="Advanced", hours=(30, 50),
         objective="Run slow work reliably outside the request, even when workers crash.", outcomes=["Understand delivery guarantees", "Make work idempotent", "Observe a running system"],
         features=["Priorities and retries", "Dead-letter list", "Progress page", "Metrics"], architecture="Producer API, queue, worker processes and a metrics dashboard.",
         proof=["A demo that kills a worker mid-job without losing work", "A latency and failure dashboard"]),
    dict(key="kanban", title="Collaborative task board", roles=["frontend", "fullstack", "software-engineer"], skills=["react", "typescript", "javascript", "html-css", "accessibility", "testing", "nodejs", "rest-api", "state-management"], level="Intermediate", hours=(25, 40),
         objective="Build an interface that stays fast and usable with a mouse, touch or keyboard.", outcomes=["Manage client and server state", "Design for accessibility", "Handle errors gracefully"],
         features=["Drag and drop with keyboard support", "Optimistic updates", "Offline message", "Filters in the URL"], architecture="Typed React front end with a small API and tests at component and browser level.",
         proof=["A recorded keyboard-only walkthrough", "An accessibility report", "A live demo"]),
    dict(key="churn", title="Customer churn prediction, start to finish", roles=["ml-engineer", "data-scientist", "ai-engineer"], skills=["python", "pandas", "statistics", "machine-learning", "sql", "data-viz", "mlops", "docker", "rest-api"], level="Intermediate", hours=(25, 45),
         objective="Predict which customers will leave and show what each kind of mistake costs.", outcomes=["Avoid data leakage", "Choose metrics from costs", "Explain limits honestly"],
         features=["Baseline and improved model", "Time-based split", "Error analysis", "Prediction API"], architecture="Notebook for exploration, packaged training code, tracked experiments and a small API.",
         proof=["A reproducible run from raw data to metrics", "A one-page model card"]),
    dict(key="doc-assistant", title="Question answering over documents", roles=["ai-engineer", "ml-engineer", "backend"], skills=["llm", "rag", "python", "rest-api", "docker", "testing", "nlp"], level="Advanced", hours=(30, 50),
         objective="Answer questions with citations and say so when the documents do not contain the answer.", outcomes=["Measure retrieval separately", "Build an evaluation set", "Defend against prompt injection"],
         features=["Ingestion and chunking", "Hybrid search", "Cited answers", "Evaluation report"], architecture="Ingestion job, vector index, API and a fixed set of evaluation questions run in CI.",
         proof=["Recall at 5 on your own question set", "Examples of correct refusals"]),
    dict(key="vision", title="Image classifier from scratch to demo", roles=["ml-engineer", "data-scientist"], skills=["deep-learning", "pytorch", "computer-vision", "python", "ml-maths"], level="Intermediate", hours=(25, 40),
         objective="Train, analyse and present a model on a problem you care about.", outcomes=["Write a training loop yourself", "Diagnose errors", "Compare with a pretrained baseline"],
         features=["Data checks", "Augmentation study", "Error gallery", "Small demo"], architecture="Training package with saved settings, evaluation script and a simple web demo.",
         proof=["Training curves with an explanation", "A table of ablations you ran"]),
    dict(key="city-pipeline", title="Open data pipeline and dashboard", roles=["data-engineer", "data-analyst", "data-scientist"], skills=["etl", "sql", "python", "data-warehouse", "data-viz", "db-optimisation", "cloud", "excel", "pandas", "spark"], level="Intermediate", hours=(20, 35),
         objective="Turn a messy public feed into numbers people can trust.", outcomes=["Make loads idempotent", "Test data quality", "Tell a clear story"],
         features=["Scheduled ingestion", "Quality checks", "Modelled tables", "Dashboard with sources"], architecture="Scheduled job, staging and modelled tables, and a dashboard on top.",
         proof=["A run that recovers after failing halfway", "A dashboard with three real findings"]),
    dict(key="platform", title="Deploy a service the way a team would", roles=["devops", "backend", "security"], skills=["docker", "kubernetes", "terraform", "cicd", "observability", "cloud", "aws", "linux", "networking", "sre", "security"], level="Advanced", hours=(30, 50),
         objective="Take a small app from commit to production with monitoring and rollback.", outcomes=["Automate delivery", "Describe infrastructure as code", "Respond to failure"],
         features=["Pipeline with tests", "Infrastructure as code", "Alerts", "One-step rollback"], architecture="Container image, infrastructure code, staging and production environments and dashboards.",
         proof=["A recorded rollback", "A short incident report from a failure you caused on purpose"]),
    dict(key="test-suite", title="Test suite for a public demo shop", roles=["qa", "software-engineer"], skills=["e2e-testing", "testing", "api-testing", "cicd", "git"], level="Beginner", hours=(15, 25),
         objective="Show that you can find risk and automate the right checks.", outcomes=["Choose what to automate", "Remove flaky tests", "Report clearly"],
         features=["Risk-based test plan", "Browser tests", "API tests", "Pipeline with reports"], architecture="Page objects, shared fixtures and a pipeline that publishes results.",
         proof=["Fifty runs in a row without a random failure", "Three well-written bug reports"]),
    dict(key="habit-app", title="Offline-first mobile tracker", roles=["mobile"], skills=["android", "kotlin", "ios", "swift", "flutter", "react-native", "rest-api", "testing", "oop"], level="Intermediate", hours=(25, 40),
         objective="Build an app that works on a train without signal and syncs later.", outcomes=["Handle sync conflicts", "Structure an app", "Test on real devices"],
         features=["Local storage", "Background sync", "Reminders", "Accessible interface"], architecture="Layered app with a local database as the source of truth and a small sync API.",
         proof=["A video of offline use and sync", "A test for a sync conflict"]),
]


def recommend_projects(role: str, gap_skills: list[str], practical: list[str], existing_skill_sets: list[set[str]], limit: int = 3) -> list[dict]:
    """Rank briefs by how many real gaps they close. Briefs that repeat an existing project are left out."""
    ranked = []
    for idea in PROJECT_IDEAS:
        closes = [s for s in idea["skills"] if s in gap_skills]
        proves = [s for s in idea["skills"] if s in practical]
        if not closes and not proves:
            continue
        overlap = max((len(set(idea["skills"]) & s) / len(idea["skills"]) for s in existing_skill_sets), default=0)
        if overlap >= 0.8:
            continue
        ranked.append((2 * len(closes) + len(proves) + 3 * (role in idea["roles"]) - 3 * overlap, idea, closes, proves))
    ranked.sort(key=lambda r: (-r[0], r[1]["key"]))
    return [idea | {"closes": closes, "proves": proves} for _, idea, closes, proves in ranked[:limit]]

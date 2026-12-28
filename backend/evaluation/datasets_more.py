"""More labelled examples: titles, places, pay, resumes and good answers in other words. All texts are invented."""

# (title, role or None when it is not a supported job, level)
TITLES = [
    ("Software Engineer", "software-engineer", "unstated"),
    ("Senior Software Engineer, Payments", "software-engineer", "senior"),
    ("Software Engineer, Financial Reporting", "software-engineer", "unstated"),
    ("Machine Learning Engineer - Credit Risk", "ml-engineer", "unstated"),
    ("Backend Engineer, Growth and Marketing Tools", "backend", "unstated"),
    ("Data Analyst (Finance)", "data-analyst", "unstated"),
    ("Graduate Engineer Trainee - Software", "software-engineer", "junior"),
    ("Member of Technical Staff", "software-engineer", "unstated"),
    ("Site Reliability Engineer (Senior or Staff)", "devops", "senior"),
    ("SDE II, Frontend", "frontend", "mid"),
    ("Associate Software Developer", "software-engineer", "junior"),
    ("Full Stack Developer Intern", "fullstack", "intern"),
    ("Network Engineer", "devops", "unstated"),
    ("Senior Data Base Engineer", "data-engineer", "senior"),
    ("Data Engineer II", "data-engineer", "mid"),
    ("Principal Data Scientist", "data-scientist", "principal"),
    ("Lead QA Automation Engineer", "qa", "senior"),
    ("Junior Android Developer", "mobile", "junior"),
    ("AI Engineer, Agents", "ai-engineer", "unstated"),
    ("Application Security Engineer", "security", "unstated"),
    ("SOC Analyst - Level 1", "security", "unstated"),
    ("Design Engineer, AI Products", "frontend", "unstated"),
    ("Python Developer", "backend", "unstated"),
    ("Cloud Engineer (AWS)", "devops", "unstated"),
    ("Business Intelligence Developer", "data-analyst", "unstated"),
    ("Salesforce Developer", "software-engineer", "unstated"),
    ("Embedded Software Engineer", "software-engineer", "unstated"),
    ("NLP Research Engineer", "ml-engineer", "unstated"),
    ("React Native Developer", "mobile", "unstated"),
    ("Analytics Engineer", "data-engineer", "unstated"),
    ("Engineering Manager, Platform", None, None),
    ("Sales Engineer", None, None),
    ("Technical Support Engineer II", None, None),
    ("Product Manager - Data Platform", None, None),
    ("Account Executive, AI Startups", None, None),
    ("Financial Analyst", None, None),
    ("Mechanical Engineer", None, None),
    ("Technical Recruiter, Engineering", None, None),
    ("Manager, Data Engineering", None, None),
    ("Marketing Analyst", None, None),
]

# (location as listings write it, what it says)
PLACE_TEXTS = [
    ("Bangalore, India", [("IN", "Bengaluru")]),
    ("Chennai, Tamil Nadu, India", [("IN", "Chennai")]),
    ("Patna, Bihar", [("IN", "Patna")]),
    ("Gurgaon / Noida", [("IN", "Gurugram"), ("IN", "Noida")]),
    ("Trichy, Tamil Nadu", [("IN", "Tiruchirappalli")]),
    ("Punjab", [("IN", "")]),
    ("Lahore, Punjab, Pakistan", [("PK", "Lahore")]),
    ("Remote in the US", [("US", "")]),
    ("US-Remote", [("US", "")]),
    ("Remote, India", [("IN", "")]),
    ("India - Remote", [("IN", "")]),
    ("Remote", []),
    ("Portland, OR", [("US", "Portland")]),
    ("Frankfurt, DE", [("DE", "Frankfurt")]),
    ("Berlin, DE", [("DE", "Berlin")]),
    ("Poland OR Romania", [("PL", ""), ("RO", "")]),
    ("London, Ontario", [("CA", "")]),
    ("Salem, OR", [("US", "")]),
    ("Salem, Tamil Nadu", [("IN", "Salem")]),
    ("Dublin, Ireland; London, UK", [("IE", "Dublin"), ("GB", "London")]),
    ("Sydney, Singapore", [("AU", "Sydney"), ("SG", "")]),
    ("Remote, APAC", [("*A", "")]),
    ("Newark, New Jersey", [("US", "")]),
    ("Mumbai or Pune", [("IN", "Mumbai"), ("IN", "Pune")]),
]

# (text, (low, high, currency, period) or None)
PAY_TEXTS = [
    ("Salary range: $120,000 - $160,000 USD per year", (120000, 160000, "USD", "year")),
    ("CTC: 6-8 LPA", (600000, 800000, "INR", "year")),
    ("Compensation: ₹12 LPA to ₹18 LPA", (1200000, 1800000, "INR", "year")),
    ("Salary: ₹6,00,000 - ₹9,00,000 per annum", (600000, 900000, "INR", "year")),
    ("Stipend: ₹25,000 per month", (25000, 25000, "INR", "month")),
    ("The pay for this internship is $45 per hour.", (45, 45, "USD", "hour")),
    ("Salary: 12 LPA", (1200000, 1200000, "INR", "year")),
    ("Pay range: €55k - €70k a year", (55000, 70000, "EUR", "year")),
    ("We pay well and moved $5M in salaries last year", None),
    ("Our company raised $20 million", None),
    ("Competitive salary and 25 days of leave", None),
    ("Salary 10 to 14 based on experience", None),
]

# (question key, a good answer that avoids the wording of the example answer)
PARAPHRASED = [
    ("python-gil", "Only a single thread can execute Python code at any moment, so adding threads does nothing for heavy calculations. If the threads mostly wait for the network it is fine. For real computing I start several processes or push the loop into numpy, since that runs outside the lock."),
    ("dsa-bfs-dfs", "If I want the fewest steps from start to goal and every step costs the same, I go level by level with a queue. If I need to look at every possible path or detect a cycle, I go deep first with recursion, because it keeps less in memory when the graph is wide."),
    ("git-merge-rebase", "A merge joins two branches with an extra commit and leaves the old ones as they are. Rebasing replays my commits on top of the other branch, so the history is a straight line, but the commits get new hashes. That is why I never do it on a branch that colleagues already pulled."),
    ("os-process-thread", "A process has its own memory and is isolated, so if it crashes the others survive. Threads live inside a process and share its memory, which makes them cheap to start and quick to exchange data. The downside is race conditions, so I need locks."),
    ("css-responsive", "I start with the narrow screen and add media queries where the layout breaks. Grid and flexbox let the columns wrap, and I use rem and percentages, not fixed pixels. Then I check it on a real phone and with 200 percent zoom because text can overflow."),
    ("db-transactions", "Both read a balance of 100, both take 50 and both write 50, so one withdrawal is lost. I would do the update in one statement inside a transaction, or lock the row with select for update. A version column also works: the second write fails and is tried again."),
    ("k8s-crash", "First kubectl logs with --previous, since the container that crashed is already gone, then kubectl describe to see the events and the exit code. Often it is a missing environment variable or it got killed for using too much memory. If it began with the last deploy, I roll back."),
    ("cicd-pipeline", "Cheap checks go first so that people hear quickly about mistakes: linting and unit tests, then building the image, then integration tests. After that it goes to staging, and to production in small steps, with a way to roll back when the error rate rises."),
    ("testing-pyramid", "Most tests should be small ones for logic, because they take milliseconds and point at the exact problem. A few go through the browser for the paths that earn money, such as sign up and checkout. In between I test the code against a real database."),
    ("caching-strategy", "I look in redis first and, if it is not there, read the database and store the result for five minutes. When someone changes the price I delete that entry, so buyers do not see an old price. Things like the basket are per user and should not be in a shared cache."),
    ("ml-metrics", "Accuracy is useless here since saying never fraud gives 99.5 percent. I look at precision and recall, and choose the threshold from what a missed fraud costs compared with a blocked customer. I would test on later weeks than I trained on, otherwise future information leaks."),
    ("rag-debug", "I separate the two halves. For some questions with known sources I check whether the right passage was even found. If not, I fix chunking or the search. If it was found and the answer is still wrong, the prompt or the model is at fault, and I ask it to quote its source."),
    ("observability-latency", "An average hides the slow ones, so I look at the 95th and 99th percentile. Then I split them by endpoint and region and open a trace of a slow request to see which step takes the time. Afterwards I set an alert on p95."),
    ("etl-idempotent", "I make each run replace its own day, so running it again does not add rows twice. It writes to a staging table first and swaps it in at the end. After that I compare the row count with the source and check for duplicates before anyone uses it."),
    ("terraform-state", "It is Terraform's memory of what it created, so it can compare that with the code. We keep it in a shared bucket and lock it, since two people applying at once would break it. Passwords can end up in it, so not everybody may read it."),
    ("agents-tools", "It might call the wrong thing over and over, or read a page that tells it to leak data. I give it read only access where possible, stop it after a number of steps and ask the user before anything is sent or deleted. Everything is logged so I can check what happened."),
]

# The same idea, written after the rules above were last changed and not used to change them.
UNSEEN = [
    ("python-list-dict", "I pick a dict when I have to find something by a name or an id, since that takes the same time no matter how big it is. Searching through a list gets slower as it grows. A list is right when the order counts, like the steps of a recipe."),
    ("java-hashmap", "It calls hashCode on the key to choose a slot in an array. Two keys can end up in the same slot, and then they are kept in a small list there and equals tells them apart. When the map gets too full it doubles its size and spreads the entries again."),
    ("sql-top-per-group", "I number the orders of every customer from newest to oldest with row_number, using partition by customer and order by date desc. That goes into a common table expression, and outside I only keep the rows with a number up to three."),
    ("react-effect", "I leave it out when I only want to work something out from props, because I can do that during rendering. Things that follow a click belong in the click handler. An effect is for talking to something outside React, like a websocket, and it needs a cleanup."),
    ("node-blocking", "Node runs my code on one thread, so if the new feature parses a huge file synchronously everybody waits. I would take a CPU profile first to see it. Then I would move that work into a worker thread or a queue and stream the file."),
    ("stats-abtest", "Not automatically. Four percent is only just below the usual limit, and if we looked at the numbers every day the chance of a false alarm is higher. I would look at the confidence interval and ask whether two percent is worth the cost, and check that nothing else got worse."),
    ("pandas-merge", "The key was not unique in the second table, so one row on the left matched several on the right and got repeated. I would count duplicates in the key columns before merging and pass validate one to one so that pandas complains."),
    ("mlops-drift", "The world changed but the model did not, for example customers behave differently now. We should have watched the incoming data and the quality of predictions on fresh labels, with an alert, and a tested way to retrain or go back to an older version."),
    ("linux-debug", "I run top to see whether the processor or memory is the problem, then df because a full disk is common, and look at the newest log lines with journalctl. If it is the network I check open connections with ss."),
    ("sre-error-budget", "If we promise 99.9 percent, then 0.1 percent of requests may fail, and that is what we can spend. As long as something is left we ship often. When it is gone, we pause new features and fix stability first."),
    ("mongo-embed", "I put things in one document when the page always needs them together and they stay small, like an address in an order. Comments on a popular post keep growing, so those get their own collection and point to the post."),
    ("micro-failure", "First every call needs a time limit so that my threads are not all stuck waiting. If it keeps failing I stop calling it for a minute and show something simpler, such as a list without recommendations. Retrying straight away would only make it worse."),
]

# (text, skills, project titles, [(kind, months)])
RESUMES = [
    (
        "Meera Nair\nmeera@example.com\n\nEDUCATION\nB.Tech Computer Science, 2021 - 2025\n\nTECHNICAL SKILLS\nLanguages: Python, Java, SQL\nTools: Git, Docker, Postman\n\n"
        "PROJECTS\nSmart Attendance | Python, OpenCV\n- Built a face recognition system that marks attendance for 60 students\nExpense Tracker\n- Created a React and Node.js app with MongoDB\n\n"
        "EXPERIENCE\nSoftware Intern, Acme Labs\nJan 2024 - Jun 2024\n- Wrote REST APIs with FastAPI\n",
        {"python", "java", "sql", "git", "docker", "api-testing", "computer-vision", "react", "nodejs", "mongodb", "rest-api", "fastapi"},
        ["Smart Attendance", "Expense Tracker"],
        [("internship", 6)],
    ),
    (
        "Arjun Rao\n\nProfessional Summary\nData analyst who likes clear charts.\n\nWork Experience\nData Analyst, Bolt Retail, 03/2022 - 08/2024\n• Built dashboards in Power BI and Tableau\n• Wrote SQL for weekly reports\n\n"
        "Skills\nExcel, SQL, Python, Pandas, Statistics\n\nCertifications\nGoogle Data Analytics Certificate\n",
        {"data-viz", "sql", "excel", "python", "pandas", "statistics"},
        [],
        [("professional", 30)],
    ),
    (
        "KAVYA S\nkavya@example.com | github.com/kavya\n\nACADEMIC PROJECTS\n1. Crop Yield Prediction (Mar 2024 - May 2024)\nTrained a random forest with scikit-learn on public data and reached a mean error of 8 percent.\n2. Chat Room\nReal time chat with Socket.io and Express.\n\n"
        "INTERNSHIPS\nWeb Development Intern - Nimbus, June 2023 to August 2023\nWorked on HTML, CSS and JavaScript pages.\n\nTECHNICAL SKILLS:\nC++, JavaScript, MySQL, Git\n",
        {"machine-learning", "websockets", "nodejs", "html-css", "javascript", "cpp", "mysql", "git"},
        ["Crop Yield Prediction", "Chat Room"],
        [("internship", 3)],
    ),
]

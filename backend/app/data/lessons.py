"""Written learning content for the most requested skills.

Skills without an entry here still get a module built from their official resource; the interface says so
instead of pretending that a full lesson exists.
"""

from dataclasses import dataclass

from app.data.topics_more import LESSONS_MORE


@dataclass(frozen=True)
class LessonContent:
    intro: str
    objectives: tuple[str, ...]
    exercise: str
    project: str = ""


def _l(intro, objectives, exercise, project=""):
    return LessonContent(intro, tuple(objectives), exercise, project)


LESSONS: dict[str, LessonContent] = {
    "python": _l(
        "Python code is organised around objects with names pointing at them. Once you see that a list passed to a function is the same list, not a copy, most beginner surprises disappear.",
        ["Choose between list, tuple, dict and set for a given task", "Explain mutability and why a mutable default argument is a bug", "Write functions with clear inputs, outputs and exceptions", "Read files safely with a context manager"],
        "Write a word counter that reads a text file, ignores case and punctuation, and prints the ten most common words. Add a test for an empty file.",
        "Build a command-line expense tracker that stores entries in a CSV file, supports monthly totals and handles bad input without crashing.",
    ),
    "java": _l(
        "Java makes types explicit and checks them before the program runs. Classes describe data and behaviour together, and the collections framework covers most everyday data structures.",
        ["Model a problem with classes and interfaces", "Pick the right collection and explain its cost", "Handle checked and unchecked exceptions", "Explain equals and hashCode together"],
        "Implement a library catalogue with a Map keyed by ISBN. Include search by author and unit tests for duplicates.",
        "Build a small inventory service with layered classes, validation and JUnit tests.",
    ),
    "javascript": _l(
        "JavaScript runs one thing at a time and hands slow work to the environment around it. Promises describe a result that is not ready yet, and async functions let you read that flow from top to bottom.",
        ["Explain the event loop in your own words", "Use promises and async/await with proper error handling", "Use closures deliberately", "Transform data with map, filter and reduce"],
        "Fetch data from two public endpoints in parallel, combine the results, and show a useful message when one of them fails.",
        "Build a debounced search box that cancels outdated requests and works with the keyboard.",
    ),
    "typescript": _l(
        "TypeScript describes the shape of data so mistakes show up while you type. The most useful habit is modelling states that cannot be wrong, instead of adding optional fields everywhere.",
        ["Model data with interfaces, unions and generics", "Narrow a union safely", "Avoid any and explain when unknown is better", "Type an API response and validate it at the boundary"],
        "Model a request that is loading, successful or failed as a discriminated union, then render each state without any type assertions.",
    ),
    "dsa": _l(
        "Data structures are trade-offs: each one makes some operations cheap by making others expensive. Interview problems mostly ask you to notice which operation dominates and pick the structure that makes it cheap.",
        ["State the time and space cost of a solution", "Use hash maps, two pointers and sliding windows", "Traverse trees and graphs with BFS and DFS", "Recognise when sorting first simplifies a problem"],
        "Solve these three on paper first, then in code: two sum, longest substring without repeats, and number of islands. Write the complexity next to each.",
    ),
    "oop": _l(
        "Good object design keeps things that change together in one place and hides decisions that others should not depend on. Inheritance is one tool for that, and composition is often the simpler one.",
        ["Explain encapsulation, inheritance and polymorphism with your own example", "Prefer composition where behaviour varies", "Apply single responsibility to a messy class", "Recognise the strategy and factory patterns"],
        "Take a class that validates, saves and emails an order. Split it so each part can be tested alone.",
        "Design a parking lot with vehicle types, pricing rules and tests for each rule.",
    ),
    "sql": _l(
        "SQL describes the result you want, not the steps. Think of each clause as reshaping a table: joins widen it, WHERE removes rows, GROUP BY folds rows together, and HAVING filters the folded groups.",
        ["Choose between INNER and LEFT JOIN", "Aggregate with GROUP BY and filter with HAVING", "Use window functions for ranking and running totals", "Explain how NULL behaves in comparisons"],
        "Create customers and orders tables. Write queries for total spend per customer including those with no orders, each customer's latest order, and the top three customers per city.",
        "Design a schema for a course platform, load sample data, and answer ten business questions with documented queries.",
    ),
    "git": _l(
        "Git stores snapshots, and a branch is just a movable name for one of them. That makes most commands easier to predict: merge joins two histories, rebase replays commits on a new base.",
        ["Create focused commits with useful messages", "Resolve a merge conflict calmly", "Explain merge and rebase and when to avoid rebasing", "Recover work with reflog"],
        "Create two branches that edit the same line, merge them and resolve the conflict. Then recover a commit you deliberately reset away.",
    ),
    "linux": _l(
        "Almost everything in Linux is a file or a process. Small tools read text, change it and pass it on, so a pipeline of simple commands replaces many scripts.",
        ["Navigate, search and edit from the shell", "Read and change permissions", "Inspect processes, ports and logs", "Combine commands with pipes and redirection"],
        "From a web server log, find the ten most frequent client addresses and the share of 5xx responses, using only shell tools.",
    ),
    "networking": _l(
        "A request crosses several layers: a name becomes an address through DNS, TCP builds a reliable connection, TLS protects it, and HTTP gives the bytes meaning. Debugging means finding which layer broke.",
        ["Describe what happens when you open a URL", "Compare TCP and UDP", "Explain what TLS protects", "Read HTTP status codes and headers"],
        "Use curl -v and dig on a site you like. Write down each step you can see, from DNS lookup to response headers.",
    ),
    "html-css": _l(
        "HTML carries meaning and CSS carries appearance. When the structure is right, layout, accessibility and search engines all become easier.",
        ["Use semantic elements instead of generic containers", "Lay out a page with flexbox and grid", "Build responsive layouts without fixed widths", "Explain the cascade and specificity"],
        "Rebuild a pricing page you like using semantic HTML and grid. It should work at 360 px wide without horizontal scrolling.",
    ),
    "react": _l(
        "A React component is a function from state to interface. When state changes React calls it again and updates only what differs, so the real skill is deciding what state exists and where it lives.",
        ["Split an interface into components with clear props", "Decide where state belongs", "Use effects only for synchronising with something outside React", "Explain keys and re-rendering"],
        "Build a filterable list where the filter lives in the URL. Remove any effect that only derives one state value from another.",
        "Build a kanban board with drag and drop, keyboard support, optimistic updates and error recovery.",
    ),
    "nodejs": _l(
        "Node.js runs JavaScript on a server with one main thread that never waits for slow work. It handles many connections well as long as you do not block that thread with heavy computation.",
        ["Explain non-blocking I/O", "Structure an HTTP service with routing, validation and errors", "Stream large files instead of loading them", "Manage configuration and secrets"],
        "Write an HTTP endpoint that streams a large file and reports progress. Compare memory use with a version that reads the whole file.",
    ),
    "rest-api": _l(
        "REST treats a system as resources with addresses, and uses HTTP methods to say what you want to do with them. Clients can rely on the meaning of each method and status code instead of reading your mind.",
        ["Name resources and choose methods", "Explain idempotency and why PUT and DELETE have it", "Return useful status codes and error bodies", "Add pagination, filtering and versioning"],
        "Design the endpoints for a library lending system. For each, write the method, path, success code and two failure cases.",
        "Build a small API with validation, pagination, consistent errors and generated documentation.",
    ),
    "fastapi": _l(
        "FastAPI reads your type hints and turns them into validation, conversion and documentation. Dependencies let you share things like a database session or the current user without global state.",
        ["Validate requests with Pydantic models", "Share logic through dependencies", "Explain when to use async def", "Test endpoints with a test client"],
        "Build a notes API with create, list and delete. Add a dependency that rejects requests without a valid token, and test both paths.",
        "Build a URL shortener with a database, rate limiting, tests and a container image.",
    ),
    "auth": _l(
        "Authentication answers who you are; authorisation answers what you may do. Many serious bugs come from checking the first and forgetting the second.",
        ["Explain password hashing and salting", "Compare server sessions with signed tokens", "Check ownership on every private resource", "Describe the OAuth authorisation code flow"],
        "Take an endpoint like /orders/{id}. Write a test that logs in as one user and tries to read another user's order, then make it pass.",
    ),
    "db-optimisation": _l(
        "A slow query usually reads far more rows than it returns. Indexes let the database jump to the rows it needs, at the cost of extra work on every write.",
        ["Read a query plan", "Choose columns and order for a composite index", "Recognise the N+1 query problem", "Decide when to denormalise"],
        "Load 500,000 rows into a table. Use EXPLAIN ANALYZE on a filtered, sorted query before and after adding an index, and explain the difference.",
    ),
    "docker": _l(
        "A container is a normal process with its own view of the file system and network. An image is the recipe's result, built in layers, so the order of your Dockerfile decides how fast rebuilds are.",
        ["Explain images, containers and layers", "Write a small multi-stage Dockerfile", "Persist data with volumes", "Connect services with Compose"],
        "Containerise a small web app. Reorder the Dockerfile so changing one source file does not reinstall dependencies, and run it as a non-root user.",
        "Package an API, database and worker with Compose, including health checks and a one-command start.",
    ),
    "kubernetes": _l(
        "Kubernetes compares the state you declare with what is running and keeps closing the gap. You rarely start containers yourself; you describe how many should exist and it does the rest.",
        ["Explain pods, deployments and services", "Set requests, limits and probes", "Roll out and roll back a release", "Debug a pod that will not start"],
        "Deploy a small app to a local cluster. Break the readiness probe on purpose and describe what happens to traffic.",
    ),
    "cicd": _l(
        "Continuous integration proves every change works with everyone else's. Continuous delivery keeps the result ready to release, so shipping becomes a routine decision.",
        ["Build a pipeline that lints, tests and builds", "Cache dependencies safely", "Keep secrets out of logs and code", "Plan a rollback"],
        "Add a workflow to one of your repositories that runs tests on every pull request and fails when coverage drops.",
    ),
    "testing": _l(
        "A good test fails for one reason and explains it. Test behaviour that users depend on, not the private steps the code takes to get there.",
        ["Choose between unit, integration and end-to-end tests", "Structure a test as arrange, act, assert", "Replace slow dependencies without hiding bugs", "Turn a bug report into a failing test first"],
        "Pick a function you wrote recently. List its edge cases, write a test for each, and note any bug you find.",
    ),
    "cloud": _l(
        "Cloud providers rent computing as services you can create through an API. The skill is choosing how much to manage yourself, and knowing what each choice costs.",
        ["Compare virtual machines, containers and serverless", "Explain regions and availability zones", "Apply least privilege to permissions", "Estimate and cap cost"],
        "Draw the deployment of a small web app with a database on a provider you choose. Mark the public parts, the private parts and what happens if one zone fails.",
    ),
    "aws": _l(
        "Most AWS systems are built from a few blocks: compute, storage, networking and identity. Learn those well and the other services become variations.",
        ["Choose between EC2, containers and Lambda", "Design a VPC with public and private subnets", "Write a least-privilege IAM policy", "Set a billing alarm before anything else"],
        "Host a static site with object storage and a content delivery network. Set a budget alert first and delete the resources afterwards.",
    ),
    "caching": _l(
        "A cache trades freshness for speed. The hard part is deciding when a stored answer stops being true, and what happens when many requests miss at once.",
        ["Explain cache-aside", "Choose an expiry time and justify it", "Describe a cache stampede and one way to prevent it", "Decide what should never be cached"],
        "Add a cache in front of a slow function. Measure hit rate and response time, then change the data and show how stale results are handled.",
    ),
    "message-queues": _l(
        "A queue lets one part of a system hand over work without waiting for it. That buys resilience, and it means you must handle messages that arrive twice, late or out of order.",
        ["Explain when asynchronous work helps", "Compare at-least-once and at-most-once delivery", "Write an idempotent consumer", "Use a dead-letter queue"],
        "Write a consumer that charges an order. Deliver the same message twice and prove the customer is charged once.",
    ),
    "system-design": _l(
        "System design is a conversation about trade-offs. Agree on what the system must do and how big it is, sketch the simplest thing that works, then find what breaks first.",
        ["Turn a vague request into requirements and estimates", "Draw a baseline design and name its bottleneck", "Choose data storage based on access patterns", "Discuss failure, consistency and cost"],
        "Design a URL shortener on one page: requirements, traffic estimate, data model, main flow, first bottleneck and how you would fix it.",
        "Write a design document for a notification service, including failure handling and what you chose not to build.",
    ),
    "distributed-systems": _l(
        "Once work spans machines, messages can be lost, delayed or repeated, and clocks disagree. Distributed design is about staying correct anyway.",
        ["Explain what CAP does and does not say", "Compare replication and partitioning", "Use timeouts, retries and backoff without causing overload", "Describe consensus at a high level"],
        "Take a service that calls two others. List every way a call can fail and what the user should see in each case.",
    ),
    "observability": _l(
        "Logs say what happened, metrics say how often, and traces show where the time went. You need enough of each to answer questions you did not plan for.",
        ["Choose useful service metrics", "Write structured logs without personal data", "Follow a request with a trace", "Create an alert that is worth waking up for"],
        "Instrument a small API with request count, error rate and latency. Create one alert and explain its threshold.",
    ),
    "security": _l(
        "Most security problems come from trusting input or forgetting a check. Think about what an attacker controls, then make the unsafe path impossible instead of merely discouraged.",
        ["Prevent injection with parameterised queries", "Explain cross-site scripting and request forgery", "Protect secrets", "Review a feature by asking how it could be abused"],
        "Review one of your own projects against the OWASP Top Ten. Record what you found and fix the most serious item.",
    ),
    "statistics": _l(
        "Statistics helps you say how sure you are. A single average hides the spread, and a small sample can look convincing by luck alone.",
        ["Describe a distribution with more than its mean", "Interpret a confidence interval", "Explain a p-value correctly", "Spot confounding in a claim"],
        "Take a public dataset, compare two groups, and write three sentences a manager could act on, including how uncertain you are.",
    ),
    "pandas": _l(
        "Pandas works on whole columns at once. Thinking in columns instead of rows makes code both shorter and much faster.",
        ["Select and filter without chained assignment", "Join and aggregate tables", "Handle missing values on purpose", "Replace a loop with a vectorised operation"],
        "Clean a messy CSV with missing values and duplicates. Write down each decision you made and why.",
        "Analyse a public dataset from loading to conclusions, with a reproducible notebook and a one-page summary.",
    ),
    "data-viz": _l(
        "A chart is an answer to one question. Choose the form that makes the comparison easy and remove everything that does not help the reader make it.",
        ["Match chart type to question", "Label axes, units and sources", "Avoid misleading scales", "Lead with the conclusion"],
        "Take one dataset and answer three different questions with three different charts. Write the takeaway as each title.",
    ),
    "etl": _l(
        "A data pipeline moves and reshapes data on a schedule. The important property is that running it twice does no harm, because sooner or later it will run twice.",
        ["Compare ETL and ELT", "Make a load idempotent", "Handle late and malformed records", "Test data quality"],
        "Write a daily job that loads a file into a table. Run it twice and prove there are no duplicates.",
        "Build a small pipeline from a public API to a database with scheduling, checks and a dashboard.",
    ),
    "machine-learning": _l(
        "A model learns a pattern from examples and is only useful if the pattern holds on data it has not seen. Most of the work is framing the problem, preparing data and measuring honestly.",
        ["Split data without leakage", "Explain bias and variance", "Choose a metric that matches the cost of mistakes", "Beat a simple baseline before trying anything complex"],
        "Train a baseline and one better model on a tabular dataset. Report cross-validated results and one case where the model fails.",
        "Build an end-to-end prediction project with data checks, evaluation, a small API and an honest limitations section.",
    ),
    "ml-maths": _l(
        "Training a model means nudging parameters in the direction that reduces error. Linear algebra describes the data, calculus gives the direction, and probability describes the uncertainty.",
        ["Interpret a matrix as a transformation", "Compute a gradient by hand for a small function", "Explain gradient descent with a picture", "Use Bayes' rule on a real example"],
        "Implement linear regression with gradient descent using only NumPy. Check your gradient against a numerical estimate.",
    ),
    "deep-learning": _l(
        "A neural network stacks simple layers so later ones can build on features found by earlier ones. Backpropagation tells every weight how it contributed to the error.",
        ["Trace a forward and backward pass", "Diagnose overfitting from training curves", "Explain why normalisation and residual connections help", "Choose a learning rate"],
        "Write a two-layer network in NumPy and train it on a small dataset. Then build the same network in PyTorch and compare.",
        "Train an image classifier with a clear baseline, augmentation, error analysis and reproducible settings.",
    ),
    "pytorch": _l(
        "PyTorch records operations on tensors as they happen, then walks that record backwards to compute gradients. A training loop is five lines you should be able to write from memory.",
        ["Write a training loop from memory", "Build a Dataset and DataLoader", "Explain train and eval modes", "Save and restore a checkpoint"],
        "Write a training loop without looking anything up. Overfit ten samples on purpose to prove that it works.",
    ),
    "nlp": _l(
        "Language models need text turned into numbers. How you split text into tokens and represent them decides what a model can notice.",
        ["Explain tokenisation", "Compare TF-IDF with embeddings", "Evaluate a text classifier with precision and recall", "Describe attention in plain words"],
        "Build a sentiment classifier with TF-IDF and logistic regression, then study twenty mistakes and group them by cause.",
    ),
    "llm": _l(
        "A large language model predicts the next token from everything before it. It is fluent by design and correct only when the context and task allow it, so evaluation matters as much as prompting.",
        ["Explain tokens, context windows and temperature", "Write a prompt with a testable output format", "Compare prompting, retrieval and fine-tuning", "Build a small evaluation set"],
        "Pick one narrow task. Write twenty test cases, measure a first prompt, then improve it using only what the failures show you.",
        "Build an assistant for one document set with citations, refusal when the answer is missing, and an evaluation report.",
    ),
    "rag": _l(
        "Retrieval gives a model the right passages before it answers. If retrieval brings back the wrong text, no prompt can fix the answer, so measure the two parts separately.",
        ["Choose a chunking strategy", "Explain embeddings and similarity search", "Measure retrieval with recall at k", "Reduce unsupported answers with citations"],
        "Index a small document set, write fifteen questions with known source passages, and report recall at 5 for two chunk sizes.",
    ),
    "mlops": _l(
        "A model in production is software whose behaviour depends on data. You need to know which data, code and parameters produced it, and notice when the world has moved on.",
        ["Track experiments and data versions", "Package a model behind an API", "Detect data drift", "Plan a safe rollout and rollback"],
        "Serve a trained model behind an endpoint, log its inputs safely and write a check that compares today's inputs with training data.",
    ),
    "communication": _l(
        "Interviewers cannot see your thinking unless you tell a clear story. STAR gives it a shape: the situation, your task, the action you took and the result.",
        ["Prepare five stories that cover common themes", "Say what you did, not only what the team did", "Give a result with a number where you honestly can", "Explain what you would change"],
        "Write STAR notes for a conflict, a failure, a deadline, a time you led and a time you learned something fast. Say each aloud in two minutes.",
    ),
}

LESSONS |= {key: _l(*content) for key, content in LESSONS_MORE.items()}

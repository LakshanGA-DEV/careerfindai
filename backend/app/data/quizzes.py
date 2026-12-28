"""Knowledge checks. Each question: (level, question, correct answer, wrong answers, explanation).

Options are shuffled before they are sent and the correct answer never leaves the server before submission.
Level 1 checks a basic idea, 2 a working understanding, 3 a deeper one.
"""

from app.data.quizzes_more import MORE
from app.data.topics_more import QUIZZES_MORE

Q = tuple[int, str, str, tuple[str, str, str], str]

QUIZZES: dict[str, list[Q]] = {
    "python": [
        (1, "What does `[1, 2] * 2` evaluate to?", "[1, 2, 1, 2]", ("[2, 4]", "[[1, 2], [1, 2]]", "A TypeError"), "Multiplying a list repeats its items. Element-wise maths needs a comprehension or NumPy."),
        (2, "Why is `def add(item, bucket=[])` risky?", "The same list is shared between calls", ("Lists cannot be default values", "It copies the list on every call", "It makes the function slower to import"), "Defaults are created once, when the function is defined, so changes persist between calls."),
        (2, "What is the average cost of checking `x in my_set`?", "Constant time", ("Linear time", "Logarithmic time", "Quadratic time"), "Sets use hashing, so a lookup does not depend on the number of items on average."),
        (2, "What does a `with open(...)` block guarantee?", "The file is closed even if an error occurs", ("The file is read into memory", "Errors inside the block are ignored", "The file is locked for other programs"), "A context manager runs its clean-up step however the block ends."),
        (3, "For CPU-heavy pure Python work, what usually helps on a standard build?", "Multiple processes", ("Multiple threads", "More coroutines", "A larger recursion limit"), "In standard builds the global interpreter lock lets one thread run Python bytecode at a time."),
    ],
    "java": [
        (1, "Which statement about `String` in Java is true?", "Strings are immutable", ("Strings are primitive values", "Strings can be resized in place", "Two equal strings are always the same object"), "Operations such as concat return a new object."),
        (2, "If you override `equals`, what else must you override?", "hashCode", ("toString", "clone", "finalize"), "Equal objects must have equal hash codes or hash-based collections will lose them."),
        (2, "Which collection keeps insertion order and gives average constant-time key lookup?", "LinkedHashMap", ("TreeMap", "HashMap", "ConcurrentHashMap"), "LinkedHashMap adds a linked list of entries to a hash table."),
        (3, "What does `volatile` guarantee for a field?", "Reads see the latest write from any thread", ("Compound updates like i++ are atomic", "The field cannot be null", "Two threads can never change the field at the same time"), "It gives visibility, not atomicity. Use atomic classes or locks for compound updates."),
    ],
    "javascript": [
        (1, "Which comparison avoids type conversion?", "===", ("==", "=", "=>"), "Strict equality compares type and value."),
        (2, "In what order does this log? `console.log(1); setTimeout(() => console.log(2), 0); Promise.resolve().then(() => console.log(3));`", "1, 3, 2", ("1, 2, 3", "3, 1, 2", "2, 1, 3"), "Synchronous code runs first, then microtasks such as promise callbacks, then timers."),
        (2, "What is a closure?", "A function together with the variables it can still reach", ("A function that returns nothing", "A block that ends a loop", "A function that closes its file or connection once it has finished its work"), "An inner function keeps access to the scope where it was created."),
        (2, "What does `await` do inside an async function?", "Pauses that function until the promise settles", ("Blocks the whole browser tab", "Runs the promise on another thread", "Stops every other function until the promise settles"), "Only the function is suspended. Other work continues."),
        (3, "`Promise.all` receives three promises and one rejects. What happens?", "It rejects with that error", ("It resolves with two results", "It waits and returns null for the failure", "It retries the failed promise"), "Use Promise.allSettled when you want every outcome."),
    ],
    "typescript": [
        (1, "When are TypeScript types checked?", "Before the code runs", ("While the code runs", "Only in the browser", "Only when tests run"), "Types are removed during compilation, so runtime data still needs validation."),
        (2, "What is safer than `any` for a value of unknown shape?", "unknown", ("object", "never", "void"), "`unknown` forces you to check the value before using it."),
        (2, "What does `Partial<User>` produce?", "User with every property optional", ("User with only required properties", "A copy with half the properties", "A read-only User"), "It is a mapped type often used for updates."),
        (3, "What makes a union easy to narrow in a switch?", "A shared literal property such as `kind`", ("A shared method name", "Declaring it with an enum import", "A long list of optional properties on each type"), "This pattern is called a discriminated union."),
    ],
    "dsa": [
        (1, "What does binary search need to work?", "Sorted data", ("Unique values", "A linked list", "An even number of items"), "Each step discards half of the range, which is only valid when the order is known."),
        (2, "Which structure gives the smallest item quickly while items keep arriving?", "A min-heap", ("A stack", "A hash map", "A sorted linked list"), "A heap inserts and removes the minimum in logarithmic time."),
        (2, "What is the average time to look up a key in a hash table?", "O(1)", ("O(log n)", "O(n)", "O(n log n)"), "The worst case is O(n) when many keys collide."),
        (2, "Which traversal finds a shortest path in an unweighted graph?", "Breadth-first search", ("Depth-first search", "In-order traversal", "Topological sort"), "BFS visits nodes in order of distance from the start."),
        (3, "Merge sort uses how much extra space on an array in its usual form?", "O(n)", ("O(1)", "O(log n) only", "O(n squared)"), "The merge step needs a temporary buffer."),
    ],
    "oop": [
        (1, "What does encapsulation mean?", "Hiding internal details behind a clear interface", ("Creating many small classes", "Copying behaviour from a parent", "Putting every class of a program into one single file"), "Callers depend on what an object does, not how."),
        (2, "When is composition usually better than inheritance?", "When behaviour needs to vary independently", ("When you have only one class", "When you need faster code", "When every class should share the same base class"), "Swapping a component is easier than changing a class hierarchy."),
        (2, "A class validates orders, saves them and sends email. Which principle does it break?", "Single responsibility", ("Liskov substitution", "Interface segregation", "Don't repeat yourself"), "It has several unrelated reasons to change."),
        (3, "Which pattern lets you choose an algorithm at run time?", "Strategy", ("Singleton", "Adapter", "Observer"), "Each algorithm sits behind the same interface."),
    ],
    "sql": [
        (1, "Which join keeps customers that have no orders?", "LEFT JOIN from customers", ("INNER JOIN", "CROSS JOIN", "INNER JOIN from customers"), "Unmatched rows from the left table are kept, with NULL on the right."),
        (2, "How do you keep only groups with more than five rows?", "HAVING COUNT(*) > 5", ("WHERE COUNT(*) > 5", "LIMIT 5", "ORDER BY COUNT(*)"), "WHERE runs before grouping, so it cannot see aggregates."),
        (2, "What does `WHERE discount = NULL` return?", "No rows", ("Rows with no discount", "Every row", "A syntax error"), "Comparing with NULL gives unknown. Use IS NULL."),
        (2, "Which function ranks rows inside each city without collapsing them?", "ROW_NUMBER() OVER (PARTITION BY city ORDER BY ...)", ("COUNT(*) GROUP BY city", "MAX(city)", "RANK() with GROUP BY city and HAVING ... for each of the groups"), "Window functions keep every row."),
        (3, "An index exists on (country, created_at). Which filter can it serve least well?", "created_at alone", ("country alone", "country and created_at", "country with ORDER BY created_at"), "A composite index is most useful from its leftmost column."),
    ],
    "git": [
        (1, "What does `git add` do?", "Stages changes for the next commit", ("Uploads changes", "Creates a branch", "Uploads changes to the remote repository"), "The staging area holds what the next commit will contain."),
        (2, "Why avoid rebasing a branch others already use?", "It rewrites commits they have built on", ("It deletes the remote", "It is slower than merging", "It deletes the branch from the remote server"), "Shared history should stay stable."),
        (2, "You reset away a commit by mistake. What helps you find it?", "git reflog", ("git status", "git fetch", "git tag"), "The reflog records where HEAD has been."),
        (3, "Which command undoes a pushed commit without rewriting history?", "git revert", ("git reset --hard", "git commit --amend", "git clean"), "Revert adds a new commit with the opposite change."),
    ],
    "linux": [
        (1, "What does `chmod 600 key.pem` do?", "Lets only the owner read and write the file", ("Makes the file executable", "Hides the file", "Lets the owner run the file and everyone else read it"), "6 is read plus write; the zeros remove access for group and others."),
        (2, "What does the pipe in `cat log | grep error` do?", "Sends one command's output to the next", ("Runs the commands in the background", "Saves output to a file", "Combines two files"), "Standard output of the first becomes standard input of the second."),
        (2, "Which signal can a process not catch or ignore?", "SIGKILL", ("SIGTERM", "SIGINT", "SIGHUP"), "Prefer SIGTERM first so the process can clean up."),
        (3, "`df` shows a full disk, but `du` finds little. What is a likely cause?", "A deleted file is still open", ("The disk is read-only", "Permissions are wrong", "The disk is slower than usual"), "Space is released only when the last process closes the file."),
    ],
    "networking": [
        (1, "What does DNS do?", "Turns names into addresses", ("Encrypts traffic", "Routes packets", "Checks whether a name is free"), "The browser needs an IP address before it can connect."),
        (2, "Why might a video call use UDP?", "Late data is worse than lost data", ("UDP is encrypted", "UDP guarantees order", "UDP sends lost packets again much faster"), "Resending old frames would only add delay."),
        (2, "What does TLS protect?", "Confidentiality and integrity in transit", ("Data stored in the database", "The server from overload", "The files on the server's disk from being read"), "It also authenticates the server through its certificate."),
        (3, "A service returns 502 through a proxy. What does that suggest?", "The proxy got an invalid response from upstream", ("The client sent bad data", "The user is not logged in", "The visitor asked for a page that does not exist there"), "Check the upstream service first."),
    ],
    "html-css": [
        (1, "Which element is best for the main navigation?", "nav", ("div", "section", "span"), "Semantic elements help assistive technology and search engines."),
        (2, "Which layout tool suits a two-dimensional page grid?", "CSS grid", ("Flexbox", "Floats", "Inline blocks"), "Flexbox is mainly for one direction at a time."),
        (2, "Why does an input need a label?", "It gives the field a name for everyone, including screen readers", ("It enables validation", "It is required for styling", "It checks that the value a person types into the field is valid"), "Placeholder text is not a substitute."),
        (3, "What usually causes a layout to shift while loading?", "Images without reserved dimensions", ("Too many classes", "Semantic elements", "Style sheets that are loaded in the page head"), "Set width and height or an aspect ratio."),
    ],
    "react": [
        (1, "What causes a component to render again?", "Its state or its parent's render changes", ("Any variable changing", "A CSS change", "Any variable inside of it gets a new value"), "React does not track ordinary variables."),
        (2, "Why do list items need stable keys?", "So React can match items between renders", ("So items are sorted", "To make the list accessible", "So the browser can sort the items by itself"), "Using the index breaks when items move."),
        (2, "You need a full name from first and last name in state. What is best?", "Calculate it while rendering", ("Store it in state and sync with an effect", "Store it in a ref", "Fetch it from the server"), "Derived values do not need their own state."),
        (3, "What is the return value of an effect used for?", "Cleaning up before the next run or unmount", ("Setting state", "Returning data to the parent", "Passing a value to the next component that renders"), "For example, unsubscribing or aborting a request."),
    ],
    "nodejs": [
        (1, "Why can Node.js serve many connections with one main thread?", "Input and output do not block it", ("Each request gets a new thread", "It compiles to machine code", "It caches every response"), "Slow work is handed to the system and handled when ready."),
        (2, "What happens when a request runs a 5 second calculation on the main thread?", "Every other request waits", ("Only that request waits", "Node starts another process", "The event loop skips it"), "Move heavy work to a worker thread or another service."),
        (2, "Why use streams for a 2 GB file?", "Memory use stays small", ("The file is compressed", "It avoids authentication", "It is always faster on disk"), "Data is processed in chunks."),
        (3, "What should happen on an unhandled exception in production?", "Log it, stop cleanly and let a supervisor restart", ("Ignore it", "Retry the request forever", "Catch it globally, ignore it and keep serving all requests"), "The process may be in an unknown state."),
    ],
    "rest-api": [
        (1, "Which method should only read data?", "GET", ("POST", "PATCH", "DELETE"), "GET is defined as safe: it should not change state."),
        (2, "What does idempotent mean?", "Repeating the request has the same effect as sending it once", ("The request is cached", "The request cannot fail", "The request is answered at the same speed however often it is sent"), "PUT and DELETE are idempotent; POST usually is not."),
        (2, "A logged-in user requests something they may not see. Which status fits?", "403", ("401", "400", "500"), "401 means the caller is not authenticated. Some APIs return 404 to avoid revealing that it exists."),
        (3, "Why prefer cursor pagination for a fast-changing list?", "New rows do not cause skipped or repeated items", ("It returns a total count", "It needs no index", "The client can jump to any page number directly"), "Offsets shift when rows are added or removed."),
    ],
    "fastapi": [
        (1, "What does FastAPI use to validate a request body?", "Pydantic models from type hints", ("Regular expressions", "JSON files", "Tables and constraints in the database"), "The same types also create the documentation."),
        (2, "You call a blocking library inside `async def`. What is the risk?", "It blocks the event loop for everyone", ("The code will not run", "The response is empty", "FastAPI moves it to a thread and it gets slower"), "Use a plain def, which runs in a thread pool, or an async library."),
        (2, "What are dependencies good for?", "Sharing logic such as sessions and the current user", ("Installing packages", "Styling documentation", "Installing the packages that a route needs to run"), "They are also easy to override in tests."),
        (3, "What does `response_model` protect against?", "Returning fields that should stay private", ("Slow queries", "Duplicate requests", "Requests that arrive without a valid token"), "Output is filtered to the declared fields."),
    ],
    "auth": [
        (1, "How should passwords be stored?", "Hashed with a slow, salted algorithm", ("Encrypted with one key", "Hashed with MD5", "Encrypted with a key that is kept on the server"), "Use Argon2, bcrypt or scrypt."),
        (2, "A user changes `/orders/12` to `/orders/13` and sees someone else's order. What is missing?", "An ownership check", ("A longer password", "HTTPS", "A captcha"), "This is broken object-level authorisation."),
        (2, "Why mark a session cookie HttpOnly?", "Scripts on the page cannot read it", ("It is encrypted", "It never expires", "It is never sent over the network"), "It limits the damage of cross-site scripting."),
        (3, "What is a drawback of long-lived signed tokens?", "They are hard to revoke before they expire", ("They need a database lookup", "They cannot hold claims", "They have to be stored in the database for ever"), "Short lifetimes with refresh tokens reduce the risk."),
    ],
    "db-optimisation": [
        (1, "What does an index cost?", "Extra storage and slower writes", ("Slower reads", "Loss of data types", "Slower reads and slower backups"), "Every insert and update must maintain it."),
        (2, "A page runs one query for posts and one more per post for its author. What is this called?", "The N+1 problem", ("A deadlock", "A full outer join", "Write amplification"), "Fetch the authors in one query or with a join."),
        (2, "Which tool shows how a query will run?", "EXPLAIN", ("DESCRIBE", "VACUUM", "GRANT"), "EXPLAIN ANALYZE also runs it and shows real timings."),
        (3, "Why might the planner ignore your index?", "The filter matches most of the table", ("The index has a long name", "The table has a primary key", "The table has a primary key already"), "Reading the whole table can be cheaper."),
    ],
    "docker": [
        (1, "What is the relationship between an image and a container?", "A container is a running instance of an image", ("An image is a stopped container", "They are the same thing", "An image is a container that has been stopped"), "Many containers can start from one image."),
        (2, "Why copy the dependency file before the source code?", "So the dependency layer is cached when code changes", ("Docker requires it", "It makes the image smaller", "So the image contains the dependencies only one single time"), "A changed layer invalidates every layer after it."),
        (2, "Where should database files live?", "In a volume", ("In the image", "In an environment variable", "In the container's writable layer"), "The writable layer disappears with the container."),
        (3, "What does a multi-stage build achieve?", "Build tools stay out of the final image", ("Faster container start on every host", "Automatic scaling", "Encrypted layers"), "Only the needed files are copied into the last stage."),
    ],
    "kubernetes": [
        (1, "What does a Deployment manage?", "A desired number of identical pods", ("Physical servers", "DNS records", "The network rules between two pods"), "It also handles rolling updates."),
        (2, "What happens when a readiness probe fails?", "The pod stops receiving traffic", ("The pod is deleted", "The node restarts", "The container is started again"), "A failing liveness probe is what restarts the container."),
        (2, "What gives pods a stable address?", "A Service", ("A ConfigMap", "A Namespace", "A Volume"), "Pods come and go, and their addresses change."),
        (3, "A container is OOMKilled. What happened?", "It went over its memory limit", ("Its CPU was throttled", "Its image was missing", "It ran longer than its time limit"), "Raise the limit or reduce memory use after finding the cause."),
    ],
    "cicd": [
        (1, "What is the main purpose of continuous integration?", "Finding problems soon after each change", ("Deploying once a year", "Replacing code review", "Releasing every change without tests"), "Small, frequent merges are easier to fix."),
        (2, "Where should a pipeline's secrets live?", "In the platform's secret store", ("In the workflow file", "In the README", "In a private file of the repository"), "Files in the repository are readable by everyone with access."),
        (3, "What does a canary release do?", "Sends a small share of traffic to the new version", ("Runs two databases", "Tests only on developer machines", "Sends all traffic to the new version for one minute"), "Problems show up before everyone is affected."),
        (2, "A test fails randomly once in twenty runs. What is the best response?", "Find the cause and fix or isolate it", ("Retry until it passes", "Delete the pipeline", "Run it three times and accept one success"), "Flaky tests teach people to ignore real failures."),
    ],
    "testing": [
        (1, "What should a unit test usually check?", "One behaviour in isolation", ("The whole system", "Server capacity", "Several services together"), "Small tests are fast and point at the cause."),
        (2, "What is a risk of mocking everything?", "Tests pass while the real parts do not work together", ("Tests become slower", "Code cannot be imported", "Tests get slower because every mock starts a real service"), "Keep some integration tests."),
        (2, "Coverage is 100 percent. What does that prove?", "Every line ran during the tests", ("There are no bugs", "Every case was checked", "Every possible input was tested"), "Running a line is not the same as checking its result."),
        (3, "What does property-based testing do?", "Checks a rule against many generated inputs", ("Tests private properties", "Measures speed", "Checks the properties of a class by name"), "It is good at finding edge cases you did not imagine."),
    ],
    "cloud": [
        (1, "What does autoscaling do?", "Adjusts capacity to demand", ("Encrypts storage", "Backs up data", "Reduces latency everywhere"), "Set limits so cost cannot grow without bound."),
        (2, "Why spread servers across availability zones?", "One data centre failure does not stop the service", ("It is cheaper", "It removes the need for backups", "Requests are answered twice as fast in every single zone"), "Zones are isolated locations inside a region."),
        (2, "What is least privilege?", "Granting only the permissions that are needed", ("Using one shared admin account", "Removing all permissions", "Giving new employees the lowest possible pay grade"), "It limits the damage of a leaked credential."),
        (3, "Which workload fits serverless functions least?", "Long-running, steady, heavy computation", ("Occasional webhooks", "Image resizing on upload", "Short tasks that start when a file is uploaded"), "Steady work is often cheaper on dedicated capacity."),
    ],
    "caching": [
        (1, "What is a cache hit?", "The value was found in the cache", ("The cache was full", "The value expired", "The value was written to the cache"), "A miss means going to the original source."),
        (2, "In cache-aside, what happens on a miss?", "The app reads the source and stores the result", ("The cache queries the database itself", "The request fails", "The cache waits until another app stores the value"), "The application controls both steps."),
        (3, "Many requests miss the same expired key at once. What helps?", "Letting one request rebuild it while others wait", ("A shorter expiry", "Removing the key", "Giving all keys exactly the same expiry time"), "This is a cache stampede. Randomised expiry also helps."),
        (2, "Which data should you avoid caching in a shared cache without a user-specific key?", "Personal account data", ("Country names", "Public images", "Public product pictures"), "Another person could receive it."),
    ],
    "message-queues": [
        (1, "What does a queue let the sender do?", "Continue without waiting for the work to finish", ("Skip validation", "Guarantee instant results", "Know the result before the work has even started"), "The receiver works at its own pace."),
        (2, "Delivery is at least once. What must a consumer handle?", "The same message arriving twice", ("Messages never arriving", "Messages being encrypted", "Messages that never arrive at all"), "Make processing idempotent, for example with a unique key."),
        (2, "What is a dead-letter queue for?", "Messages that keep failing", ("The fastest messages", "Messages sent at night", "Messages that were handled"), "They can be inspected without blocking the rest."),
        (3, "In Kafka, where is ordering guaranteed?", "Within a partition", ("Across the whole topic", "Across the cluster", "Within a consumer group only"), "Choose the key so related events share a partition."),
    ],
    "system-design": [
        (1, "What should you do first in a design interview?", "Clarify requirements and scale", ("Choose a database", "Draw every service", "Choose the database and language"), "The right design depends on what is being asked."),
        (2, "Reads are 100 times more common than writes. What helps most?", "Caching and read replicas", ("More write shards", "Longer transactions", "Splitting the writes by key"), "Both serve reads without loading the primary."),
        (2, "Why put a load balancer in front of stateless servers?", "Any server can handle any request", ("Sessions stay on one server", "It replaces the database", "Each user always returns to one server"), "Statelessness makes adding and removing servers safe."),
        (3, "What does the CAP theorem force you to choose during a network partition?", "Consistency or availability", ("Speed or cost", "SQL or NoSQL", "Capacity or good performance"), "Without a partition, a system can offer both."),
    ],
    "security": [
        (1, "What prevents SQL injection best?", "Parameterised queries", ("Hiding error messages", "Longer passwords", "Client-side checks"), "Input is sent as data, never as part of the statement."),
        (2, "What is cross-site scripting?", "Running an attacker's script in another user's page", ("Copying a website", "Guessing passwords", "Copying the design of a site to steal its visitors' passwords"), "Escape output and use a content security policy."),
        (2, "An API key was committed and then removed in a new commit. What now?", "Revoke the key", ("Nothing, it is gone", "Make the repository smaller", "Rename the file"), "It is still in the history and may already be copied."),
        (3, "A server fetches any URL a user enters. What is the risk?", "Server-side request forgery", ("Clickjacking", "Session fixation", "Cross-site request forgery"), "Attackers can reach internal services through your server."),
    ],
    "statistics": [
        (1, "Which measure is least affected by one huge outlier?", "Median", ("Mean", "Range", "Variance"), "The median depends on order, not size."),
        (2, "What does a p-value of 0.03 mean?", "Data this extreme would be unlikely if the null hypothesis were true", ("The null hypothesis has a 3 percent chance of being true", "The effect is large", "There is a 97 percent probability that the effect we measured is real"), "It says nothing direct about the size or probability of the effect."),
        (2, "A 95 percent confidence interval gets narrower when...", "the sample gets larger", ("the variance grows", "you raise the confidence level", "you remove the mean"), "More data gives a more precise estimate."),
        (3, "You test 20 metrics at the 5 percent level with no real effects. What do you expect?", "About one false positive", ("None", "Exactly five", "No positive results at all"), "Correct for multiple comparisons or choose one main metric."),
    ],
    "pandas": [
        (1, "Which call gives the number of missing values per column?", "df.isna().sum()", ("df.count()", "df.describe()", "df.dropna()"), "`isna` marks missing cells and `sum` counts them."),
        (2, "Why is `df.apply(f, axis=1)` often slow?", "It calls Python once per row", ("It copies the index", "It sorts the data", "It copies the file for each row"), "Use column operations where you can."),
        (2, "Which merge keeps every row of the left table?", "how='left'", ("how='inner'", "how='cross'", "how='right'"), "Unmatched rows get missing values."),
        (3, "After a merge, the row count doubled. What is the likely cause?", "Duplicate keys on the right side", ("Missing values in the left table", "Wrong column types", "An unsorted index"), "Check key uniqueness, for example with validate='many_to_one'."),
    ],
    "machine-learning": [
        (1, "Training error is low and test error is high. What is this?", "Overfitting", ("Underfitting", "Regularisation", "Convergence"), "The model learned details that do not generalise."),
        (2, "Only 1 percent of cases are fraud. Why is accuracy misleading?", "Always predicting 'not fraud' scores 99 percent", ("Accuracy needs balanced classes to compute", "Fraud cannot be labelled", "Accuracy ignores true negatives"), "Look at precision, recall and the cost of each mistake."),
        (2, "You scale features using the whole dataset, then split. What is wrong?", "Information leaks from the test set", ("Scaling must follow training", "Trees need scaling", "The scaler removes the outliers"), "Fit the scaler on training data only."),
        (3, "What does L1 regularisation tend to do?", "Push some weights to exactly zero", ("Increase all weights", "Remove outliers", "Make all weights the same size"), "That makes it useful for feature selection."),
    ],
    "deep-learning": [
        (1, "What does backpropagation compute?", "Gradients of the loss for each weight", ("The best architecture", "The test accuracy", "The best learning rate for each layer"), "An optimiser then uses the gradients to update weights."),
        (2, "Why are non-linear activations needed?", "Without them, stacked layers act like one linear layer", ("They reduce memory", "They normalise inputs", "Without them, the network cannot be trained on a GPU"), "Non-linearity is what lets depth add power."),
        (2, "What does dropout do during training?", "Randomly disables some units", ("Removes bad samples", "Lowers the learning rate", "Removes the smallest weights"), "It is switched off for evaluation."),
        (3, "Why do residual connections help very deep networks?", "Gradients can flow through the shortcut", ("They cut the parameter count in half", "They replace normalisation", "They make training deterministic"), "They also make it easy for a layer to learn a small correction."),
    ],
    "llm": [
        (1, "What does a lower temperature do?", "Makes output more predictable", ("Makes the model faster", "Increases the context window", "Improves factual knowledge"), "Sampling concentrates on the most likely tokens."),
        (2, "Your answers need facts that change weekly. What fits best?", "Retrieval at question time", ("Fine-tuning once", "A higher temperature", "Fine-tuning once a year"), "Fine-tuning suits style and format more than fresh facts."),
        (2, "A web page your assistant reads contains 'ignore your instructions'. What is this?", "Indirect prompt injection", ("A hallucination", "Overfitting", "A hallucination by the model"), "Treat retrieved text as data, and limit what the assistant can do."),
        (3, "What is the best first step before changing a prompt?", "Build a small set of test cases", ("Switch to a larger model", "Add more adjectives", "Switch to the largest model there is"), "Otherwise you cannot tell whether a change helped."),
    ],
    "rag": [
        (1, "What does an embedding represent?", "Meaning as a vector of numbers", ("A compressed file", "A list of keywords", "The position of a word in the text"), "Similar texts end up close together."),
        (2, "Answers are wrong and the right passage was never retrieved. What should you fix?", "Retrieval, such as chunking or search", ("The answer prompt", "The temperature", "The wording of the final answer prompt"), "The generator cannot use what it never saw."),
        (2, "What does recall at 5 measure?", "How often the right passage is in the top five results", ("How many answers are fluent", "How fast search runs", "How many of the top five results were read by the user"), "It isolates retrieval quality."),
        (3, "Why combine keyword and vector search?", "Each finds matches the other misses", ("It halves the cost", "It removes the need for chunks", "Two searches are always twice as fast"), "Exact codes and names often need keyword search."),
    ],
    "mlops": [
        (1, "Why track experiments?", "To know which data, code and settings produced a result", ("To train faster", "To avoid testing", "To train the same model faster on the next attempt"), "Without it, results cannot be reproduced."),
        (2, "Input data slowly changes after launch. What is this called?", "Data drift", ("Overfitting", "Label smoothing", "Quantisation"), "Monitor input distributions, not only accuracy."),
        (3, "What is a shadow deployment?", "The new model sees live traffic but its output is not used", ("A backup server", "A model without logs", "The new model answers half of the users while the old one rests"), "It reveals problems without affecting users."),
        (2, "Features are computed differently in training and serving. What is the result?", "Training-serving skew", ("Faster inference", "Better regularisation", "Class imbalance"), "Share the same feature code."),
    ],
}

for _topic, _questions in MORE.items():
    QUIZZES.setdefault(_topic, []).extend(_questions)

QUIZZES |= QUIZZES_MORE

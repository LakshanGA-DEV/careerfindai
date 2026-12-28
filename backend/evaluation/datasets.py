"""Small hand-labelled datasets for measuring the rule-based parts of the product.

The texts were written for this project in the style of real postings. They are deliberately not used to tune
aliases one by one: when a case fails, prefer a general rule or accept and document the miss.
"""

# (text, required skills, preferred skills)
JOB_TEXTS = [
    ("## Requirements\n- Strong Java and Spring Boot\n- MySQL or PostgreSQL\n- REST services\n## Good to have\n- Kafka", {"java", "spring", "mysql", "postgresql", "rest-api"}, {"message-queues"}),
    ("## What you bring\n- You write clean TypeScript and React\n- You care about accessibility\n- GraphQL experience is a plus", {"typescript", "react", "accessibility"}, {"graphql"}),
    ("## Qualifications\n- Hands-on PyTorch or TensorFlow\n- Python, NumPy\n- Published NLP research preferred", {"pytorch", "tensorflow", "python", "pandas"}, {"nlp"}),
    ("## Must have\n- Terraform, AWS (EC2, S3, IAM)\n- Kubernetes with Helm\n- CI/CD with Jenkins\n## Nice to have\n- Go", {"terraform", "aws", "kubernetes", "cicd", "auth"}, {"go"}),
    ("## Skills\n- Advanced Excel and SQL\n- Power BI dashboards\n- Basic statistics", {"excel", "sql", "data-viz", "statistics"}, set()),
    ("## Who you are\n- Comfortable on the Linux command line and with Bash\n- Prometheus and Grafana\n- You enjoy on-call work", {"linux", "bash", "observability", "sre"}, set()),
    ("## Requirements\n- C++17 and multithreading\n- Data structures\n- Git", {"cpp", "operating-systems", "dsa", "git"}, set()),
    ("## Requirements\n- Kotlin and Jetpack Compose\n- Unit tests\n## Bonus\n- Flutter", {"kotlin", "android", "testing"}, {"flutter"}),
    ("## Requirements\n- Airflow, dbt and Snowflake\n- PySpark\n- Python", {"etl", "data-warehouse", "spark", "python"}, set()),
    ("## Requirements\n- LangChain, vector databases and prompt engineering\n- FastAPI\n- Docker", {"llm", "ai-agents", "rag", "fastapi", "docker"}, set()),
    ("## Requirements\n- Selenium, Postman and JMeter\n- Test automation in Java", {"e2e-testing", "api-testing", "testing", "java"}, set()),
    ("## Requirements\n- .NET Core and C#\n- Azure\n- SQL Server\n- Microservices", {"dotnet", "csharp", "azure", "sql", "microservices"}, set()),
    ("## About you\n- Ruby on Rails in production\n- Redis, Sidekiq\n- You go the extra mile and excel under pressure", {"rails", "ruby", "caching"}, set()),
    ("## Requirements\n- Node.js, Express and MongoDB\n- JWT authentication\n- AWS Lambda", {"nodejs", "mongodb", "auth", "aws"}, set()),
    ("## Requirements\n- Design scalable, fault-tolerant systems\n- Database schema design and query tuning\n- Mentoring", {"system-design", "distributed-systems", "db-optimisation"}, set()),
    ("## Requirements\n- Experience with R or Python\n- A/B testing\n- Clear communication with stakeholders", {"r", "python", "statistics"}, set()),
    # Second set, written after reading how real boards phrase things, and labelled before it was first run.
    ("## What we're looking for\n- 4+ years with Java, preferably using Spring Boot\n- Kafka or RabbitMQ", {"java", "message-queues"}, {"spring"}),
    ("## Requirements\n- Strong Python, Kubernetes is a plus\n- PostgreSQL", {"python", "postgresql"}, {"kubernetes"}),
    ("## Requirements\n- Go (preferred) or another backend language\n- gRPC\n- Docker", {"docker"}, {"go", "grpc"}),
    ("## Who you are\n- Helpful but not required: Rust and WebAssembly\n- Solid TypeScript", {"typescript"}, {"rust"}),
    ("## The role\nYou will build services in Go and talk to customers.\n## Requirements\n- Python\n- Linux", {"python", "linux"}, {"go"}),
    ("## About us\nWe sell a PostgreSQL hosting platform.\n## Requirements\n- React and CSS\n- Accessibility", {"react", "html-css", "accessibility"}, set()),
    ("## Requirements\n- Experience with AWS, GCP, Azure or similar\n- Terraform", {"aws", "gcp", "azure", "terraform"}, set()),
    ("## Qualifications\n- Quality assurance background, writing test plans\n- Playwright or Cypress", {"testing", "e2e-testing"}, set()),
    ("## Requirements\n- You know when to go to market and when to excel\n- Figma\n- Vue.js", {"vue"}, set()),
    ("## Requirements\n- Building tools for AI agents, for example MCP servers\n- Python", {"ai-agents", "python"}, set()),
    ("## Requirements\n- Deep knowledge of TLS and load balancing\n- Bash scripting", {"networking", "bash"}, set()),
    ("## Minimum requirements\n- Swift and UIKit\n- REST APIs\n## Preferred qualifications\n- Kotlin", {"swift", "ios", "rest-api"}, {"kotlin"}),
    ("## Requirements\n- Pandas and scikit-learn\n- Experiment design and hypothesis testing\n- Tableau, ideally", {"pandas", "machine-learning", "statistics"}, {"data-viz"}),
    ("## Must have\n- Monitoring and logging in production\n- Incident response\n- Ansible is optional", {"observability", "sre"}, {"terraform"}),
    ("## Requirements\n- OAuth and SAML\n- Threat modelling\n- Java or Kotlin", {"auth", "security", "java", "kotlin"}, set()),
    ("## Requirements\n- BigQuery and data modelling\n- Airflow\n- Nice to have: Spark, Scala", {"data-warehouse", "etl"}, {"spark", "scala"}),
]

# (text, lowest years asked for, highest years asked for). None means that the listing does not say.
YEAR_TEXTS = [
    ("## Requirements\n- 5+ years in machine learning systems, with 2+ years on inference", 5, None),
    ("## Requirements\n- 6+ years of commercial development with a JVM language, preferably Java", 6, None),
    ("## Requirements\n- 3-5 years of experience in data engineering", 3, 5),
    ("## Requirements\n- Two to four years building web applications", 2, 4),
    ("## Requirements\n- 5+ years of experience in business analysis or consulting", 5, None),
    ("## Requirements\n- PhD with 3+ years, or a bachelor's degree with 8+ years of experience", 8, None),
    ("## Who you are\n- This is a staff role, so ideally 12+ years of professional experience", 12, None),
    ("## Requirements\n- Python\n## Nice to have\n- 3 years with Kubernetes", None, None),
    ("## About us\nWe have been in business for over 20 years.\n## Requirements\n- SQL", None, None),
    ("## Requirements\n- At least 1 year of university education, or equivalent", None, None),
    ("## The job\nOur traffic grows 30 percent year over year.\n## Requirements\n- Go", None, None),
    ("## Requirements\n- Freshers welcome, 0-1 years of experience", 0, 1),
    ("## Requirements\n- A minimum of three years' experience with React", 3, None),
    ("## Benefits\n- Equity with a 4 year vesting schedule\n## Requirements\n- Java, 2 yrs", 2, None),
    ("## Requirements\n- Experience: 7 to 10 years\n- AWS", 7, 10),
    ("This is a 2 year fixed-term contract.\n## Requirements\n- C#", None, None),
    ("## Requirements\n- 10+ years overall, including 4 years as a lead", 10, None),
    ("## Requirements\n- Have 5+ years experience with cloud infrastructure (AWS required, others a plus)", 5, None),
]

# (question key, an answer that must not be rewarded). Each must score below the fair answer in ANSWERS.
WEAK_IN_DISGUISE = [
    ("sql-joins", "inner join left join match null customers orders both tables every keep unmatched because for example"),
    ("sql-joins", "An inner join keeps the customers without orders, and a left join removes every row that has no match."),
    ("rest-idempotency", "I like working with APIs because they are useful, for example in mobile apps. First I plan, then I build, and finally I test everything with my team so that the result is good."),
    ("ml-overfitting", "Overfitting is not detected by comparing training and validation error. I would never use regularisation, more data or cross-validation."),
    ("docker-image", "docker image layers slim multi-stage cache dockerignore dependency base build size"),
    ("auth-idor", "Being logged in is enough, so there is no need to check that the invoice belongs to the user."),
    ("db-slow-query", "explain index scan statistics locks deploy writes measure plan filter"),
    ("db-slow-query", "You do not need EXPLAIN and an index never helps. I would wait until the load is lower."),
    ("react-state", "What do I think about where state should live in a React application? State should live where it should live in a React application."),
    ("security-injection", "Prepared statements do not prevent it. String concatenation is safe when the database is new."),
]

# (question key, weak answer, fair answer, strong answer), ordered by a human reviewer
ANSWERS = [
    ("sql-joins", "Joins connect tables together in SQL.", "An inner join returns rows that match in both tables. A left join keeps all rows from the left one, for example all customers.", "An inner join of customers and orders returns only customers with a matching order. A left join keeps every customer and fills the order columns with NULL when nothing matches, which is useful because I can find customers who never ordered by filtering for NULL."),
    ("rest-idempotency", "I would tell the client not to retry.", "The client can send a unique key and the server checks whether it has seen it.", "I would make the call idempotent. The client sends a unique key, and the server saves the key with the first result in one transaction and returns the stored result on a retry. A unique constraint handles two retries that arrive concurrently, because only one insert can win."),
    ("ml-overfitting", "Overfitting is bad and makes the model wrong.", "Training accuracy is high but validation accuracy is lower. You can use dropout.", "I compare training and validation curves: if training keeps improving while validation stalls, the model is overfitting. I confirm with k-fold cross-validation, then try regularisation, a simpler model or more data, because each reduces variance at some cost in bias."),
    ("docker-image", "Use a faster computer.", "I would use a smaller base image such as slim and a .dockerignore file.", "First I would look at the layers. Then I would use a slim base image with a multi-stage build so compilers stay out, copy the dependency file before the source so that layer is cached, and add a .dockerignore, because node_modules and git history often add hundreds of megabytes."),
    ("auth-idor", "Use long random ids.", "Check that the user is logged in and that the invoice belongs to them.", "I authenticate the session, then query the invoice with both its id and the user id so another person's invoice is simply not found. Random ids help but do not replace the check. I add a test with a second user, and support staff would need an explicit permission."),
    ("db-slow-query", "Restart the database.", "I would look at the query plan with EXPLAIN and maybe add an index.", "I would first ask what changed, such as data growth or a deploy. Then I run EXPLAIN ANALYZE to see whether it scans too many rows, add an index that matches the filter, refresh statistics if the estimates are off, check for locks, and measure before and after, because an index also slows writes."),
    ("react-state", "I put everything in Redux.", "Keep state in the component and lift it to the parent when it is shared.", "I keep state close to the component that uses it and lift it to the shared parent when siblings need it. I do not store values I can calculate while rendering. Server data goes in a query cache, and filters go in the URL so they can be shared, because that avoids keeping copies in sync."),
    ("security-injection", "It is a hacking attack on databases.", "User input is put into the SQL string. Prepared statements prevent it.", "It happens when input is concatenated into the query, so the database executes it as code. Parameterised queries prevent it because input is sent as data. As extra layers I validate input and use a database account with limited permissions."),
]

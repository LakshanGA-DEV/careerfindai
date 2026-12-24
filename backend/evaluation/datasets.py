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
    ("## Requirements\n- LangChain, vector databases and prompt engineering\n- FastAPI\n- Docker", {"llm", "rag", "fastapi", "docker"}, set()),
    ("## Requirements\n- Selenium, Postman and JMeter\n- Test automation in Java", {"e2e-testing", "api-testing", "testing", "java"}, set()),
    ("## Requirements\n- .NET Core and C#\n- Azure\n- SQL Server\n- Microservices", {"dotnet", "csharp", "azure", "sql", "microservices"}, set()),
    ("## About you\n- Ruby on Rails in production\n- Redis, Sidekiq\n- You go the extra mile and excel under pressure", {"rails", "ruby", "caching"}, set()),
    ("## Requirements\n- Node.js, Express and MongoDB\n- JWT authentication\n- AWS Lambda", {"nodejs", "mongodb", "auth", "aws"}, set()),
    ("## Requirements\n- Design scalable, fault-tolerant systems\n- Database schema design and query tuning\n- Mentoring", {"system-design", "distributed-systems", "db-optimisation"}, set()),
    ("## Requirements\n- Experience with R or Python\n- A/B testing\n- Clear communication with stakeholders", {"r", "python", "statistics"}, set()),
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

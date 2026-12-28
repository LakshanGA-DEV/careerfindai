"""Skill catalogue: identities, aliases, prerequisites and one official learning resource each.

Alias syntax
    "text"     matched case-insensitively on word boundaries
    "=Text"    matched case-sensitively (for names that are also English words: Go, Swift, Excel)
    "re:..."   a raw regular expression

`stage` places a skill in a learning path: 1 foundations, 2 core, 3 production, 4 advanced.
`hours` is a planning assumption: study time for a newcomer to reach a working (intermediate) level.
"""

from dataclasses import dataclass, field

# First words that are ordinary words, not names, and so get a small letter inside a sentence.
_ORDINARY = frozenset(
    "Agile Application Authentication Automated Behavioural Browser Caching Cloud Computer Data Database Deep Distributed Frontend Infrastructure Large Machine Maths Messaging "
    "Microservices Monitoring Natural Object-oriented Operating Real-time Retrieval Search Shell Site Spreadsheets Statistics System Web".split()
)


@dataclass(frozen=True)
class SkillDef:
    key: str
    name: str
    category: str
    stage: int
    hours: int
    resource: tuple[str, str, str]  # title, url, publisher
    aliases: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()
    implies: tuple[str, ...] = field(default=())

    @property
    def inline(self) -> str:
        """The name as it reads inside a sentence: "data structures", but "Docker"."""
        return self.name[0].lower() + self.name[1:] if self.name.split()[0] in _ORDINARY else self.name


def _s(key, name, category, stage, hours, resource, aliases=(), needs=(), implies=()):
    return SkillDef(key, name, category, stage, hours, resource, tuple(aliases), tuple(needs), tuple(implies))


SKILLS: list[SkillDef] = [
    # --- Languages
    _s("python", "Python", "language", 1, 40, ("The Python Tutorial", "https://docs.python.org/3/tutorial/", "Python Software Foundation"), ["python3"]),
    _s("java", "Java", "language", 1, 50, ("Learn Java", "https://dev.java/learn/", "Oracle"), ["re:(?i)\\bjava\\b(?!\\s*script)", "j2ee", "core java"]),
    _s("javascript", "JavaScript", "language", 1, 40, ("JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "MDN"), ["re:(?<![.\\w])(JS|js)\\b(?!\\w)", "es6", "ecmascript"], ["html-css"]),
    _s("typescript", "TypeScript", "language", 2, 18, ("TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/intro.html", "Microsoft"), [], ["javascript"], ["javascript"]),
    _s("go", "Go", "language", 1, 35, ("A Tour of Go", "https://go.dev/tour/", "Go project"), ["golang", "re:(?<![\\w-])Go(?![\\w-]|\\s+(?:to|live|beyond|above|the|and\\s+(?:get|make|build|see|do|find|try)|ahead|home|deep|back|on|out|for|big|further|from|through)\\b)"]),
    _s("rust", "Rust", "language", 1, 60, ("The Rust Programming Language", "https://doc.rust-lang.org/book/", "Rust project"), ["=Rust"]),
    _s("cpp", "C++", "language", 1, 60, ("C++ Reference", "https://en.cppreference.com/w/cpp", "cppreference.com"), ["re:(?i)(?<!\\w)c\\+\\+", "cpp"]),
    _s("c", "C", "language", 1, 45, ("C Reference", "https://en.cppreference.com/w/c", "cppreference.com"), ["re:\\bC(?=\\s*/\\s*C\\+\\+)|\\bC(?=,\\s*(?:C\\+\\+|Java|Python|Go|Rust))|\\bC programming\\b"]),
    _s("csharp", "C#", "language", 1, 45, ("C# documentation", "https://learn.microsoft.com/en-us/dotnet/csharp/", "Microsoft"), ["re:(?i)(?<!\\w)c#", "c sharp"]),
    _s("kotlin", "Kotlin", "language", 2, 25, ("Kotlin docs", "https://kotlinlang.org/docs/home.html", "JetBrains"), []),
    _s("swift", "Swift", "language", 1, 40, ("The Swift Programming Language", "https://docs.swift.org/swift-book/documentation/the-swift-programming-language/", "Apple"), ["=Swift"]),
    _s("ruby", "Ruby", "language", 1, 35, ("Ruby documentation", "https://www.ruby-lang.org/en/documentation/", "Ruby community"), ["=Ruby"]),
    _s("php", "PHP", "language", 1, 35, ("PHP Manual", "https://www.php.net/manual/en/", "PHP project"), []),
    _s("scala", "Scala", "language", 2, 45, ("Scala documentation", "https://docs.scala-lang.org/", "Scala Center"), [], ["oop"]),
    _s("r", "R", "language", 1, 35, ("An Introduction to R", "https://cran.r-project.org/doc/manuals/r-release/R-intro.html", "R Core Team"), ["re:(?:Python|SQL|SAS|MATLAB|Julia|Stata)\\s*(?:,|/|or|and|,\\s*or|,\\s*and)\\s*R\\b(?!&)|(?<![\\w&])R\\s*(?:,|/|or|and)\\s*(?:Python|SQL|SAS|MATLAB|Julia)|\\bR programming\\b|\\bRStudio\\b"]),
    _s("bash", "Shell scripting", "language", 1, 14, ("Bash Reference Manual", "https://www.gnu.org/software/bash/manual/bash.html", "GNU"), ["bash", "shell script", "shell scripting", "shell scripts", "unix shell"], ["linux"]),
    # --- Fundamentals
    _s("dsa", "Data structures and algorithms", "fundamentals", 1, 70, ("Introduction to Algorithms", "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/", "MIT OpenCourseWare"), ["re:(?i)(?<!semantic )(?<!semantic)\\bdata structures\\b", "algorithms", "algorithm design", "dsa"]),
    _s("oop", "Object-oriented design", "fundamentals", 1, 18, ("Classes", "https://docs.python.org/3/tutorial/classes.html", "Python Software Foundation"), ["re:(?i)\\bobject[- ]oriented\\b(?!\\s+(?:(?:programming|scripting|coding)\\s+)?languages?\\b)", "oop", "oops", "design patterns", "solid principles", "low level design", "low-level design"]),
    _s("operating-systems", "Operating systems", "fundamentals", 1, 30, ("Operating Systems: Three Easy Pieces", "https://pages.cs.wisc.edu/~remzi/OSTEP/", "University of Wisconsin-Madison"), ["operating system", "operating systems", "multithreading", "multi-threading", "multithreaded", "concurrency", "concurrent programming"]),
    _s("networking", "Computer networking", "fundamentals", 1, 22, ("What is a computer network?", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Howto/Web_mechanics/How_does_the_Internet_work", "MDN"), ["tcp/ip", "computer networks", "networking protocols", "network protocols", "load balancing", "load balancers", "tls", "re:(?<![\\w/])TCP\\b", "vpc", "vpcs", "network security", "re:\\bDNS\\b"]),
    _s("git", "Git", "tools", 1, 8, ("Pro Git", "https://git-scm.com/book/en/v2", "Git project"), ["re:(?i)\\bgit\\b(?!hub|lab)", "version control", "re:(?i)\\bgithub\\b(?! ?-?actions)"]),
    _s("linux", "Linux", "tools", 1, 18, ("Introduction to Linux", "https://tldp.org/LDP/intro-linux/html/intro-linux.html", "The Linux Documentation Project"), ["unix"]),
    # --- Web and frontend
    _s("html-css", "HTML and CSS", "frontend", 1, 24, ("Learn web development", "https://developer.mozilla.org/en-US/docs/Learn_web_development", "MDN"), ["html", "html5", "css", "css3", "sass", "scss"]),
    _s("react", "React", "frontend", 2, 32, ("Learn React", "https://react.dev/learn", "Meta Open Source"), ["react.js", "reactjs"], ["javascript"], ["javascript", "html-css"]),
    _s("nextjs", "Next.js", "frontend", 3, 18, ("Learn Next.js", "https://nextjs.org/learn", "Vercel"), ["next.js", "nextjs"], ["react"], ["react"]),
    _s("vue", "Vue.js", "frontend", 2, 26, ("Vue.js Guide", "https://vuejs.org/guide/introduction.html", "Vue project"), ["vue", "vuejs", "vue.js"], ["javascript"], ["javascript", "html-css"]),
    _s("angular", "Angular", "frontend", 2, 34, ("Angular documentation", "https://angular.dev/overview", "Google"), ["angularjs"], ["typescript"], ["typescript", "html-css"]),
    _s("state-management", "Frontend state management", "frontend", 3, 10, ("Redux Essentials", "https://redux.js.org/tutorials/essentials/part-1-overview-concepts", "Redux"), ["redux", "zustand", "mobx"], ["react"]),
    _s("tailwind", "Tailwind CSS", "frontend", 2, 6, ("Tailwind CSS docs", "https://tailwindcss.com/docs", "Tailwind Labs"), ["tailwindcss", "tailwind"], ["html-css"], ["html-css"]),
    _s("web-performance", "Web performance", "frontend", 4, 12, ("Learn Performance", "https://web.dev/learn/performance", "Google"), ["core web vitals", "frontend performance", "web performance"], ["javascript"]),
    _s("accessibility", "Web accessibility", "frontend", 3, 10, ("Accessibility fundamentals", "https://www.w3.org/WAI/fundamentals/", "W3C"), ["accessibility", "wcag", "a11y"], ["html-css"]),
    # --- Backend
    _s("rest-api", "REST APIs", "backend", 2, 14, ("An overview of HTTP", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview", "MDN"), ["restful", "rest api", "rest apis", "=REST", "api design", "web services", "building apis", "http apis", "api development", "designing apis", "developing apis", "building and maintaining apis", "api integrations", "backend apis", "scalable apis", "robust apis"], ["networking"]),
    _s("graphql", "GraphQL", "backend", 3, 12, ("Introduction to GraphQL", "https://graphql.org/learn/", "GraphQL Foundation"), [], ["rest-api"]),
    _s("grpc", "gRPC", "backend", 3, 10, ("Introduction to gRPC", "https://grpc.io/docs/what-is-grpc/introduction/", "CNCF"), ["protobuf", "protocol buffers"], ["rest-api"]),
    _s("websockets", "Real-time web", "backend", 3, 8, ("The WebSocket API", "https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API", "MDN"), ["websocket", "websockets", "webrtc", "socket.io", "server-sent events"], ["javascript", "networking"]),
    _s("salesforce", "Salesforce development", "backend", 2, 30, ("Apex Basics & Database", "https://trailhead.salesforce.com/content/learn/modules/apex_database", "Salesforce"), ["=Apex", "lightning web components", "=LWC", "salesforce development", "salesforce platform", "=SOQL"], ["oop", "sql"]),
    _s("nodejs", "Node.js", "backend", 2, 24, ("Introduction to Node.js", "https://nodejs.org/en/learn/getting-started/introduction-to-nodejs", "OpenJS Foundation"), ["node.js", "nodejs", "re:\\bNode\\b(?!s)", "express.js", "expressjs", "nestjs", "re:(?:Node(?:\\.js)?|React|Mongo\\w*|Socket\\.io|Angular)[^.\\n]{0,25}\\bExpress\\b|\\bExpress\\b\\s*(?:server|framework|,\\s*(?:React|Node|Mongo))"], ["javascript"], ["javascript"]),
    _s("fastapi", "FastAPI", "backend", 2, 14, ("FastAPI Tutorial", "https://fastapi.tiangolo.com/tutorial/", "FastAPI"), [], ["python", "rest-api"], ["python", "rest-api"]),
    _s("django", "Django", "backend", 2, 26, ("Django tutorial", "https://docs.djangoproject.com/en/stable/intro/tutorial01/", "Django Software Foundation"), [], ["python", "sql"], ["python", "sql"]),
    _s("flask", "Flask", "backend", 2, 10, ("Flask Quickstart", "https://flask.palletsprojects.com/en/stable/quickstart/", "Pallets"), ["=Flask"], ["python"], ["python"]),
    _s("spring", "Spring Boot", "backend", 2, 34, ("Developing Your First Spring Boot Application", "https://docs.spring.io/spring-boot/tutorial/first-application/index.html", "Broadcom"), ["=Spring", "springboot", "spring boot", "hibernate"], ["java", "rest-api"], ["java"]),
    _s("dotnet", ".NET", "backend", 2, 34, ("ASP.NET Core documentation", "https://learn.microsoft.com/en-us/aspnet/core/", "Microsoft"), ["re:(?i)(?<!\\w)\\.net\\b", "asp.net", "dotnet"], ["csharp"], ["csharp"]),
    _s("rails", "Ruby on Rails", "backend", 2, 30, ("Getting Started with Rails", "https://guides.rubyonrails.org/getting_started.html", "Rails"), ["=Rails", "ruby on rails"], ["ruby"], ["ruby"]),
    _s("auth", "Authentication and authorisation", "backend", 2, 10, ("Authentication Cheat Sheet", "https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html", "OWASP"), ["oauth", "oauth2", "saml", "sso", "iam", "openid connect", "oidc", "rbac", "=JWT"], ["rest-api"]),
    _s("message-queues", "Messaging and event streaming", "backend", 3, 14, ("Kafka introduction", "https://kafka.apache.org/intro", "Apache Software Foundation"), ["kafka", "rabbitmq", "sqs", "pub/sub", "message queue", "message queues", "event streaming", "event-driven", "kinesis", "flink", "pubsub", "nats", "activemq", "event driven"], ["rest-api"]),
    _s("caching", "Caching", "backend", 3, 8, ("Redis documentation", "https://redis.io/docs/latest/develop/get-started/", "Redis"), ["redis", "memcached", "caching"], ["rest-api"]),
    _s("microservices", "Microservices", "backend", 4, 18, ("Microservices", "https://martinfowler.com/articles/microservices.html", "Martin Fowler"), ["micro-services", "micro services", "microservice", "service-oriented architecture"], ["rest-api", "docker"]),
    _s("system-design", "System design", "backend", 4, 36, ("The System Design Primer", "https://github.com/donnemartin/system-design-primer", "Donne Martin"), ["system architecture", "scalable systems", "high level design", "high-level design", "software architecture", "architecting", "architectural"], ["rest-api", "sql"]),
    _s("distributed-systems", "Distributed systems", "backend", 4, 40, ("Distributed Systems lectures", "https://pdos.csail.mit.edu/6.824/", "MIT"), ["distributed system", "distributed computing", "highly available", "high availability", "fault tolerant", "fault-tolerant", "large-scale systems", "large scale systems"], ["system-design", "networking"]),
    # --- Databases
    _s("sql", "SQL", "database", 1, 22, ("The SQL Language", "https://www.postgresql.org/docs/current/tutorial-sql.html", "PostgreSQL"), ["sql", "relational database", "relational databases", "rdbms"]),
    _s("postgresql", "PostgreSQL", "database", 2, 14, ("PostgreSQL Tutorial", "https://www.postgresql.org/docs/current/tutorial.html", "PostgreSQL"), ["postgres"], ["sql"], ["sql"]),
    _s("mysql", "MySQL", "database", 2, 12, ("MySQL Tutorial", "https://dev.mysql.com/doc/refman/8.4/en/tutorial.html", "Oracle"), ["mariadb"], ["sql"], ["sql"]),
    _s("mongodb", "MongoDB", "database", 2, 12, ("MongoDB Manual", "https://www.mongodb.com/docs/manual/introduction/", "MongoDB"), ["mongo"], []),
    _s("nosql", "NoSQL databases", "database", 3, 10, ("What is NoSQL?", "https://www.mongodb.com/resources/basics/databases/nosql-explained", "MongoDB"), ["dynamodb", "cassandra", "no-sql", "hbase", "couchbase", "bigtable"], ["sql"]),
    _s("db-optimisation", "Database design and optimisation", "database", 3, 18, ("Performance Tips", "https://www.postgresql.org/docs/current/performance-tips.html", "PostgreSQL"), ["query optimization", "query optimisation", "query tuning", "database design", "data modeling", "data modelling", "schema design", "indexing", "database optimization"], ["sql"]),
    _s("elasticsearch", "Search engines", "database", 3, 12, ("Elasticsearch documentation", "https://www.elastic.co/docs/get-started", "Elastic"), ["elasticsearch", "elastic search", "opensearch", "solr", "lucene"], ["rest-api"]),
    # --- Cloud and delivery
    _s("docker", "Docker", "infrastructure", 3, 10, ("Docker: Get started", "https://docs.docker.com/get-started/", "Docker"), ["containerization", "containerisation", "containers", "dockerfile"], ["linux"]),
    _s("kubernetes", "Kubernetes", "infrastructure", 4, 28, ("Kubernetes Basics", "https://kubernetes.io/docs/tutorials/kubernetes-basics/", "CNCF"), ["k8s", "helm", "eks", "gke", "=AKS", "openshift", "container orchestration"], ["docker"], ["docker"]),
    _s("aws", "AWS", "cloud", 3, 30, ("AWS Skill Builder", "https://skillbuilder.aws/", "Amazon Web Services"), ["amazon web services", "ec2", "s3", "aws lambda", "cloudformation", "cloudwatch"], ["linux", "networking"], ["cloud"]),
    _s("gcp", "Google Cloud", "cloud", 3, 28, ("Google Cloud documentation", "https://cloud.google.com/docs", "Google"), ["google cloud platform", "gcp"], ["linux", "networking"], ["cloud"]),
    _s("azure", "Microsoft Azure", "cloud", 3, 28, ("Azure fundamentals", "https://learn.microsoft.com/en-us/training/paths/microsoft-azure-fundamentals-describe-cloud-concepts/", "Microsoft"), ["azure"], ["linux", "networking"], ["cloud"]),
    _s("cloud", "Cloud fundamentals", "cloud", 3, 14, ("What is cloud computing?", "https://aws.amazon.com/what-is-cloud-computing/", "Amazon Web Services"), ["cloud platform", "cloud platforms", "cloud infrastructure", "cloud services", "cloud computing", "public cloud", "cloud-native", "cloud native", "cloud environments", "cloud technologies", "cloud providers"], ["networking"]),
    _s("cicd", "CI/CD", "infrastructure", 3, 10, ("Understanding GitHub Actions", "https://docs.github.com/en/actions/get-started/understand-github-actions", "GitHub"), ["ci/cd", "ci / cd", "ci-cd", "continuous integration", "continuous delivery", "continuous deployment", "jenkins", "github actions", "gitlab ci", "argocd"], ["git"]),
    _s("terraform", "Infrastructure as code", "infrastructure", 3, 16, ("Terraform tutorials", "https://developer.hashicorp.com/terraform/tutorials", "HashiCorp"), ["terraform", "infrastructure as code", "infrastructure-as-code", "iac", "pulumi", "ansible", "opentofu", "crossplane"], ["cloud"]),
    _s("observability", "Monitoring and observability", "infrastructure", 3, 14, ("What is OpenTelemetry?", "https://opentelemetry.io/docs/what-is-opentelemetry/", "CNCF"), ["observability", "prometheus", "grafana", "datadog", "opentelemetry", "splunk", "=ELK", "monitoring and alerting", "logging and monitoring", "monitoring and logging", "monitoring, logging", "logging, monitoring", "monitoring tools", "kibana", "new relic", "jaeger", "distributed tracing"], ["linux"]),
    _s("sre", "Site reliability practice", "infrastructure", 4, 20, ("Site Reliability Engineering", "https://sre.google/sre-book/table-of-contents/", "Google"), ["site reliability", "sre", "incident response", "incident management", "slos", "=SLO", "on-call", "root cause analysis"], ["observability"]),
    _s("security", "Application security", "security", 3, 24, ("OWASP Top Ten", "https://owasp.org/www-project-top-ten/", "OWASP"), ["application security", "owasp", "appsec", "secure coding", "threat modeling", "threat modelling", "vulnerability management", "penetration testing", "devsecops", "=SAST", "=DAST", "=SIEM", "threat detection", "vulnerability assessment", "security testing"], ["networking"]),
    # --- Quality
    _s("testing", "Automated testing", "quality", 2, 12, ("Get started with pytest", "https://docs.pytest.org/en/stable/getting-started.html", "pytest"), ["quality assurance", "test plans", "test strategies", "test cases", "test strategy", "unit testing", "unit tests", "integration testing", "integration tests", "test automation", "automated testing", "automated tests", "tdd", "test driven development", "test-driven development", "junit", "pytest", "=Jest"], ["git"]),
    _s("e2e-testing", "Browser and end-to-end testing", "quality", 3, 14, ("Playwright documentation", "https://playwright.dev/docs/intro", "Microsoft"), ["selenium", "=Cypress", "=Playwright", "appium", "end-to-end testing", "e2e testing"], ["testing"]),
    _s("api-testing", "API testing", "quality", 2, 8, ("Test your API with scripts", "https://learning.postman.com/docs/tests-and-scripts/write-scripts/test-scripts/", "Postman"), ["=Postman", "api testing", "rest assured", "api automation"], ["rest-api"]),
    # --- Data
    _s("excel", "Spreadsheets", "data", 1, 10, ("Excel help and learning", "https://support.microsoft.com/en-us/excel", "Microsoft"), ["=Excel", "google sheets", "spreadsheets"]),
    _s("statistics", "Statistics", "data", 1, 36, ("Introduction to Probability and Statistics", "https://ocw.mit.edu/courses/18-05-introduction-to-probability-and-statistics-spring-2022/", "MIT OpenCourseWare"), ["statistical", "statistics", "hypothesis testing", "a/b testing", "ab testing", "a/b tests", "a/b test", "experimentation", "experiment design", "causal inference"]),
    _s("pandas", "Pandas and NumPy", "data", 2, 14, ("10 minutes to pandas", "https://pandas.pydata.org/docs/user_guide/10min.html", "pandas"), ["pandas", "numpy"], ["python"], ["python"]),
    _s("data-viz", "Data visualisation", "data", 2, 14, ("Matplotlib quick start", "https://matplotlib.org/stable/users/explain/quick_start.html", "Matplotlib"), ["data visualization", "data visualisation", "tableau", "power bi", "powerbi", "=Looker", "matplotlib", "dashboards", "dashboarding"], ["statistics"]),
    _s("etl", "Data pipelines", "data", 3, 20, ("Airflow fundamentals", "https://airflow.apache.org/docs/apache-airflow/stable/tutorial/fundamentals.html", "Apache Software Foundation"), ["etl", "elt", "data pipelines", "data pipeline", "airflow", "dbt", "data ingestion"], ["sql", "python"]),
    _s("spark", "Apache Spark", "data", 3, 24, ("Spark Quick Start", "https://spark.apache.org/docs/latest/quick-start.html", "Apache Software Foundation"), ["=Spark", "pyspark", "apache spark", "hadoop", "databricks"], ["python", "sql"]),
    _s("data-warehouse", "Data warehousing", "data", 3, 16, ("Snowflake key concepts", "https://docs.snowflake.com/en/user-guide/intro-key-concepts", "Snowflake"), ["data warehouse", "data warehousing", "snowflake", "redshift", "bigquery", "data lake", "data lakes", "lakehouse", "dimensional modeling", "dimensional modelling", "trino", "clickhouse", "apache iceberg", "=Iceberg", "delta lake", "=Hive", "=OLAP"], ["sql"]),
    # --- Machine learning
    _s("ml-maths", "Maths for machine learning", "machine-learning", 1, 40, ("Mathematics for Machine Learning", "https://mml-book.github.io/", "Cambridge University Press"), ["linear algebra", "calculus", "probability theory", "mathematical modeling"]),
    _s("machine-learning", "Machine learning", "machine-learning", 2, 50, ("Machine Learning Crash Course", "https://developers.google.com/machine-learning/crash-course", "Google"), ["machine learning", "re:\\bML\\b", "scikit-learn", "sklearn", "xgboost", "predictive modeling", "predictive models", "supervised learning", "lightgbm", "feature engineering", "recommendation systems", "recommender systems"], ["python", "statistics", "pandas"]),
    _s("deep-learning", "Deep learning", "machine-learning", 3, 45, ("Dive into Deep Learning", "https://d2l.ai/", "D2L authors"), ["deep learning", "neural networks", "neural network"], ["machine-learning", "ml-maths"], ["machine-learning"]),
    _s("pytorch", "PyTorch", "machine-learning", 3, 22, ("PyTorch: Learn the Basics", "https://docs.pytorch.org/tutorials/beginner/basics/intro.html", "PyTorch Foundation"), [], ["deep-learning"], ["python", "deep-learning"]),
    _s("tensorflow", "TensorFlow", "machine-learning", 3, 22, ("TensorFlow tutorials", "https://www.tensorflow.org/tutorials", "Google"), ["keras"], ["deep-learning"], ["python", "deep-learning"]),
    _s("nlp", "Natural language processing", "machine-learning", 3, 28, ("Speech and Language Processing", "https://web.stanford.edu/~jurafsky/slp3/", "Stanford University"), ["natural language processing", "nlp", "text classification"], ["machine-learning"], ["machine-learning"]),
    _s("computer-vision", "Computer vision", "machine-learning", 3, 28, ("CS231n notes", "https://cs231n.github.io/", "Stanford University"), ["computer vision", "opencv", "image recognition", "object detection"], ["deep-learning"], ["machine-learning"]),
    _s("llm", "Large language models", "machine-learning", 4, 24, ("LLM Course", "https://huggingface.co/learn/llm-course/chapter1/1", "Hugging Face"), ["llm", "llms", "large language models", "large language model", "generative ai", "genai", "gen ai", "prompt engineering", "fine-tuning", "transformers", "hugging face", "huggingface"], ["machine-learning", "nlp"]),
    _s("ai-agents", "AI agents", "machine-learning", 4, 16, ("What is the Model Context Protocol?", "https://modelcontextprotocol.io/docs/getting-started/intro", "Model Context Protocol"), ["agentic", "=MCP", "model context protocol", "ai agents", "llm agents", "multi-agent", "langgraph", "langchain", "crewai", "autogen", "tool calling", "function calling"], ["llm", "python"], ["llm"]),
    _s("rag", "Retrieval and vector search", "machine-learning", 4, 14, ("Retrieval-Augmented Generation paper", "https://arxiv.org/abs/2005.11401", "arXiv"), ["=RAG", "retrieval augmented generation", "retrieval-augmented", "vector database", "vector databases", "embeddings", "pgvector", "vector search", "semantic search"], ["llm"]),
    _s("mlops", "MLOps", "machine-learning", 4, 24, ("MLflow documentation", "https://mlflow.org/docs/latest/", "MLflow"), ["ml ops", "mlflow", "kubeflow", "model deployment", "model serving", "sagemaker", "vertex ai", "ml infrastructure", "model monitoring", "feature store", "vllm", "model inference"], ["machine-learning", "docker"]),
    # --- Mobile
    _s("android", "Android development", "mobile", 2, 45, ("Android developer courses", "https://developer.android.com/courses", "Google"), ["android sdk", "android development", "jetpack compose", "android"], ["kotlin"], []),
    _s("ios", "iOS development", "mobile", 2, 45, ("SwiftUI tutorials", "https://developer.apple.com/tutorials/swiftui", "Apple"), ["ios", "swiftui", "uikit", "xcode"], ["swift"], []),
    _s("react-native", "React Native", "mobile", 3, 22, ("React Native: Introduction", "https://reactnative.dev/docs/getting-started", "Meta Open Source"), ["react-native"], ["react"], ["react"]),
    _s("flutter", "Flutter", "mobile", 2, 30, ("Flutter documentation", "https://docs.flutter.dev/get-started", "Google"), ["=Dart"], []),
    # --- Ways of working
    _s("agile", "Agile delivery", "ways-of-working", 1, 4, ("The Scrum Guide", "https://scrumguides.org/scrum-guide.html", "Scrum.org"), ["agile", "scrum", "kanban", "jira"]),
    _s("communication", "Behavioural interviewing", "ways-of-working", 1, 8, ("How to use the STAR method", "https://nationalcareers.service.gov.uk/careers-advice/interview-advice/the-star-method", "National Careers Service"), []),
]

SKILL_BY_KEY = {s.key: s for s in SKILLS}

# Neighbouring skills: knowing one gives a head start on the other, but does not replace it.
RELATED_GROUPS: list[set[str]] = [
    {"react", "vue", "angular"},
    {"postgresql", "mysql"},
    {"mongodb", "nosql"},
    {"aws", "gcp", "azure"},
    {"pytorch", "tensorflow"},
    {"fastapi", "django", "flask"},
    {"spring", "dotnet", "rails", "nodejs", "django", "fastapi"},
    {"java", "csharp", "kotlin", "scala"},
    {"c", "cpp", "rust", "go"},
    {"javascript", "python", "ruby", "php"},
    {"android", "ios", "flutter", "react-native"},
    {"data-warehouse", "sql"},
    {"nlp", "llm"},
]

LANGUAGE_KEYS = {s.key for s in SKILLS if s.category == "language"}
LEVELS = {0: "None", 1: "Beginner", 2: "Intermediate", 3: "Advanced", 4: "Expert"}


def _closure() -> dict[str, frozenset[str]]:
    result: dict[str, frozenset[str]] = {}

    def visit(key: str) -> frozenset[str]:
        if key not in result:
            found: set[str] = set()
            for child in SKILL_BY_KEY[key].implies:
                found |= {child} | visit(child)
            result[key] = frozenset(found)
        return result[key]

    for skill in SKILLS:
        visit(skill.key)
    return result


IMPLIED = _closure()

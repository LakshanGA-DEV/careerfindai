from alembic import context

import app.db.models  # noqa: F401  (registers every table)
from app.db.base import Base
from app.db.session import engine


def run_migrations() -> None:
    connectable = context.config.attributes.get("connection") or engine
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()


run_migrations()

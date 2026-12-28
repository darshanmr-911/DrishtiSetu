from alembic import context
from app.registry import engine, metadata

with engine().connect() as db:
    context.configure(connection=db, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()

from alembic import context
from lahl_api.db import Base, make_engine

target_metadata = Base.metadata


def run(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    from lahl_api.db import database_url

    context.configure(url=database_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
elif connection := context.config.attributes.get("connection"):
    run(connection)
else:
    engine = make_engine()
    try:
        with engine.connect() as connection:
            run(connection)
    finally:
        engine.dispose()

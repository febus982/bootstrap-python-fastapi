# Alembic

[Alembic](https://alembic.sqlalchemy.org/en/latest/) setup is super-easy but 
we implement some extra features on top of the default configuration:

* Support for both sync and async SQLAlchemy engines at the same time, provided by
  `run_migrations()` from `sqlalchemy_bind_manager.alembic`
* Support for fixtures management
* Grabs the database information from the `SQLAlchemyBindManager` configuration
  in the application, so we won't have duplicate configuration. The tables of each bind
  are listed in `BINDS_METADATA`, in `common.storage.SQLAlchemy`. A bind that is
  not in it has no tables.
* `alembic.ini` (not technically part of the python package) is setup to
  prepend migration files with the generation datetime for natural file ordering.

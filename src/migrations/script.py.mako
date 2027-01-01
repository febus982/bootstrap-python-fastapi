"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# revision identifiers, used by Alembic.
revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = ${repr(branch_labels)}
depends_on = ${repr(depends_on)}


def upgrade(engine_name: str) -> None:
    globals()[f"upgrade_{engine_name}"]()


def downgrade(engine_name: str) -> None:
    globals()[f"downgrade_{engine_name}"]()

<%
    # Set by run_migrations() in env.py, from the bind names of the manager
    db_names = config.get_main_option("databases")
    if not db_names:
        raise RuntimeError(
            "No bind names: env.py did not run. "
            "Set `revision_environment = true` in the Alembic configuration."
        )
%>

## generate an "upgrade_<xyz>() / downgrade_<xyz>()" function
## for each bind of the manager.

% for db_name in db_names.split(","):

def upgrade_${db_name}() -> None:
    ${context.get(f"{db_name}_upgrades", "pass")}


def downgrade_${db_name}() -> None:
    ${context.get(f"{db_name}_downgrades", "pass")}

% endfor

"""omejitve v bazi

Revision ID: 6166b9b40bba
Revises: 0c2afe72fba5
Create Date: 2026-12-29 21:21:33.037378

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6166b9b40bba'
down_revision = '0c2afe72fba5'
branch_labels = None
depends_on = None


# Omejitve CHECK (naloga 3.1). Alembic jih ne zazna sam, zato so napisane ročno.
# Ime, tabela, pogoj. Pogoji so enaki kot v app/models.
OMEJITVE = [
    ("ck_users_vloga", "users", "role IN ('student', 'admin')"),
    ("ck_users_dolzina_vzdevka", "users", "length(username) BETWEEN 3 AND 20"),
    ("ck_users_student_ima_fakulteto", "users", "role = 'admin' OR faculty_id IS NOT NULL"),
    ("ck_events_stanje", "events", "status IN ('open', 'closed', 'cancelled')"),
    ("ck_events_izid", "events", "result IS NULL OR result IN ('DA', 'NE')"),
    ("ck_events_zakljucen_ima_izid", "events", "status <> 'closed' OR result IS NOT NULL"),
    ("ck_events_razveljavljen_brez_izida", "events", "status <> 'cancelled' OR result IS NULL"),
    ("ck_predictions_odgovor", "predictions", "answer IN ('DA', 'NE')"),
    ("ck_predictions_zastavek", "predictions", "stake BETWEEN 50 AND 500 AND stake % 50 = 0"),
]


def upgrade():
    for ime, tabela, pogoj in OMEJITVE:
        op.create_check_constraint(op.f(ime), tabela, pogoj)


def downgrade():
    for ime, tabela, _ in reversed(OMEJITVE):
        op.drop_constraint(op.f(ime), tabela, type_="check")

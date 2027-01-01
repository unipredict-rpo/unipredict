"""Tabele v bazi, po diagramu iz dogovora ekipe.

Tabele spreminja samo član 5. Če potrebuješ novo polje, mu piši.
"""

from datetime import datetime, timezone

from app.database import db

# Dovoljene vrednosti polj
VLOGA_STUDENT = "student"
VLOGA_ADMIN = "admin"

STANJE_ODPRT = "open"
STANJE_ZAKLJUCEN = "closed"
STANJE_RAZVELJAVLJEN = "cancelled"

DA = "DA"
NE = "NE"


def zdaj():
    """Vrne trenutni čas v UTC."""
    return datetime.now(timezone.utc)


class Faculty(db.Model):
    """Fakulteta, ki jo študent izbere ob registraciji."""

    __tablename__ = "faculties"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    short_name = db.Column(db.String(20), unique=True, nullable=False)

    users = db.relationship("User", back_populates="faculty")


class Category(db.Model):
    """Kategorija dogodka, na primer Šport ali Vreme."""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)

    events = db.relationship("Event", back_populates="category")


class User(db.Model):
    """Študent ali administrator."""

    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint(f"role IN ('{VLOGA_STUDENT}', '{VLOGA_ADMIN}')", name="vloga"),
        db.CheckConstraint("length(username) BETWEEN 3 AND 20", name="dolzina_vzdevka"),
        # Študent mora imeti fakulteto, administrator je nima nujno.
        db.CheckConstraint(
            f"role = '{VLOGA_ADMIN}' OR faculty_id IS NOT NULL", name="student_ima_fakulteto"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=VLOGA_STUDENT)
    # Administrator nima fakultete, študent jo mora imeti (preveri registracija).
    faculty_id = db.Column(db.Integer, db.ForeignKey("faculties.id"))

    faculty = db.relationship("Faculty", back_populates="users")
    created_events = db.relationship("Event", back_populates="creator")
    predictions = db.relationship("Prediction", back_populates="user")

class Event(db.Model):
    """Vprašanje z odgovorom DA ali NE, ki ga ustvari administrator."""

    __tablename__ = "events"
    __table_args__ = (
        # Rok za napoved je najkasneje ob začetku dogodka, lahko tudi enak.
        db.CheckConstraint("deadline <= starts_at", name="rok_pred_zacetkom"),
        db.CheckConstraint(
            f"status IN ('{STANJE_ODPRT}', '{STANJE_ZAKLJUCEN}', '{STANJE_RAZVELJAVLJEN}')",
            name="stanje",
        ),
        db.CheckConstraint(f"result IS NULL OR result IN ('{DA}', '{NE}')", name="izid"),
        # Zaključen dogodek ima vedno izid, razveljavljen nikoli.
        db.CheckConstraint(
            f"status <> '{STANJE_ZAKLJUCEN}' OR result IS NOT NULL", name="zakljucen_ima_izid"
        ),
        db.CheckConstraint(
            f"status <> '{STANJE_RAZVELJAVLJEN}' OR result IS NULL", name="razveljavljen_brez_izida"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(255), nullable=False)
    criterion = db.Column(db.Text, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    deadline = db.Column(db.DateTime(timezone=True), nullable=False)
    # Čas dogodka, na primer začetek tekme
    starts_at = db.Column(db.DateTime(timezone=True), nullable=False)
    status = db.Column(db.String(20), nullable=False, default=STANJE_ODPRT)
    # DA ali NE, prazno, dokler izid ni vnesen
    result = db.Column(db.String(2))
    result_source = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=zdaj, server_default=db.func.now()
    )

    category = db.relationship("Category", back_populates="events")
    creator = db.relationship("User", back_populates="created_events")
    predictions = db.relationship("Prediction", back_populates="event")


class Prediction(db.Model):
    """Napoved študenta: odgovor DA ali NE in zastavljene točke."""

    __tablename__ = "predictions"
    __table_args__ = (
        # En študent ima pri enem dogodku samo eno napoved.
        db.UniqueConstraint("user_id", "event_id"),
        db.CheckConstraint(f"answer IN ('{DA}', '{NE}')", name="odgovor"),
        # Zastavek je od 50 do 500 TUM in deljiv s 50.
        db.CheckConstraint("stake BETWEEN 50 AND 500 AND stake % 50 = 0", name="zastavek"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False)
    answer = db.Column(db.String(2), nullable=False)
    stake = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=zdaj)

    user = db.relationship("User", back_populates="predictions")
    event = db.relationship("Event", back_populates="predictions")

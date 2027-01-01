"""Testni rezultati do povezave z API-jem."""

from app.models import VLOGA_STUDENT
from app.services.scoring import ZACETNE_TEDENSKE_TOCKE


DEMO_USERNAME = "drag1sa"
DEMO_FACULTY = "FERI"


def student_rankings(user, stats, period="week"):
    """Vrne vrstice lestvice in uvrstitev trenutnega študenta."""
    # dobicek tega in prejsnjega tedna v predogledu drugega tedna sezone
    students = [
        ("LukaK", "FERI", 750, -200),
        ("SaraNovak", "EPF", 600, 350),
        ("MajaH", "FF", 450, 100),
        ("NejcZ", "FOV", 350, 0),
        ("EvaMlakar", "FERI", 250, 150),
        ("JanP", "FS", 100, -250),
        ("NikaK", "PF", 0, 200),
        ("TineM", "EPF", -150, -100),
    ]
    # administrator samo pregleduje lestvico
    personal = None
    if not user.is_authenticated or user.role == VLOGA_STUDENT:
        username, faculty = DEMO_USERNAME, DEMO_FACULTY
        if user.is_authenticated:
            username = user.username
            faculty = user.user.faculty.short_name if user.user.faculty else "—"
        week = stats["week_profit"]
        personal = (username, faculty, week, stats["profit"] - week)
        students.append(personal)

    def profit_for_period(student):
        return student[2] + student[3] if period == "season" else student[2]

    weeks = 2 if period == "season" else 1
    rows = []
    own_row = None
    for position, student in enumerate(sorted(students, key=profit_for_period, reverse=True), 1):
        name, faculty, _, _ = student
        profit = profit_for_period(student)
        if not rows or rows[-1]["profit"] != profit:
            rank = position
        row = dict(rank=rank, username=name, faculty_short_name=faculty, points=weeks * ZACETNE_TEDENSKE_TOCKE + profit, profit=profit)
        rows.append(row)
        if student is personal:
            own_row = row
    return rows, own_row


def faculty_rankings(user):
    """Vrne vzorčni odgovor sezonske lestvice fakultet."""
    results = [
        (1, "EPF", "Ekonomsko-poslovna fakulteta", 20, 350),
        (2, "FERI", "Fakulteta za elektrotehniko, računalništvo in informatiko", 32, 287.5),
        (3, "FF", "Filozofska fakulteta", 15, 150),
        (3, "FOV", "Fakulteta za organizacijske vede", 12, 150),
        (5, "FS", "Fakulteta za strojništvo", 10, 0),
        (6, "PF", "Pravna fakulteta", 8, -62.5),
    ]
    own = None
    if not user.is_authenticated:
        own = DEMO_FACULTY
    elif user.role == VLOGA_STUDENT and user.user.faculty:
        own = user.user.faculty.short_name

    rows = [
        dict(rank=rank, faculty_short_name=short, faculty_name=name,
             active_students=count, average_profit=profit)
        for rank, short, name, count, profit in results
    ]
    return rows, next((row for row in rows if row["faculty_short_name"] == own), None)

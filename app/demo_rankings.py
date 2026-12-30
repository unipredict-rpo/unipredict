"""Testni rezultati do povezave z API-jem."""

from app.models import VLOGA_STUDENT
from app.services.scoring import ZACETNE_TEDENSKE_TOCKE


DEMO_USERNAME = "drag1sa"
DEMO_FACULTY = "FERI"


def student_rankings(user, period="week"):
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
    if not user.is_authenticated:
        personal = (DEMO_USERNAME, DEMO_FACULTY, 250, 500)
    elif user.role == VLOGA_STUDENT:
        faculty = user.user.faculty
        personal = (user.username, faculty.short_name if faculty else "—", 250, 500)
    if personal:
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

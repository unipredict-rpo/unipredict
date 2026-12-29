"""Testni tedenski rezultati do povezave z API-jem."""

from app.models import VLOGA_STUDENT


DEMO_USERNAME = "drag1sa"
DEMO_FACULTY = "FERI"


def student_rankings(user):
    """Vrne vrstice lestvice in uvrstitev trenutnega študenta."""
    students = [
        ("LukaK", "FERI", 750),
        ("SaraNovak", "EPF", 600),
        ("MajaH", "FF", 450),
        ("NejcZ", "FOV", 350),
        ("EvaMlakar", "FERI", 250),
        ("JanP", "FS", 100),
        ("NikaK", "PF", 0),
        ("TineM", "EPF", -150),
    ]
    # administrator samo pregleduje lestvico
    personal = None
    if not user.is_authenticated:
        personal = (DEMO_USERNAME, DEMO_FACULTY, 250)
    elif user.role == VLOGA_STUDENT:
        faculty = user.user.faculty
        personal = (user.username, faculty.short_name if faculty else "—", 250)
    if personal:
        students.append(personal)

    # v predogledu imata studenta z enakim dobickom isto mesto
    rows = []
    own_row = None
    for position, student in enumerate(sorted(students, key=lambda s: -s[2]), 1):
        name, faculty, profit = student
        if not rows or rows[-1]["profit"] != profit:
            rank = position
        row = dict(rank=rank, username=name, faculty_short_name=faculty, points=1000 + profit, profit=profit)
        rows.append(row)
        if student is personal:
            own_row = row
    return rows, own_row

# Pages: the HTML shown on each menu item
from html import escape

from db import TODAY

def table(db, sql, args=(), buttons=None):
    cur = db.execute(sql, args)
    heads = [d[0] for d in cur.description]
    rows = cur.fetchall()
    if not rows:
        return "<p>No records.</p>"
    out = "<div class='wrap'><table><tr>" + "".join(f"<th>{escape(h)}</th>" for h in heads)
    out += "<th>Action</th></tr>" if buttons else "</tr>"
    for r in rows:
        out += "<tr>" + "".join(f"<td>{escape('-' if v is None else str(v))}</td>" for v in r)
        if buttons:
            out += f"<td>{buttons(r)}</td>"
        out += "</tr>"
    return out + "</table></div>"


def select(db, name, label, sql):
    opts = "".join(f"<option value='{v}'>{escape(str(t))}</option>" for v, t in db.execute(sql))
    return f"<label>{label}<select name='{name}' required>{opts}</select></label>"


def field(name, label, kind="text"):
    extra = "min='1'" if kind == "number" else ""
    return f"<label>{label}<input name='{name}' type='{kind}' {extra} required></label>"


def form(action, body, button):
    return f"<form class='card' method='post' action='{action}'>{body}<button>{button}</button></form>"


def mini(action, key, value, button):
    return (f"<form method='post' action='{action}'>"
            f"<input type='hidden' name='{key}' value='{value}'><button>{button}</button></form>")


MEMBERS = "SELECT member_id, member_id || ' - ' || name FROM members ORDER BY member_id"
BOOKS = ("SELECT book_id, title || ' (available: ' || available_copies || ')' "
         "FROM v_book_availability ORDER BY title")


# ---------- Pages ----------
def home(db, q):
    stats = [
        ("Books (titles)", "SELECT COUNT(*) FROM books"),
        ("Members", "SELECT COUNT(*) FROM members"),
        ("Books issued now", "SELECT COUNT(*) FROM issues WHERE return_date IS NULL"),
        ("Overdue", f"SELECT COUNT(*) FROM issues WHERE return_date IS NULL AND due_date < {TODAY}"),
        ("Unpaid fine (Rs)", "SELECT COALESCE(SUM(amount),0) FROM fines WHERE paid_date IS NULL"),
    ]
    cards = "".join(f"<div class='stat'><b>{db.execute(s).fetchone()[0]:g}</b>{n}</div>" for n, s in stats)
    return f"<div class='stats'>{cards}</div><h2>Book availability</h2>" + table(
        db, "SELECT * FROM v_book_availability ORDER BY book_id")


def books(db, q):
    body = (field("title", "Title") + field("isbn", "ISBN")
            + select(db, "author_id", "Author", "SELECT author_id, name FROM authors ORDER BY name")
            + select(db, "publisher_id", "Publisher", "SELECT publisher_id, name FROM publishers")
            + select(db, "category_id", "Category", "SELECT category_id, name FROM categories")
            + field("copies", "Copies", "number"))
    word = q.get("q", "")
    search = (f"<form class='card' method='get'><label>Search by title or author"
              f"<input name='q' value='{escape(word)}'></label><button>Search</button></form>")
    return search + table(db, """
        SELECT b.book_id, b.title, GROUP_CONCAT(a.name, ', ') AS authors,
               p.name AS publisher, c.name AS category, b.total_copies
        FROM books b
        JOIN publishers p USING (publisher_id) JOIN categories c USING (category_id)
        LEFT JOIN book_authors ba USING (book_id) LEFT JOIN authors a USING (author_id)
        GROUP BY b.book_id
        HAVING b.title LIKE ? OR authors LIKE ?""", (f"%{word}%",) * 2) + "<h2>Add book</h2>" + form(
        "/add_book", body, "Add book")


def members(db, q):
    body = (field("name", "Name") + field("email", "Email", "email")
            + "<label>Type<select name='type'><option>Student</option><option>Faculty</option></select></label>")

    def buttons(r):
        label = "Block" if r[4] == "Active" else "Unblock"
        return f"<a href='/members?id={r[0]}'>History</a>" + mini("/toggle", "member_id", r[0], label)

    out = table(db, "SELECT member_id, name, email, member_type, status FROM members", buttons=buttons)
    if q.get("id"):
        out += f"<h2>Borrowing history of member {escape(q['id'])}</h2>" + table(db, """
            SELECT i.issue_id, b.title, i.issue_date, i.due_date, i.return_date
            FROM issues i JOIN books b USING (book_id)
            WHERE i.member_id = ? ORDER BY i.issue_date""", (q["id"],))
    return out + "<h2>Add member</h2>" + form("/add_member", body, "Add member")


def issue(db, q):
    body = select(db, "book_id", "Book", BOOKS) + select(db, "member_id", "Member", MEMBERS)
    return (form("/issue", body, "Issue book") + "<h2>Books currently issued</h2>" + table(db, """
        SELECT i.issue_id, m.name AS member, b.title, i.issue_date, i.due_date
        FROM issues i JOIN members m USING (member_id) JOIN books b USING (book_id)
        WHERE i.return_date IS NULL ORDER BY i.due_date""",
        buttons=lambda r: mini("/return", "issue_id", r[0], "Return")))


def overdue(db, q):
    late = f"CAST(julianday({TODAY}) - julianday(i.due_date) AS INTEGER)"
    return table(db, f"""
        SELECT i.issue_id, m.name AS member, b.title, i.due_date,
               {late} AS days_late, {late} * 5 AS fine_till_today
        FROM issues i JOIN members m USING (member_id) JOIN books b USING (book_id)
        WHERE i.return_date IS NULL AND i.due_date < {TODAY} ORDER BY days_late DESC""")


def fines(db, q):
    return table(db, """
        SELECT f.fine_id, m.name AS member, b.title, f.amount, f.paid_date
        FROM fines f JOIN issues i USING (issue_id)
        JOIN members m USING (member_id) JOIN books b USING (book_id)
        ORDER BY f.fine_id""",
        buttons=lambda r: mini("/pay", "fine_id", r[0], "Mark paid") if r[4] is None else "Paid")


def reservations(db, q):
    body = select(db, "book_id", "Book", BOOKS) + select(db, "member_id", "Member", MEMBERS)
    return form("/reserve", body, "Reserve") + "<h2>Pending queue</h2>" + table(db, """
        SELECT r.reservation_id, b.title, m.name AS member, r.reservation_date
        FROM reservations r JOIN books b USING (book_id) JOIN members m USING (member_id)
        WHERE r.status = 'Pending' ORDER BY b.title, r.reservation_date, r.reservation_id""",
        buttons=lambda r: mini("/cancel", "reservation_id", r[0], "Cancel"))


def reports(db, q):
    return "<h2>Most borrowed books</h2>" + table(db, """
        SELECT b.title, COUNT(i.issue_id) AS times_issued
        FROM books b LEFT JOIN issues i USING (book_id)
        GROUP BY b.book_id ORDER BY times_issued DESC, b.title""") + "<h2>Category-wise utilization</h2>" + table(db, """
        SELECT c.name AS category, COUNT(i.issue_id) AS total_issues
        FROM categories c LEFT JOIN books b USING (category_id) LEFT JOIN issues i USING (book_id)
        GROUP BY c.category_id ORDER BY total_issues DESC, c.name""")


PAGES = {"/": ("Dashboard", home), "/books": ("Books", books), "/members": ("Members", members),
         "/issue": ("Issue / Return", issue), "/overdue": ("Overdue", overdue),
         "/fines": ("Fines", fines), "/reservations": ("Reservations", reservations),
         "/reports": ("Reports", reports)}

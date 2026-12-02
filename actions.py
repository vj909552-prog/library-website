# Actions: what happens when a button or form is submitted
from db import TODAY


def act(db, path, f):
    if path == "/issue":
        db.execute(f"INSERT INTO issues (book_id, member_id, issue_date, due_date) "
                   f"VALUES (?, ?, {TODAY}, date({TODAY}, '+14 days'))",
                   (int(f["book_id"]), int(f["member_id"])))
        return "/issue", "Book issued for 14 days"
    if path == "/return":
        n = int(f["issue_id"])
        cur = db.execute(f"UPDATE issues SET return_date = {TODAY} "
                         "WHERE issue_id = ? AND return_date IS NULL", (n,))
        if cur.rowcount == 0:
            raise ValueError("Already returned or invalid issue")
        fine = db.execute("SELECT amount FROM fines WHERE issue_id = ?", (n,)).fetchone()
        return "/issue", "Book returned. " + (f"Late fine: Rs {fine[0]:g}" if fine else "No fine")
    if path == "/pay":
        db.execute(f"UPDATE fines SET paid_date = {TODAY} WHERE fine_id = ? AND paid_date IS NULL",
                   (int(f["fine_id"]),))
        return "/fines", "Fine marked as paid"
    if path == "/reserve":
        pair = (int(f["book_id"]), int(f["member_id"]))
        if db.execute("SELECT available_copies FROM v_book_availability WHERE book_id = ?",
                      pair[:1]).fetchone()[0] > 0:
            raise ValueError("Copy is available, issue it directly")
        if db.execute("SELECT status FROM members WHERE member_id = ?", pair[1:]).fetchone()[0] == "Blocked":
            raise ValueError("Member is blocked")
        if db.execute("SELECT 1 FROM reservations WHERE book_id = ? AND member_id = ? AND status = 'Pending' "
                      "UNION SELECT 1 FROM issues WHERE book_id = ? AND member_id = ? AND return_date IS NULL",
                      pair * 2).fetchone():
            raise ValueError("Member already has or has reserved this book")
        db.execute(f"INSERT INTO reservations (book_id, member_id, reservation_date) VALUES (?, ?, {TODAY})", pair)
        return "/reservations", "Book reserved"
    if path == "/cancel":
        db.execute("UPDATE reservations SET status = 'Cancelled' WHERE reservation_id = ?",
                   (int(f["reservation_id"]),))
        return "/reservations", "Reservation cancelled"
    if path == "/toggle":
        db.execute("UPDATE members SET status = CASE status WHEN 'Active' THEN 'Blocked' ELSE 'Active' END "
                   "WHERE member_id = ?", (int(f["member_id"]),))
        return "/members", "Member status changed"
    if path == "/add_member":
        db.execute(f"INSERT INTO members (name, email, member_type, join_date) VALUES (?, ?, ?, {TODAY})",
                   (f["name"], f["email"], f["type"]))
        return "/members", "Member added"
    if path == "/add_book":
        copies = int(f["copies"])
        if copies < 1:
            raise ValueError("Copies must be at least 1")
        cur = db.execute("INSERT INTO books (isbn, title, publisher_id, category_id, total_copies) "
                         "VALUES (?, ?, ?, ?, ?)",
                         (f["isbn"], f["title"], int(f["publisher_id"]), int(f["category_id"]), copies))
        db.execute("INSERT INTO book_authors VALUES (?, ?)", (cur.lastrowid, int(f["author_id"])))
        return "/books", "Book added"
    raise ValueError("Unknown action")

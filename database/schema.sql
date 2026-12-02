CREATE TABLE publishers (publisher_id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, city TEXT);
CREATE TABLE categories (category_id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE authors (author_id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE books (
  book_id INTEGER PRIMARY KEY, isbn TEXT NOT NULL UNIQUE, title TEXT NOT NULL,
  publisher_id INTEGER NOT NULL REFERENCES publishers,
  category_id INTEGER NOT NULL REFERENCES categories,
  total_copies INTEGER NOT NULL CHECK (total_copies >= 0));
CREATE TABLE book_authors (
  book_id INTEGER REFERENCES books, author_id INTEGER REFERENCES authors,
  PRIMARY KEY (book_id, author_id));
CREATE TABLE members (
  member_id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
  member_type TEXT NOT NULL CHECK (member_type IN ('Student','Faculty')),
  join_date TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'Active' CHECK (status IN ('Active','Blocked')));
CREATE TABLE issues (
  issue_id INTEGER PRIMARY KEY,
  book_id INTEGER NOT NULL REFERENCES books,
  member_id INTEGER NOT NULL REFERENCES members,
  issue_date TEXT NOT NULL, due_date TEXT NOT NULL, return_date TEXT,
  CHECK (due_date >= issue_date),
  CHECK (return_date IS NULL OR return_date >= issue_date));
CREATE TABLE reservations (
  reservation_id INTEGER PRIMARY KEY,
  book_id INTEGER NOT NULL REFERENCES books,
  member_id INTEGER NOT NULL REFERENCES members,
  reservation_date TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending','Fulfilled','Cancelled')));
CREATE TABLE fines (
  fine_id INTEGER PRIMARY KEY,
  issue_id INTEGER NOT NULL UNIQUE REFERENCES issues,
  amount REAL NOT NULL CHECK (amount > 0), paid_date TEXT);

INSERT INTO publishers VALUES
(1,'Pearson','New Delhi'),(2,'McGraw Hill','Noida'),(3,'O''Reilly','Mumbai'),(4,'PHI Learning','Delhi');
INSERT INTO categories VALUES
(1,'Database'),(2,'Programming'),(3,'Networking'),(4,'Operating Systems');
INSERT INTO authors VALUES
(1,'Abraham Silberschatz'),(2,'Henry Korth'),(3,'S. Sudarshan'),(4,'Ramez Elmasri'),
(5,'Shamkant Navathe'),(6,'Brian Kernighan'),(7,'Dennis Ritchie'),(8,'Andrew Tanenbaum'),
(9,'Peter Galvin'),(10,'Mark Lutz');
INSERT INTO books VALUES
(101,'ISBN-DB-001','Database System Concepts',2,1,3),
(102,'ISBN-DB-002','Fundamentals of Database Systems',1,1,2),
(103,'ISBN-PR-001','The C Programming Language',4,2,4),
(104,'ISBN-PR-002','Learning Python',3,2,2),
(105,'ISBN-NW-001','Computer Networks',1,3,3),
(106,'ISBN-OS-001','Operating System Concepts',2,4,1),
(107,'ISBN-OS-002','Modern Operating Systems',1,4,2);
INSERT INTO book_authors VALUES
(101,1),(101,2),(101,3),(102,4),(102,5),(103,6),(103,7),(104,10),(105,8),(106,1),(106,9),(107,8);
INSERT INTO members VALUES
(1,'Aman Sharma','aman@example.com','Student','2025-08-01','Active'),
(2,'Priya Verma','priya@example.com','Student','2025-08-03','Active'),
(3,'Rahul Gupta','rahul@example.com','Student','2025-08-10','Active'),
(4,'Sneha Iyer','sneha@example.com','Student','2026-01-15','Active'),
(5,'Dr. Neha Singh','neha@example.com','Faculty','2024-07-01','Active'),
(6,'Karan Mehta','karan@example.com','Student','2026-01-20','Blocked');
INSERT INTO issues VALUES
(1,101,1,'2026-09-01','2026-09-15','2026-09-12'),
(2,103,2,'2026-09-05','2026-09-19','2026-09-25'),
(3,105,3,'2026-09-10','2026-09-24','2026-09-24'),
(4,101,4,'2026-10-01','2026-10-15','2026-10-20'),
(5,106,5,'2026-10-05','2026-10-19','2026-10-18'),
(6,102,1,'2026-11-01','2026-11-15',NULL),
(7,104,2,'2026-11-10','2026-11-24',NULL),
(8,106,3,'2026-11-20','2026-12-04',NULL),
(9,101,5,'2026-11-25','2026-12-09',NULL),
(10,103,1,'2026-11-28','2026-12-12',NULL);
INSERT INTO reservations (book_id,member_id,reservation_date,status) VALUES
(106,4,'2026-11-22','Pending'),(106,2,'2026-11-25','Pending'),(101,3,'2026-10-25','Cancelled');
INSERT INTO fines (issue_id,amount,paid_date) VALUES (2,30,'2026-09-25'),(4,25,NULL);

CREATE VIEW v_book_availability AS
SELECT b.book_id, b.title, b.total_copies,
       b.total_copies - COUNT(i.issue_id) AS available_copies
FROM books b LEFT JOIN issues i ON i.book_id = b.book_id AND i.return_date IS NULL
GROUP BY b.book_id;

CREATE TRIGGER trg_before_issue BEFORE INSERT ON issues WHEN NEW.return_date IS NULL
BEGIN
  SELECT RAISE(ABORT,'Member is blocked')
    WHERE (SELECT status FROM members WHERE member_id = NEW.member_id) = 'Blocked';
  SELECT RAISE(ABORT,'Member already has 3 books')
    WHERE (SELECT COUNT(*) FROM issues WHERE member_id = NEW.member_id AND return_date IS NULL) >= 3;
  SELECT RAISE(ABORT,'No copy available')
    WHERE (SELECT available_copies FROM v_book_availability WHERE book_id = NEW.book_id) <= 0;
END;

CREATE TRIGGER trg_after_issue AFTER INSERT ON issues
BEGIN
  UPDATE reservations SET status = 'Fulfilled'
  WHERE book_id = NEW.book_id AND member_id = NEW.member_id AND status = 'Pending';
END;

CREATE TRIGGER trg_after_return AFTER UPDATE ON issues
WHEN OLD.return_date IS NULL AND NEW.return_date > NEW.due_date
BEGIN
  INSERT INTO fines (issue_id, amount)
  VALUES (NEW.issue_id, CAST(julianday(NEW.return_date) - julianday(NEW.due_date) AS INTEGER) * 5);
END;

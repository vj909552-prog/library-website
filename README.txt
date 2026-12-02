Digital Library Management System - Website

Folder structure
  app.py                web server (run this file)
  pages.py              HTML of every page (Dashboard, Books, Members ...)
  actions.py            issue, return, reserve, pay fine, add book/member
  db.py                 database connection and first-time setup
  database/schema.sql   tables, sample data, view and triggers
  static/style.css      design (colours, layout)

How to run
  1. Install Python 3.8 or newer
  2. Open this folder in VS Code, open a terminal
  3. python app.py        (or: py app.py)
  4. Open http://localhost:5000 in the browser

To reset the data: stop the website, delete database/library.db, run again.

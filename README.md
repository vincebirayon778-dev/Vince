# Capstone Presentation Tracker

Assign presentation parts, track attendance (time in / time out), and see who works the most.
Stack: HTML + CSS + JavaScript (Chart.js) / Python Flask / MySQL.

## Setup
1. **Database** – open MySQL Workbench, open `schema.sql`, run it (lightning icon). It creates `capstone_db`.
2. **Python** – in this folder:
   ```
   pip install -r requirements.txt
   ```
3. **Password** – in `app.py` set your MySQL password in `DB_CONFIG` (or set env vars `DB_USER`, `DB_PASSWORD`).
4. **Run**
   ```
   python app.py
   ```
   Open http://127.0.0.1:5000

## How to use
1. Click **Create leader account** and register the group leader.
2. Log in as leader → **Members** → add each member (name, assigned part, username, password).
3. Give members their username/password. They log in, press **Time in / Time out**, and update their part status.
4. Leader **Dashboard** shows the stat cards and bar charts; **Attendance** shows present/absent with time in/out per day.

Optional: put a campus photo at `static/img/hero.jpg` to show it on the home page.

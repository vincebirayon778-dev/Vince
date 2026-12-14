import os
from datetime import datetime, date
from functools import wraps

import mysql.connector
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, jsonify, g)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")

DB_CONFIG = dict(
    host=os.environ.get("DB_HOST", "localhost"),
    user=os.environ.get("DB_USER", "root"),
    password=os.environ.get("DB_PASSWORD", "Thekillereye@12"),      # <- your MySQL password
    database=os.environ.get("DB_NAME", "capstone_db"),
)


# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = mysql.connector.connect(**DB_CONFIG)
    return g.db


@app.teardown_appcontext
def close_db(_=None):
    db = g.pop("db", None)
    if db:
        db.close()


def query(sql, args=(), one=False):
    cur = get_db().cursor(dictionary=True)
    cur.execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    return (rows[0] if rows else None) if one else rows


def execute(sql, args=()):
    db = get_db()
    cur = db.cursor()
    cur.execute(sql, args)
    db.commit()
    last = cur.lastrowid
    cur.close()
    return last


# ---------------------------------------------------------------- helpers
def login_required(role=None):
    def deco(f):
        @wraps(f)
        def wrap(*a, **kw):
            if "uid" not in session:
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                return redirect(url_for("dashboard"))
            return f(*a, **kw)
        return wrap
    return deco


def fmt_duration(t_in, t_out):
    if not t_in or not t_out:
        return "-"
    secs = int((t_out - t_in).total_seconds())
    return f"{secs // 3600}h {secs % 3600 // 60}m"


@app.template_filter("clock")
def clock(dt):
    return dt.strftime("%I:%M %p") if dt else "-"


# ---------------------------------------------------------------- public
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = query("SELECT * FROM users WHERE username=%s",
                     (request.form["username"].strip(),), one=True)
        if user and check_password_hash(user["password_hash"], request.form["password"]):
            session.clear()
            session.update(uid=user["id"], role=user["role"], name=user["full_name"],
                           leader_id=user["leader_id"] or user["id"])
            return redirect(url_for("dashboard"))
        flash("Wrong username or password.", "error")
    return render_template("login.html")


@app.route("/register-leader", methods=["GET", "POST"])
def register_leader():
    """Create the leader account. The leader then creates the members' accounts."""
    if request.method == "POST":
        f = request.form
        if query("SELECT id FROM users WHERE username=%s", (f["username"].strip(),), one=True):
            flash("That username is already taken.", "error")
        elif len(f["password"]) < 6:
            flash("Password must be at least 6 characters.", "error")
        else:
            execute("INSERT INTO users (full_name, username, password_hash, role, group_name) "
                    "VALUES (%s,%s,%s,'leader',%s)",
                    (f["full_name"].strip(), f["username"].strip(),
                     generate_password_hash(f["password"]), f["group_name"].strip()))
            flash("Leader account created. You can log in now.", "ok")
            return redirect(url_for("login"))
    return render_template("register_leader.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required()
def dashboard():
    return redirect(url_for("leader_dashboard" if session["role"] == "leader" else "member_dashboard"))


# ---------------------------------------------------------------- leader
@app.route("/leader/dashboard")
@login_required("leader")
def leader_dashboard():
    return render_template("leader_dashboard.html", active="dashboard")


@app.route("/api/leader/stats")
@login_required("leader")
def api_stats():
    lid = session["uid"]
    members = query("""
        SELECT u.id, u.full_name,
          (SELECT COUNT(*) FROM tasks t WHERE t.member_id=u.id AND t.status='Done') AS done,
          (SELECT COUNT(*) FROM tasks t WHERE t.member_id=u.id) AS total,
          COALESCE((SELECT SUM(TIMESTAMPDIFF(SECOND, a.time_in, a.time_out))
                    FROM attendance a WHERE a.member_id=u.id AND a.time_out IS NOT NULL),0)/3600 AS hours
        FROM users u WHERE u.leader_id=%s ORDER BY u.full_name""", (lid,))
    present = query("""SELECT COUNT(*) AS c FROM attendance a JOIN users u ON u.id=a.member_id
                       WHERE u.leader_id=%s AND a.att_date=%s AND a.time_in IS NOT NULL""",
                    (lid, date.today()), one=True)["c"]
    total_tasks = sum(m["total"] for m in members)
    done_tasks = sum(m["done"] for m in members)
    return jsonify(
        total_members=len(members), present_today=present,
        total_tasks=total_tasks, done_tasks=done_tasks,
        names=[m["full_name"] for m in members],
        tasks_done=[int(m["done"]) for m in members],
        hours=[round(float(m["hours"]), 2) for m in members],
    )


@app.route("/leader/members", methods=["GET", "POST"])
@login_required("leader")
def leader_members():
    lid = session["uid"]
    if request.method == "POST":
        f = request.form
        username = f["username"].strip()
        if query("SELECT id FROM users WHERE username=%s", (username,), one=True):
            flash("That username is already taken.", "error")
        elif len(f["password"]) < 4:
            flash("Password must be at least 4 characters.", "error")
        else:
            mid = execute("INSERT INTO users (full_name, username, password_hash, role, leader_id) "
                          "VALUES (%s,%s,%s,'member',%s)",
                          (f["full_name"].strip(), username,
                           generate_password_hash(f["password"]), lid))
            if f.get("task", "").strip():
                execute("INSERT INTO tasks (leader_id, member_id, title) VALUES (%s,%s,%s)",
                        (lid, mid, f["task"].strip()))
            flash(f"Added {f['full_name']}. Give them the username and password you set.", "ok")
        return redirect(url_for("leader_members"))
    members = query("""
        SELECT u.id, u.full_name, u.username,
               (SELECT GROUP_CONCAT(t.title SEPARATOR ', ') FROM tasks t WHERE t.member_id=u.id) AS tasks
        FROM users u WHERE u.leader_id=%s ORDER BY u.full_name""", (lid,))
    return render_template("members.html", members=members, active="members")


def own_member(mid):
    return query("SELECT id FROM users WHERE id=%s AND leader_id=%s", (mid, session["uid"]), one=True)


@app.route("/leader/members/<int:mid>/password", methods=["POST"])
@login_required("leader")
def reset_password(mid):
    pw = request.form["password"]
    if own_member(mid) and len(pw) >= 4:
        execute("UPDATE users SET password_hash=%s WHERE id=%s", (generate_password_hash(pw), mid))
        flash("Password updated.", "ok")
    else:
        flash("Password must be at least 4 characters.", "error")
    return redirect(url_for("leader_members"))


@app.route("/leader/members/<int:mid>/delete", methods=["POST"])
@login_required("leader")
def delete_member(mid):
    if own_member(mid):
        execute("DELETE FROM users WHERE id=%s", (mid,))
        flash("Member removed.", "ok")
    return redirect(url_for("leader_members"))


@app.route("/leader/tasks", methods=["GET", "POST"])
@login_required("leader")
def leader_tasks():
    lid = session["uid"]
    if request.method == "POST":
        mid = int(request.form["member_id"])
        if own_member(mid) and request.form["title"].strip():
            execute("INSERT INTO tasks (leader_id, member_id, title) VALUES (%s,%s,%s)",
                    (lid, mid, request.form["title"].strip()))
            flash("Part assigned.", "ok")
        return redirect(url_for("leader_tasks"))
    members = query("SELECT id, full_name FROM users WHERE leader_id=%s ORDER BY full_name", (lid,))
    tasks = query("""SELECT t.*, u.full_name FROM tasks t JOIN users u ON u.id=t.member_id
                     WHERE t.leader_id=%s ORDER BY t.status='Done', t.created_at DESC""", (lid,))
    return render_template("tasks.html", members=members, tasks=tasks, active="tasks")


@app.route("/tasks/<int:tid>/status", methods=["POST"])
@login_required()
def task_status(tid):
    """Leader can update any of their group's tasks; a member only their own."""
    status = request.form["status"]
    if status not in ("Pending", "In Progress", "Done"):
        return redirect(url_for("dashboard"))
    col = "leader_id" if session["role"] == "leader" else "member_id"
    execute(f"UPDATE tasks SET status=%s, completed_at=IF(%s='Done', NOW(), NULL) "
            f"WHERE id=%s AND {col}=%s", (status, status, tid, session["uid"]))
    return redirect(request.referrer or url_for("dashboard"))


@app.route("/tasks/<int:tid>/delete", methods=["POST"])
@login_required("leader")
def task_delete(tid):
    execute("DELETE FROM tasks WHERE id=%s AND leader_id=%s", (tid, session["uid"]))
    return redirect(url_for("leader_tasks"))


@app.route("/leader/attendance")
@login_required("leader")
def leader_attendance():
    try:
        day = datetime.strptime(request.args.get("date", ""), "%Y-%m-%d").date()
    except ValueError:
        day = date.today()
    rows = query("""SELECT u.full_name, a.time_in, a.time_out
                    FROM users u LEFT JOIN attendance a ON a.member_id=u.id AND a.att_date=%s
                    WHERE u.leader_id=%s ORDER BY u.full_name""", (day, session["uid"]))
    for r in rows:
        r["status"] = ("Present" if r["time_in"] else "Absent")
        r["duration"] = fmt_duration(r["time_in"], r["time_out"])
    present = sum(1 for r in rows if r["time_in"])
    return render_template("attendance.html", rows=rows, day=day, present=present,
                           absent=len(rows) - present, active="attendance")


# ---------------------------------------------------------------- member
@app.route("/member/dashboard")
@login_required("member")
def member_dashboard():
    uid = session["uid"]
    today = query("SELECT * FROM attendance WHERE member_id=%s AND att_date=%s",
                  (uid, date.today()), one=True)
    history = query("SELECT * FROM attendance WHERE member_id=%s ORDER BY att_date DESC LIMIT 15", (uid,))
    for h in history:
        h["duration"] = fmt_duration(h["time_in"], h["time_out"])
    tasks = query("SELECT * FROM tasks WHERE member_id=%s ORDER BY status='Done', created_at DESC", (uid,))
    return render_template("member_dashboard.html", today=today, history=history,
                           tasks=tasks, active="dashboard")


@app.route("/member/timein", methods=["POST"])
@login_required("member")
def time_in():
    uid = session["uid"]
    if not query("SELECT id FROM attendance WHERE member_id=%s AND att_date=%s", (uid, date.today()), one=True):
        execute("INSERT INTO attendance (member_id, att_date, time_in) VALUES (%s,%s,NOW())",
                (uid, date.today()))
        flash("Time in recorded.", "ok")
    return redirect(url_for("member_dashboard"))


@app.route("/member/timeout", methods=["POST"])
@login_required("member")
def time_out():
    execute("UPDATE attendance SET time_out=NOW() WHERE member_id=%s AND att_date=%s "
            "AND time_in IS NOT NULL AND time_out IS NULL", (session["uid"], date.today()))
    flash("Time out recorded.", "ok")
    return redirect(url_for("member_dashboard"))


if __name__ == "__main__":
    app.run(debug=True)

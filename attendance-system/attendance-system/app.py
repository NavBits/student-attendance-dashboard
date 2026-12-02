import os
from functools import wraps
import mysql.connector
from flask import (Flask, g, request, session, redirect, url_for,
                   render_template, jsonify, flash)
from werkzeug.security import check_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-change-me")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

DB = dict(host=os.getenv("DB_HOST", "localhost"), user=os.getenv("DB_USER", "root"),
          password=os.getenv("DB_PASSWORD", ""), database=os.getenv("DB_NAME", "attendance_db"))


# ---------- database helpers ----------
def db():
    if "db" not in g:
        g.db = mysql.connector.connect(**DB)
    return g.db

def query(sql, args=(), one=False):
    cur = db().cursor(dictionary=True)
    cur.execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    return (rows[0] if rows else None) if one else rows

@app.teardown_appcontext
def close_db(_=None):
    conn = g.pop("db", None)
    if conn:
        conn.close()


# ---------- auth ----------
def login_required(role=None):
    def deco(f):
        @wraps(f)
        def wrapper(*a, **kw):
            api = request.path.startswith("/api/")
            if "uid" not in session:
                return (jsonify(error="Login required"), 401) if api else redirect(url_for("login"))
            if role and session["role"] != role:
                return (jsonify(error="Forbidden"), 403) if api else redirect(url_for("home"))
            return f(*a, **kw)
        return wrapper
    return deco

def teacher_owns(class_id):
    return query("SELECT id FROM classes WHERE id=%s AND teacher_id=%s",
                 (class_id, session["uid"]), one=True) is not None


@app.route("/")
def home():
    if "uid" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("dashboard" if session["role"] == "teacher" else "student_view"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = query("SELECT * FROM users WHERE email=%s", (request.form["email"].strip().lower(),), one=True)
        if user and check_password_hash(user["password_hash"], request.form["password"]):
            session.clear()
            session.update(uid=user["id"], role=user["role"], name=user["name"])
            return redirect(url_for("home"))
        flash("Wrong email or password.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- pages ----------
@app.route("/teacher/mark")
@login_required("teacher")
def mark_page():
    classes = query("SELECT id, name FROM classes WHERE teacher_id=%s", (session["uid"],))
    return render_template("mark.html", classes=classes)

@app.route("/teacher/dashboard")
@login_required("teacher")
def dashboard():
    classes = query("SELECT id, name FROM classes WHERE teacher_id=%s", (session["uid"],))
    return render_template("dashboard.html", classes=classes)

@app.route("/student")
@login_required("student")
def student_view():
    return render_template("student.html")


# ---------- REST API ----------
@app.get("/api/classes/<int:cid>/students")
@login_required("teacher")
def api_students(cid):
    if not teacher_owns(cid):
        return jsonify(error="Not your class"), 403
    day = request.args.get("date")
    rows = query("""SELECT s.id, s.roll_no, u.name, a.status
                    FROM students s JOIN users u ON u.id = s.user_id
                    LEFT JOIN attendance a ON a.student_id = s.id AND a.date = %s
                    WHERE s.class_id = %s ORDER BY s.roll_no""", (day, cid))
    return jsonify(rows)

@app.post("/api/attendance")
@login_required("teacher")
def api_mark():
    data = request.get_json(silent=True) or {}
    cid, day, records = data.get("class_id"), data.get("date"), data.get("records", [])
    if not (cid and day and records) or not teacher_owns(cid):
        return jsonify(error="Invalid request"), 400
    valid = {r["id"] for r in query("SELECT id FROM students WHERE class_id=%s", (cid,))}
    rows = [(r["student_id"], cid, day, r["status"]) for r in records
            if r.get("student_id") in valid and r.get("status") in ("present", "absent", "late")]
    cur = db().cursor()
    cur.executemany("""INSERT INTO attendance(student_id,class_id,date,status) VALUES(%s,%s,%s,%s)
                       ON DUPLICATE KEY UPDATE status = VALUES(status)""", rows)
    db().commit()
    return jsonify(saved=len(rows))

@app.get("/api/analytics/class/<int:cid>")
@login_required("teacher")
def api_class_analytics(cid):
    if not teacher_owns(cid):
        return jsonify(error="Not your class"), 403
    students = query("""SELECT s.id, s.roll_no, u.name,
                               COALESCE(SUM(a.status IN ('present','late')),0) AS attended,
                               COUNT(a.id) AS total
                        FROM students s JOIN users u ON u.id = s.user_id
                        LEFT JOIN attendance a ON a.student_id = s.id
                        WHERE s.class_id = %s GROUP BY s.id, s.roll_no, u.name
                        ORDER BY s.roll_no""", (cid,))
    for s in students:
        s["attended"], s["total"] = int(s["attended"]), int(s["total"])
        s["pct"] = round(100 * s["attended"] / s["total"], 1) if s["total"] else 0
    monthly = query("""SELECT DATE_FORMAT(date,'%%Y-%%m') AS month,
                              ROUND(100*SUM(status IN ('present','late'))/COUNT(*),1) AS pct
                       FROM attendance WHERE class_id=%s GROUP BY month ORDER BY month""", (cid,))
    avg = round(sum(s["pct"] for s in students) / len(students), 1) if students else 0
    return jsonify(students=students, monthly=[{"month": m["month"], "pct": float(m["pct"])} for m in monthly],
                   class_avg=avg, at_risk=sum(1 for s in students if s["pct"] < 75))

@app.get("/api/analytics/me")
@login_required("student")
def api_me():
    me = query("SELECT id FROM students WHERE user_id=%s", (session["uid"],), one=True)
    if not me:
        return jsonify(error="No student profile"), 404
    sid = me["id"]
    t = query("""SELECT COALESCE(SUM(status IN ('present','late')),0) AS attended, COUNT(*) AS total
                 FROM attendance WHERE student_id=%s""", (sid,), one=True)
    monthly = query("""SELECT DATE_FORMAT(date,'%%Y-%%m') AS month,
                              ROUND(100*SUM(status IN ('present','late'))/COUNT(*),1) AS pct
                       FROM attendance WHERE student_id=%s GROUP BY month ORDER BY month""", (sid,))
    recent = query("""SELECT DATE_FORMAT(date,'%%d %%b %%Y') AS date, status FROM attendance
                      WHERE student_id=%s ORDER BY date DESC LIMIT 10""", (sid,))
    total = int(t["total"])
    return jsonify(pct=round(100 * int(t["attended"]) / total, 1) if total else 0, total=total,
                   monthly=[{"month": m["month"], "pct": float(m["pct"])} for m in monthly], recent=recent)


if __name__ == "__main__":
    app.run(debug=True)

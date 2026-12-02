"""Creates tables and loads demo data. Run once: python seed.py"""
import os, random, datetime as dt
import mysql.connector
from werkzeug.security import generate_password_hash

conn = mysql.connector.connect(host=os.getenv("DB_HOST", "localhost"),
                               user=os.getenv("DB_USER", "root"),
                               password=os.getenv("DB_PASSWORD", ""))
cur = conn.cursor()
for stmt in open("schema.sql").read().split(";"):
    if stmt.strip():
        cur.execute(stmt)
cur.execute("USE attendance_db")

def add_user(name, email, pw, role):
    cur.execute("INSERT INTO users(name,email,password_hash,role) VALUES(%s,%s,%s,%s)",
                (name, email, generate_password_hash(pw), role))
    return cur.lastrowid

teacher = add_user("Ms. Rao", "teacher@demo.com", "teacher123", "teacher")
cur.execute("INSERT INTO classes(name,teacher_id) VALUES('Class 10-A',%s)", (teacher,))
class_id = cur.lastrowid

names = ["Aarav", "Diya", "Kabir", "Meera", "Rohan", "Sana", "Vikram", "Isha"]
sids = []
for i, n in enumerate(names, 1):
    uid = add_user(n, f"{n.lower()}@demo.com", "student123", "student")
    cur.execute("INSERT INTO students(user_id,class_id,roll_no) VALUES(%s,%s,%s)", (uid, class_id, f"{i:02d}"))
    sids.append((cur.lastrowid, random.uniform(0.6, 0.98)))   # each student has a different attendance habit

today = dt.date.today()
for d in range(120):
    day = today - dt.timedelta(days=d)
    if day.weekday() >= 5:
        continue
    for sid, p in sids:
        r = random.random()
        status = "present" if r < p else ("late" if r < p + 0.04 else "absent")
        cur.execute("INSERT IGNORE INTO attendance(student_id,class_id,date,status) VALUES(%s,%s,%s,%s)",
                    (sid, class_id, day, status))
conn.commit()
print("Done. Teacher: teacher@demo.com / teacher123   Student: aarav@demo.com / student123")

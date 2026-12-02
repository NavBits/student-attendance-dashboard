# Student Attendance & Dashboard System
Flask + MySQL + HTML/CSS. Teachers mark attendance and view class analytics; students see only their own record.

## Run
1. `pip install -r requirements.txt`
2. Set DB credentials: `export DB_USER=root DB_PASSWORD=yourpassword` (Windows: `set`)
3. `python seed.py`   (creates tables + demo data)
4. `python app.py`  → http://127.0.0.1:5000

Demo logins: `teacher@demo.com / teacher123`, `aarav@demo.com / student123`

## Structure
- `schema.sql` normalised schema (users, classes, students, attendance) with unique + composite indexes
- `app.py` routes, session auth, role guard, REST API (`/api/...`)
- `templates/`, `static/style.css` UI; Chart.js draws the charts

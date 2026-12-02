# Student Attendance & Dashboard System

A full-stack web application where teachers record daily attendance and view class-wise analytics, and students see their own attendance record. Built with **Python, Flask, MySQL, and HTML/CSS**.

## Features

- **Attendance marking:** teachers pick a class and date, mark each student present, late, or absent, and save in one click. Saving the same date again updates the earlier records.
- **Role-based access:** separate teacher and student views, protected by session-based login. Students can only see their own data, and teachers can only access their own classes.
- **Analytics dashboard:** class average, number of students below 75%, a monthly trend chart, and a per-student attendance chart.
- **Student view:** overall attendance percentage, monthly trend, and the last ten days of records.
- **REST API:** JSON endpoints for students, attendance, and analytics.
- **Normalised MySQL schema:** unique and composite indexes to keep reporting queries fast.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python, Flask |
| Database | MySQL |
| Frontend | HTML, CSS, JavaScript |
| Charts | Chart.js |
| Security | Werkzeug password hashing, Flask sessions |

## Screenshots

Add your screenshots to a `screenshots/` folder and update the file names below.

| Login | Teacher dashboard |
|-------|-------------------|
| ![Login](screenshots/login.png) | ![Dashboard](screenshots/dashboard.png) |

| Mark attendance | Student view |
|-----------------|--------------|
| ![Mark attendance](screenshots/mark.png) | ![Student](screenshots/student.png) |

## Project Structure

```
attendance-system/
├── app.py              # Flask app: routes, authentication, REST API
├── seed.py             # Creates tables and loads demo data
├── schema.sql          # Database schema
├── requirements.txt    # Python dependencies
├── static/
│   └── style.css       # Styles
└── templates/
    ├── base.html       # Shared layout
    ├── login.html
    ├── mark.html       # Teacher: mark attendance
    ├── dashboard.html  # Teacher: analytics
    └── student.html    # Student: personal view
```

## Database Schema

| Table | Purpose |
|-------|---------|
| `users` | Name, email, hashed password, and role (teacher or student) |
| `classes` | Class name and the teacher who owns it |
| `students` | Links a user to a class, with a roll number |
| `attendance` | One record per student per day, with status (present, late, absent) |

`attendance` has a unique key on `(student_id, date)` so each student has at most one record per day, and an index on `(class_id, date)` to speed up class reports and monthly trends.

## Getting Started

### Prerequisites

- Python 3.9 or newer
- MySQL Server, installed and running

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/student-attendance-dashboard.git
   cd student-attendance-dashboard
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set your MySQL credentials**

   Windows (PowerShell):
   ```powershell
   $env:DB_USER='root'
   $env:DB_PASSWORD='your_mysql_password'
   ```
   macOS / Linux:
   ```bash
   export DB_USER=root
   export DB_PASSWORD='your_mysql_password'
   ```

4. **Create the database and load demo data**
   ```bash
   python seed.py
   ```

5. **Run the app**
   ```bash
   python app.py
   ```
   Open http://127.0.0.1:5000 in your browser.

### Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Teacher | `teacher@demo.com` | `teacher123` |
| Student | `aarav@demo.com` | `student123` |

The other demo students (`diya`, `kabir`, `meera`, `rohan`, `sana`, `vikram`, `isha`) use `name@demo.com` with the password `student123`.

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_HOST` | `localhost` | MySQL host |
| `DB_USER` | `root` | MySQL user |
| `DB_PASSWORD` | *(empty)* | MySQL password |
| `DB_NAME` | `attendance_db` | Database name |
| `SECRET_KEY` | `dev-change-me` | Flask session key. Set a strong value in production. |

## API Reference

All endpoints require login. Teacher endpoints return `403` for students.

| Method | Endpoint | Role | Description |
|--------|----------|------|-------------|
| GET | `/api/classes/<id>/students?date=YYYY-MM-DD` | Teacher | Students in a class with their status for that date |
| POST | `/api/attendance` | Teacher | Save attendance for a class and date |
| GET | `/api/analytics/class/<id>` | Teacher | Per-student percentages, monthly trend, class average |
| GET | `/api/analytics/me` | Student | The logged-in student's percentage, trend, and recent records |

Example request body for `POST /api/attendance`:
```json
{
  "class_id": 1,
  "date": "2026-12-03",
  "records": [
    { "student_id": 1, "status": "present" },
    { "student_id": 2, "status": "absent" }
  ]
}
```

## Notes

- A "late" student counts as attended in percentage calculations.
- The 75% at-risk threshold is set in the dashboard code and can be changed.
- Charts load Chart.js from a CDN, so the browser needs internet access.

## Future Improvements

- Admin page to add classes, students, and teachers
- CSV or PDF export of attendance reports
- Email alerts for students below the attendance threshold
- Leave request and approval workflow

## License

This project is available under the [MIT License](LICENSE).

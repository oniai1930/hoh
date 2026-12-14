from flask import Flask, render_template, request, redirect, url_for, flash, Response
import sqlite3, os, csv, io
from datetime import datetime, date

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
DB_PATH = os.environ.get("DATABASE_PATH", "attendance.db")
STAFF_PIN = os.environ.get("STAFF_PIN", "1234")

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_code TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                attend_date TEXT NOT NULL,
                status TEXT NOT NULL,
                checked_at TEXT NOT NULL,
                UNIQUE(student_id, attend_date),
                FOREIGN KEY(student_id) REFERENCES students(id)
            )
        """)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if request.form.get("pin") != STAFF_PIN:
            flash("รหัสสตาฟไม่ถูกต้อง", "error")
            return redirect(url_for("index"))
        code = request.form.get("student_code", "").strip()
        status = request.form.get("status", "มา")
        today = date.today().isoformat()
        with db() as con:
            student = con.execute("SELECT * FROM students WHERE student_code=?", (code,)).fetchone()
            if not student:
                flash("ไม่พบรหัสนักเรียนนี้ กรุณาเพิ่มรายชื่อก่อน", "error")
            else:
                con.execute("""
                    INSERT INTO attendance(student_id, attend_date, status, checked_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(student_id, attend_date)
                    DO UPDATE SET status=excluded.status, checked_at=excluded.checked_at
                """, (student["id"], today, status, datetime.now().strftime("%H:%M:%S")))
                flash(f"บันทึกสถานะของ {student['full_name']} แล้ว", "success")
        return redirect(url_for("index"))

    q = request.args.get("q", "").strip()
    today = date.today().isoformat()
    with db() as con:
        students = con.execute("""
            SELECT s.*, a.status, a.checked_at
            FROM students s
            LEFT JOIN attendance a ON a.student_id=s.id AND a.attend_date=?
            WHERE s.full_name LIKE ? OR s.student_code LIKE ?
            ORDER BY s.full_name
        """, (today, f"%{q}%", f"%{q}%")).fetchall()
        total = con.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        counts = {r["status"]: r["n"] for r in con.execute(
            "SELECT status, COUNT(*) n FROM attendance WHERE attend_date=? GROUP BY status", (today,)
        ).fetchall()}
    present = counts.get("มา", 0)
    late = counts.get("มาสาย", 0)
    absent = max(total - present - late, 0)
    return render_template("index.html", students=students, q=q, total=total,
                           present=present, late=late, absent=absent,
                           today=date.today().strftime("%d/%m/%Y"))

@app.route("/students", methods=["GET", "POST"])
def manage_students():
    if request.method == "POST":
        code = request.form.get("student_code", "").strip()
        name = request.form.get("full_name", "").strip()
        pin = request.form.get("pin", "")
        if pin != STAFF_PIN:
            flash("รหัสสตาฟไม่ถูกต้อง", "error")
        elif not code or not name:
            flash("กรุณากรอกรหัสนักเรียนและชื่อ-นามสกุล", "error")
        else:
            try:
                with db() as con:
                    con.execute("INSERT INTO students(student_code, full_name) VALUES (?, ?)", (code, name))
                flash("เพิ่มรายชื่อนักเรียนแล้ว", "success")
            except sqlite3.IntegrityError:
                flash("รหัสนักเรียนนี้มีอยู่แล้ว", "error")
        return redirect(url_for("manage_students"))
    with db() as con:
        students = con.execute("SELECT * FROM students ORDER BY full_name").fetchall()
    return render_template("students.html", students=students)

@app.route("/students/<int:student_id>/delete", methods=["POST"])
def delete_student(student_id):
    if request.form.get("pin") != STAFF_PIN:
        flash("รหัสสตาฟไม่ถูกต้อง", "error")
    else:
        with db() as con:
            con.execute("DELETE FROM attendance WHERE student_id=?", (student_id,))
            con.execute("DELETE FROM students WHERE id=?", (student_id,))
        flash("ลบรายชื่อแล้ว", "success")
    return redirect(url_for("manage_students"))

@app.route("/history")
def history():
    with db() as con:
        rows = con.execute("""
            SELECT s.student_code, s.full_name, a.attend_date, a.status, a.checked_at
            FROM attendance a JOIN students s ON s.id=a.student_id
            ORDER BY a.attend_date DESC, a.checked_at DESC
            LIMIT 500
        """).fetchall()
    return render_template("history.html", rows=rows)

@app.route("/export.csv")
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["รหัสนักเรียน", "ชื่อ-นามสกุล", "วันที่", "สถานะ", "เวลาเช็กชื่อ"])
    with db() as con:
        rows = con.execute("""
            SELECT s.student_code, s.full_name, a.attend_date, a.status, a.checked_at
            FROM attendance a JOIN students s ON s.id=a.student_id
            ORDER BY a.attend_date DESC, s.full_name
        """).fetchall()
        for r in rows:
            writer.writerow(list(r))
    return Response("\ufeff" + output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=attendance.csv"})

init_db()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)

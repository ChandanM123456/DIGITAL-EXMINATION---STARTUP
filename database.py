"""
EduPortal — SQLite database layer
All tables, helpers, and seed data in one place.
"""
import sqlite3, hashlib, os
from datetime import datetime

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eduportal.db")

def _conn():
    c = sqlite3.connect(DB, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c

def _h(pw): return hashlib.sha256(pw.encode()).hexdigest()

# ─────────────────────────────────────────────────────────────
def init_db():
    c = _conn()
    c.executescript("""
    -- Institutes (colleges / tuitions / academies)
    CREATE TABLE IF NOT EXISTS institutes (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT UNIQUE NOT NULL,
        email       TEXT UNIQUE NOT NULL,
        phone       TEXT DEFAULT '',
        address     TEXT DEFAULT '',
        type        TEXT DEFAULT 'college',   -- college / tuition / academy
        password    TEXT NOT NULL,
        logo        BLOB,
        created_at  TEXT DEFAULT CURRENT_TIMESTAMP
    );

    -- Teachers (belong to one institute)
    CREATE TABLE IF NOT EXISTS teachers (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id INTEGER NOT NULL,
        name         TEXT NOT NULL,
        email        TEXT UNIQUE NOT NULL,
        phone        TEXT DEFAULT '',
        subject      TEXT DEFAULT '',
        classes      TEXT DEFAULT '',          -- JSON list e.g. ["10A","10B"]
        password     TEXT NOT NULL,
        approved     INTEGER DEFAULT 1,        -- institutes approve teachers
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(institute_id) REFERENCES institutes(id)
    );

    -- Students (belong to one institute, need approval)
    CREATE TABLE IF NOT EXISTS students (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id INTEGER NOT NULL,
        name         TEXT NOT NULL,
        email        TEXT UNIQUE NOT NULL,
        phone        TEXT DEFAULT '',
        class        TEXT DEFAULT '',          -- e.g. "10A"
        roll_no      TEXT DEFAULT '',
        password     TEXT NOT NULL,
        approved     INTEGER DEFAULT 0,        -- 0=pending, 1=approved, 2=rejected
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(institute_id) REFERENCES institutes(id)
    );

    -- Homework (teacher uploads, students of same class+subject see it)
    CREATE TABLE IF NOT EXISTS homework (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id INTEGER NOT NULL,
        teacher_id   INTEGER NOT NULL,
        subject      TEXT NOT NULL,
        class        TEXT NOT NULL,
        title        TEXT NOT NULL,
        description  TEXT DEFAULT '',
        file_data    BLOB,
        file_name    TEXT DEFAULT '',
        due_date     TEXT DEFAULT '',
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(teacher_id) REFERENCES teachers(id)
    );

    -- Exams
    CREATE TABLE IF NOT EXISTS exams (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id INTEGER NOT NULL,
        teacher_id   INTEGER NOT NULL,
        title        TEXT NOT NULL,
        subject      TEXT NOT NULL,
        class        TEXT NOT NULL,
        exam_date    TEXT DEFAULT '',
        exam_time    TEXT DEFAULT '',
        duration     INTEGER DEFAULT 30,
        rules        TEXT DEFAULT '',
        status       TEXT DEFAULT 'scheduled',
        launch_at    TEXT DEFAULT '',
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(teacher_id) REFERENCES teachers(id)
    );

    -- Circulars (institute-wide announcements with file)
    CREATE TABLE IF NOT EXISTS circulars (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id INTEGER NOT NULL,
        title        TEXT NOT NULL,
        body         TEXT DEFAULT '',
        file_data    BLOB,
        file_name    TEXT DEFAULT '',
        target       TEXT DEFAULT 'all',
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP
    );

    -- Violations log
    CREATE TABLE IF NOT EXISTS violations (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id      INTEGER NOT NULL,
        student_id   INTEGER NOT NULL,
        type         TEXT NOT NULL,
        detail       TEXT DEFAULT '',
        ts           TEXT DEFAULT CURRENT_TIMESTAMP
    );

    -- Exam questions
    CREATE TABLE IF NOT EXISTS questions (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id      INTEGER NOT NULL,
        question     TEXT NOT NULL,
        option_a     TEXT DEFAULT '',
        option_b     TEXT DEFAULT '',
        option_c     TEXT DEFAULT '',
        option_d     TEXT DEFAULT '',
        correct      TEXT DEFAULT '',
        marks        INTEGER DEFAULT 1,
        FOREIGN KEY(exam_id) REFERENCES exams(id)
    );

    -- Exam results
    CREATE TABLE IF NOT EXISTS results (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id         INTEGER NOT NULL,
        student_id      INTEGER NOT NULL,
        score           INTEGER DEFAULT 0,
        total           INTEGER DEFAULT 0,
        status          TEXT DEFAULT 'Pending',
        blockchain_hash TEXT DEFAULT '',
        face_warnings   INTEGER DEFAULT 0,
        submitted_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(exam_id, student_id),
        FOREIGN KEY(exam_id) REFERENCES exams(id),
        FOREIGN KEY(student_id) REFERENCES students(id)
    );

    -- Notices (institute broadcasts)
    CREATE TABLE IF NOT EXISTS notices (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        institute_id INTEGER NOT NULL,
        title        TEXT NOT NULL,
        body         TEXT DEFAULT '',
        target       TEXT DEFAULT 'all',   -- all / teachers / students
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    c.commit(); c.close()

# ── Institute ──────────────────────────────────────────────
def register_institute(name, email, phone, address, itype, password):
    c = _conn()
    try:
        c.execute("INSERT INTO institutes(name,email,phone,address,type,password) VALUES(?,?,?,?,?,?)",
                  (name, email, phone, address, itype, _h(password)))
        c.commit(); return True, "Institute registered!"
    except sqlite3.IntegrityError:
        return False, "Name or email already registered."
    finally: c.close()

def auth_institute(email, password):
    c = _conn()
    r = c.execute("SELECT * FROM institutes WHERE email=? AND password=?",
                  (email, _h(password))).fetchone()
    c.close(); return dict(r) if r else None

def get_institute(iid):
    c = _conn()
    r = c.execute("SELECT * FROM institutes WHERE id=?", (iid,)).fetchone()
    c.close(); return dict(r) if r else None

def all_institutes():
    c = _conn()
    rows = c.execute("SELECT * FROM institutes ORDER BY name").fetchall()
    c.close(); return [dict(r) for r in rows]

# ── Teacher ────────────────────────────────────────────────
def register_teacher(iid, name, email, phone, subject, classes, password):
    c = _conn()
    try:
        c.execute("INSERT INTO teachers(institute_id,name,email,phone,subject,classes,password) VALUES(?,?,?,?,?,?,?)",
                  (iid, name, email, phone, subject, classes, _h(password)))
        c.commit(); return True, "Teacher registered! Awaiting institute approval."
    except sqlite3.IntegrityError:
        return False, "Email already registered."
    finally: c.close()

def auth_teacher(email, password):
    c = _conn()
    r = c.execute("SELECT * FROM teachers WHERE email=? AND password=? AND approved=1",
                  (email, _h(password))).fetchone()
    c.close(); return dict(r) if r else None

def get_teacher(tid):
    c = _conn()
    r = c.execute("SELECT * FROM teachers WHERE id=?", (tid,)).fetchone()
    c.close(); return dict(r) if r else None

def institute_teachers(iid):
    c = _conn()
    rows = c.execute("SELECT * FROM teachers WHERE institute_id=? ORDER BY name", (iid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def approve_teacher(tid, status):
    c = _conn()
    c.execute("UPDATE teachers SET approved=? WHERE id=?", (status, tid))
    c.commit(); c.close()

# ── Student ────────────────────────────────────────────────
def register_student(iid, name, email, phone, cls, roll_no, password):
    c = _conn()
    try:
        c.execute("INSERT INTO students(institute_id,name,email,phone,class,roll_no,password) VALUES(?,?,?,?,?,?,?)",
                  (iid, name, email, phone, cls, roll_no, _h(password)))
        c.commit(); return True, "Registered! Waiting for institute approval."
    except sqlite3.IntegrityError:
        return False, "Email already registered."
    finally: c.close()

def auth_student(email, password):
    c = _conn()
    r = c.execute("SELECT * FROM students WHERE email=? AND password=? AND approved=1",
                  (email, _h(password))).fetchone()
    c.close(); return dict(r) if r else None

def get_student(sid):
    c = _conn()
    r = c.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    c.close(); return dict(r) if r else None

def institute_students(iid):
    c = _conn()
    rows = c.execute("SELECT * FROM students WHERE institute_id=? ORDER BY class,name", (iid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def approve_student(sid, status):
    c = _conn()
    c.execute("UPDATE students SET approved=? WHERE id=?", (status, sid))
    c.commit(); c.close()

# ── Homework ───────────────────────────────────────────────
def add_homework(iid, tid, subject, cls, title, desc, file_data, file_name, due_date):
    c = _conn()
    c.execute("INSERT INTO homework(institute_id,teacher_id,subject,class,title,description,file_data,file_name,due_date)"
              " VALUES(?,?,?,?,?,?,?,?,?)",
              (iid, tid, subject, cls, title, desc, file_data, file_name, due_date))
    c.commit(); c.close()

def get_homework(iid, cls=None, subject=None):
    c = _conn()
    q = "SELECT h.*,t.name teacher_name FROM homework h JOIN teachers t ON h.teacher_id=t.id WHERE h.institute_id=?"
    params = [iid]
    if cls:     q += " AND h.class=?";   params.append(cls)
    if subject: q += " AND h.subject=?"; params.append(subject)
    q += " ORDER BY h.created_at DESC"
    rows = c.execute(q, params).fetchall()
    c.close(); return [dict(r) for r in rows]

def teacher_homework(tid):
    c = _conn()
    rows = c.execute("SELECT * FROM homework WHERE teacher_id=? ORDER BY created_at DESC", (tid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def delete_homework(hid):
    c = _conn()
    c.execute("DELETE FROM homework WHERE id=?", (hid,))
    c.commit(); c.close()

# ── Exams ──────────────────────────────────────────────────
def create_exam(iid, tid, title, subject, cls, exam_date, exam_time, duration, rules, launch_at=""):
    status = "live" if launch_at else "scheduled"
    c = _conn()
    cur = c.execute(
        "INSERT INTO exams(institute_id,teacher_id,title,subject,class,exam_date,exam_time,duration,rules,launch_at,status)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (iid, tid, title, subject, cls, exam_date, exam_time, duration, rules, launch_at, status))
    eid = cur.lastrowid; c.commit(); c.close(); return eid

def add_question(eid, question, oa, ob, oc, od, correct, marks):
    c = _conn()
    c.execute("INSERT INTO questions(exam_id,question,option_a,option_b,option_c,option_d,correct,marks)"
              " VALUES(?,?,?,?,?,?,?,?)", (eid, question, oa, ob, oc, od, correct, marks))
    c.commit(); c.close()

def get_exams(iid, cls=None, subject=None):
    c = _conn()
    q = "SELECT e.*,t.name teacher_name FROM exams e JOIN teachers t ON e.teacher_id=t.id WHERE e.institute_id=?"
    params = [iid]
    if cls:     q += " AND e.class=?";   params.append(cls)
    if subject: q += " AND e.subject=?"; params.append(subject)
    q += " ORDER BY e.exam_date DESC"
    rows = c.execute(q, params).fetchall()
    c.close(); return [dict(r) for r in rows]

def teacher_exams(tid):
    c = _conn()
    rows = c.execute("SELECT * FROM exams WHERE teacher_id=? ORDER BY exam_date DESC", (tid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def get_exam(eid):
    c = _conn()
    r = c.execute("SELECT * FROM exams WHERE id=?", (eid,)).fetchone()
    c.close(); return dict(r) if r else None

def get_questions(eid):
    c = _conn()
    rows = c.execute("SELECT * FROM questions WHERE exam_id=?", (eid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def delete_exam(eid):
    c = _conn()
    c.execute("DELETE FROM questions WHERE exam_id=?", (eid,))
    c.execute("DELETE FROM exams WHERE id=?", (eid,))
    c.commit(); c.close()

# ── Results ────────────────────────────────────────────────
def save_result(eid, sid, score, total, bc_hash, face_warnings):
    pct = round(score/total*100) if total else 0
    status = "Pass" if pct >= 50 else "Fail"
    c = _conn()
    try:
        c.execute("INSERT INTO results(exam_id,student_id,score,total,status,blockchain_hash,face_warnings)"
                  " VALUES(?,?,?,?,?,?,?)", (eid, sid, score, total, status, bc_hash, face_warnings))
        c.commit()
    except sqlite3.IntegrityError:
        pass
    finally: c.close()

def already_attempted(eid, sid):
    c = _conn()
    r = c.execute("SELECT id FROM results WHERE exam_id=? AND student_id=?", (eid, sid)).fetchone()
    c.close(); return r["id"] if r else None

def student_results(sid):
    c = _conn()
    rows = c.execute("SELECT r.*,e.title exam_title,e.subject,e.class FROM results r"
                     " JOIN exams e ON r.exam_id=e.id WHERE r.student_id=? ORDER BY r.submitted_at DESC",
                     (sid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def exam_results(eid):
    c = _conn()
    rows = c.execute("SELECT r.*,s.name student_name,s.roll_no,s.class FROM results r"
                     " JOIN students s ON r.student_id=s.id WHERE r.exam_id=? ORDER BY r.score DESC",
                     (eid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def all_institute_results(iid):
    c = _conn()
    rows = c.execute("SELECT r.*,s.name student_name,s.class,e.title exam_title,e.subject"
                     " FROM results r JOIN students s ON r.student_id=s.id"
                     " JOIN exams e ON r.exam_id=e.id WHERE e.institute_id=?"
                     " ORDER BY r.submitted_at DESC", (iid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def update_result_score(rid, new_score, total):
    pct = round(new_score/total*100) if total else 0
    status = "Pass" if pct >= 50 else "Fail"
    c = _conn()
    c.execute("UPDATE results SET score=?,status=? WHERE id=?", (new_score, status, rid))
    c.commit(); c.close()

# ── Notices ────────────────────────────────────────────────
def add_notice(iid, title, body, target="all"):
    c = _conn()
    c.execute("INSERT INTO notices(institute_id,title,body,target) VALUES(?,?,?,?)",
              (iid, title, body, target))
    c.commit(); c.close()

def get_notices(iid, target=None):
    c = _conn()
    if target:
        rows = c.execute("SELECT * FROM notices WHERE institute_id=? AND (target=? OR target='all')"
                         " ORDER BY created_at DESC", (iid, target)).fetchall()
    else:
        rows = c.execute("SELECT * FROM notices WHERE institute_id=? ORDER BY created_at DESC",
                         (iid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

init_db()

def student_results(sid):
    c = _conn()
    rows = c.execute("SELECT r.*,e.title exam_title,e.subject,e.class FROM results r"
                     " JOIN exams e ON r.exam_id=e.id WHERE r.student_id=? ORDER BY r.submitted_at DESC",
                     (sid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def exam_results(eid):
    c = _conn()
    rows = c.execute("SELECT r.*,s.name student_name,s.roll_no,s.class FROM results r"
                     " JOIN students s ON r.student_id=s.id WHERE r.exam_id=? ORDER BY r.score DESC",
                     (eid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def all_institute_results(iid):
    c = _conn()
    rows = c.execute("SELECT r.*,s.name student_name,s.class,e.title exam_title,e.subject"
                     " FROM results r JOIN students s ON r.student_id=s.id"
                     " JOIN exams e ON r.exam_id=e.id WHERE e.institute_id=?"
                     " ORDER BY r.submitted_at DESC", (iid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def update_result_score(rid, new_score, total):
    pct = round(new_score/total*100) if total else 0
    status = "Pass" if pct >= 50 else "Fail"
    c = _conn()
    c.execute("UPDATE results SET score=?,status=? WHERE id=?", (new_score, status, rid))
    c.commit(); c.close()

# ── Violations ─────────────────────────────────────────────
def log_violation(eid, sid, vtype, detail=""):
    c = _conn()
    c.execute("INSERT INTO violations(exam_id,student_id,type,detail) VALUES(?,?,?,?)",
              (eid, sid, vtype, detail))
    c.commit(); c.close()

def get_violations(eid=None, iid=None):
    c = _conn()
    if eid:
        rows = c.execute("SELECT v.*,s.name student_name FROM violations v"
                         " JOIN students s ON v.student_id=s.id WHERE v.exam_id=?"
                         " ORDER BY v.ts DESC", (eid,)).fetchall()
    elif iid:
        rows = c.execute("SELECT v.*,s.name student_name,e.title exam_title FROM violations v"
                         " JOIN students s ON v.student_id=s.id"
                         " JOIN exams e ON v.exam_id=e.id WHERE e.institute_id=?"
                         " ORDER BY v.ts DESC", (iid,)).fetchall()
    else:
        rows = []
    c.close(); return [dict(r) for r in rows]

# ── Notices ────────────────────────────────────────────────
def add_notice(iid, title, body, target="all"):
    c = _conn()
    c.execute("INSERT INTO notices(institute_id,title,body,target) VALUES(?,?,?,?)",
              (iid, title, body, target))
    c.commit(); c.close()

def get_notices(iid, target=None):
    c = _conn()
    if target:
        rows = c.execute("SELECT * FROM notices WHERE institute_id=? AND (target=? OR target='all')"
                         " ORDER BY created_at DESC", (iid, target)).fetchall()
    else:
        rows = c.execute("SELECT * FROM notices WHERE institute_id=? ORDER BY created_at DESC",
                         (iid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

# ── Circulars ──────────────────────────────────────────────
def add_circular(iid, title, body, file_data, file_name, target="all"):
    c = _conn()
    c.execute("INSERT INTO circulars(institute_id,title,body,file_data,file_name,target) VALUES(?,?,?,?,?,?)",
              (iid, title, body, file_data, file_name, target))
    c.commit(); c.close()

def get_circulars(iid, target=None):
    c = _conn()
    if target:
        rows = c.execute("SELECT * FROM circulars WHERE institute_id=? AND (target=? OR target='all')"
                         " ORDER BY created_at DESC", (iid, target)).fetchall()
    else:
        rows = c.execute("SELECT * FROM circulars WHERE institute_id=? ORDER BY created_at DESC",
                         (iid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

# ── Exam scheduling ────────────────────────────────────────
def set_exam_launch(eid, launch_at):
    c = _conn()
    c.execute("UPDATE exams SET launch_at=?, status='live' WHERE id=?", (launch_at, eid))
    c.commit(); c.close()

def get_live_exams(iid, cls):
    """Return exams that are currently live (past launch time, not ended)."""
    from datetime import datetime
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    c = _conn()
    rows = c.execute(
        "SELECT e.*,t.name teacher_name FROM exams e JOIN teachers t ON e.teacher_id=t.id"
        " WHERE e.institute_id=? AND e.class=?"
        " AND e.launch_at!='' AND e.launch_at<=? AND e.status!='ended'"
        " ORDER BY e.launch_at DESC", (iid, cls, now)).fetchall()
    c.close(); return [dict(r) for r in rows]

init_db()

def get_circulars(iid, target=None):
    c = _conn()
    if target:
        rows = c.execute("SELECT * FROM circulars WHERE institute_id=? AND (target=? OR target='all')"
                         " ORDER BY created_at DESC", (iid, target)).fetchall()
    else:
        rows = c.execute("SELECT * FROM circulars WHERE institute_id=? ORDER BY created_at DESC",
                         (iid,)).fetchall()
    c.close(); return [dict(r) for r in rows]

# ── Exam scheduling ────────────────────────────────────────
def set_exam_launch(eid, launch_at):
    c = _conn()
    c.execute("UPDATE exams SET launch_at=?, status='live' WHERE id=?", (launch_at, eid))
    c.commit(); c.close()

def get_live_exams(iid, cls):
    from datetime import datetime
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    c = _conn()
    rows = c.execute(
        "SELECT e.*,t.name teacher_name FROM exams e JOIN teachers t ON e.teacher_id=t.id"
        " WHERE e.institute_id=? AND e.class=?"
        " AND e.launch_at!='' AND e.launch_at<=? AND e.status!='ended'"
        " ORDER BY e.launch_at DESC", (iid, cls, now)).fetchall()
    c.close(); return [dict(r) for r in rows]

# ── NEW: question type support (mcq / written / code) ─────
def add_question_v2(eid, qtype, question, oa, ob, oc, od, correct, marks):
    """qtype: 'mcq' | 'written' | 'code'"""
    c = _conn()
    c.execute("INSERT INTO questions(exam_id,question,option_a,option_b,option_c,option_d,correct,marks,qtype)"
              " VALUES(?,?,?,?,?,?,?,?,?)", (eid, question, oa, ob, oc, od, correct, marks, qtype))
    c.commit(); c.close()

# ── NEW: student written answers ──────────────────────────
def save_written_answer(result_id, question_id, answer_text):
    c = _conn()
    c.execute("INSERT OR REPLACE INTO written_answers(result_id,question_id,answer_text)"
              " VALUES(?,?,?)", (result_id, question_id, answer_text))
    c.commit(); c.close()

def get_written_answers(result_id):
    c = _conn()
    rows = c.execute(
        "SELECT wa.*,q.question,q.marks FROM written_answers wa"
        " JOIN questions q ON wa.question_id=q.id WHERE wa.result_id=?",
        (result_id,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def grade_written_answer(wid, marks_given, feedback):
    c = _conn()
    c.execute("UPDATE written_answers SET marks_given=?,feedback=?,graded=1 WHERE id=?",
              (marks_given, feedback, wid))
    c.commit(); c.close()

# ── NEW: homework submissions (student writes answer) ─────
def submit_homework(hw_id, student_id, answer_text):
    c = _conn()
    try:
        c.execute("INSERT INTO hw_submissions(homework_id,student_id,answer_text) VALUES(?,?,?)",
                  (hw_id, student_id, answer_text))
        c.commit(); return True
    except sqlite3.IntegrityError:
        c.execute("UPDATE hw_submissions SET answer_text=?,submitted_at=CURRENT_TIMESTAMP"
                  " WHERE homework_id=? AND student_id=?",
                  (answer_text, hw_id, student_id))
        c.commit(); return True
    finally: c.close()

def get_hw_submission(hw_id, student_id):
    c = _conn()
    r = c.execute("SELECT * FROM hw_submissions WHERE homework_id=? AND student_id=?",
                  (hw_id, student_id)).fetchone()
    c.close(); return dict(r) if r else None

def get_hw_submissions(hw_id):
    c = _conn()
    rows = c.execute(
        "SELECT hs.*,s.name student_name,s.roll_no FROM hw_submissions hs"
        " JOIN students s ON hs.student_id=s.id WHERE hs.homework_id=?"
        " ORDER BY hs.submitted_at DESC", (hw_id,)).fetchall()
    c.close(); return [dict(r) for r in rows]

def grade_hw_submission(sub_id, marks, feedback):
    c = _conn()
    c.execute("UPDATE hw_submissions SET marks=?,feedback=?,graded=1 WHERE id=?",
              (marks, feedback, sub_id))
    c.commit(); c.close()

# ── NEW: add missing columns if upgrading existing DB ─────
def _migrate():
    c = _conn()
    # Add qtype to questions if missing
    try: c.execute("ALTER TABLE questions ADD COLUMN qtype TEXT DEFAULT 'mcq'")
    except: pass
    # Create written_answers table
    c.execute("""CREATE TABLE IF NOT EXISTS written_answers(
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        result_id   INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        answer_text TEXT DEFAULT '',
        marks_given INTEGER DEFAULT 0,
        feedback    TEXT DEFAULT '',
        graded      INTEGER DEFAULT 0,
        UNIQUE(result_id, question_id)
    )""")
    # Create hw_submissions table
    c.execute("""CREATE TABLE IF NOT EXISTS hw_submissions(
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        homework_id  INTEGER NOT NULL,
        student_id   INTEGER NOT NULL,
        answer_text  TEXT DEFAULT '',
        marks        INTEGER DEFAULT 0,
        feedback     TEXT DEFAULT '',
        graded       INTEGER DEFAULT 0,
        submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(homework_id, student_id)
    )""")
    c.commit(); c.close()

_migrate()

# ── Exported connection helper (for app.py direct queries) ─
def get_db():
    """Return a raw SQLite connection for complex queries in app.py."""
    return _conn()

# ── Result lookup helpers ──────────────────────────────────
def get_result_by_exam_student(eid, sid):
    c = _conn()
    row = c.execute("SELECT * FROM results WHERE exam_id=? AND student_id=?",
                    (eid, sid)).fetchone()
    c.close()
    return dict(row) if row else None

def get_written_answers_for_result(result_id):
    c = _conn()
    rows = c.execute(
        "SELECT wa.*,q.question,q.marks,q.qtype FROM written_answers wa"
        " JOIN questions q ON wa.question_id=q.id WHERE wa.result_id=?",
        (result_id,)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def get_written_answers_for_exam(eid):
    c = _conn()
    rows = c.execute(
        "SELECT wa.*,q.question,q.marks,s.name student_name,r.id result_id"
        " FROM written_answers wa"
        " JOIN questions q ON wa.question_id=q.id"
        " JOIN results r ON wa.result_id=r.id"
        " JOIN students s ON r.student_id=s.id"
        " WHERE r.exam_id=? ORDER BY s.name,q.id", (eid,)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def get_homework_with_teacher(hid):
    c = _conn()
    row = c.execute(
        "SELECT h.*,t.name teacher_name FROM homework h"
        " JOIN teachers t ON h.teacher_id=t.id WHERE h.id=?", (hid,)).fetchone()
    c.close()
    return dict(row) if row else None

def get_circular_file(cid):
    c = _conn()
    row = c.execute("SELECT file_data,file_name FROM circulars WHERE id=?", (cid,)).fetchone()
    c.close()
    return dict(row) if row else None

def get_homework_file(hid):
    c = _conn()
    row = c.execute("SELECT file_data,file_name FROM homework WHERE id=?", (hid,)).fetchone()
    c.close()
    return dict(row) if row else None

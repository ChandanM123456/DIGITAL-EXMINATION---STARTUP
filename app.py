"""
EduPortal — College / Tuition / Academy Management System
3 Dashboards: Institute | Teacher | Student
No login bypass — proper auth with session
"""
import os, base64, json
from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash, jsonify, send_file)
from io import BytesIO
from database import *
from blockchain_ledger import ledger
from ai_grader import suggest_marks, bulk_suggest
import json as _json

app = Flask(__name__)
app.secret_key = "eduportal_secret_2024"

# ── Template filter ────────────────────────────────────────
@app.template_filter("b64")
def b64(data):
    if not data: return ""
    return base64.b64encode(data).decode()

# ── Helpers ────────────────────────────────────────────────
def inst_required(f):
    from functools import wraps
    @wraps(f)
    def w(*a,**k):
        if "institute_id" not in session:
            flash("Please login as institute.", "error")
            return redirect(url_for("auth", tab="institute"))
        return f(*a,**k)
    return w

def teacher_required(f):
    from functools import wraps
    @wraps(f)
    def w(*a,**k):
        if "teacher_id" not in session:
            flash("Please login as teacher.", "error")
            return redirect(url_for("auth", tab="teacher"))
        return f(*a,**k)
    return w

def student_required(f):
    from functools import wraps
    @wraps(f)
    def w(*a,**k):
        if "student_id" not in session:
            flash("Please login as student.", "error")
            return redirect(url_for("auth", tab="student"))
        return f(*a,**k)
    return w

# ── Root ───────────────────────────────────────────────────
@app.route("/")
def index():
    if "institute_id" in session: return redirect(url_for("inst_home"))
    if "teacher_id"   in session: return redirect(url_for("tr_home"))
    if "student_id"   in session: return redirect(url_for("st_home"))
    return redirect(url_for("auth"))

@app.route("/auth")
def auth():
    tab = request.args.get("tab","institute")
    return render_template("auth.html", tab=tab, institutes=all_institutes())

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth"))

# ══════════════════════════════════════════════════════════
# AUTH ROUTES
# ══════════════════════════════════════════════════════════

@app.route("/register/institute", methods=["POST"])
def reg_institute():
    ok, msg = register_institute(
        request.form["name"], request.form["email"],
        request.form.get("phone",""), request.form.get("address",""),
        request.form.get("type","college"), request.form["password"])
    flash(msg, "success" if ok else "error")
    return redirect(url_for("auth", tab="institute"))

@app.route("/login/institute", methods=["POST"])
def login_institute():
    inst = auth_institute(request.form["email"], request.form["password"])
    if inst:
        session["institute_id"] = inst["id"]
        return redirect(url_for("inst_home"))
    flash("Invalid credentials.", "error")
    return redirect(url_for("auth", tab="institute"))

@app.route("/register/teacher", methods=["POST"])
def reg_teacher():
    iid = request.form.get("institute_id", type=int)
    cls = request.form.get("classes","")
    ok, msg = register_teacher(iid, request.form["name"], request.form["email"],
                               request.form.get("phone",""), request.form.get("subject",""),
                               cls, request.form["password"])
    flash(msg, "success" if ok else "error")
    return redirect(url_for("auth", tab="teacher"))

@app.route("/login/teacher", methods=["POST"])
def login_teacher():
    t = auth_teacher(request.form["email"], request.form["password"])
    if t:
        session["teacher_id"]   = t["id"]
        session["institute_id_t"] = t["institute_id"]
        return redirect(url_for("tr_home"))
    flash("Invalid credentials or account not approved.", "error")
    return redirect(url_for("auth", tab="teacher"))

@app.route("/register/student", methods=["POST"])
def reg_student():
    iid = request.form.get("institute_id", type=int)
    ok, msg = register_student(iid, request.form["name"], request.form["email"],
                               request.form.get("phone",""), request.form.get("class",""),
                               request.form.get("roll_no",""), request.form["password"])
    flash(msg, "success" if ok else "error")
    return redirect(url_for("auth", tab="student"))

@app.route("/login/student", methods=["POST"])
def login_student():
    s = auth_student(request.form["email"], request.form["password"])
    if s:
        session["student_id"]     = s["id"]
        session["institute_id_s"] = s["institute_id"]
        return redirect(url_for("st_home"))
    flash("Invalid credentials or account pending approval.", "error")
    return redirect(url_for("auth", tab="student"))

# ══════════════════════════════════════════════════════════
# INSTITUTE ROUTES
# ══════════════════════════════════════════════════════════

def _inst():
    return get_institute(session["institute_id"])

def _inst_pending():
    iid = session["institute_id"]
    students = institute_students(iid)
    teachers = institute_teachers(iid)
    return (sum(1 for s in students if s["approved"]==0),
            sum(1 for t in teachers if not t["approved"]))

@app.route("/institute/dashboard")
@inst_required
def inst_home():
    iid = session["institute_id"]
    inst = _inst()
    students = institute_students(iid)
    teachers = institute_teachers(iid)
    exams    = get_exams(iid)
    hw_count = len(get_homework(iid))
    pending_s = [s for s in students if s["approved"]==0]
    ps, pt = _inst_pending()
    return render_template("institute/home.html",
        inst=inst, page="dashboard",
        students=[s for s in students if s["approved"]==1],
        teachers=[t for t in teachers if t["approved"]],
        exams=exams, hw_count=hw_count,
        pending_list=pending_s,
        pending_students=ps, pending_teachers=pt)

@app.route("/institute/students")
@inst_required
def inst_students():
    iid = session["institute_id"]
    inst = _inst()
    students = institute_students(iid)
    ps, pt = _inst_pending()
    return render_template("institute/students.html",
        inst=inst, page="students", students=students,
        pending_students=ps, pending_teachers=pt)

@app.route("/institute/approve_student/<int:sid>/<int:status>")
@inst_required
def inst_approve_student(sid, status):
    approve_student(sid, status)
    flash("Student status updated.", "success")
    return redirect(url_for("inst_students"))

@app.route("/institute/teachers")
@inst_required
def inst_teachers():
    iid = session["institute_id"]
    inst = _inst()
    teachers = institute_teachers(iid)
    ps, pt = _inst_pending()
    return render_template("institute/teachers.html",
        inst=inst, page="teachers", teachers=teachers,
        pending_students=ps, pending_teachers=pt)

@app.route("/institute/approve_teacher/<int:tid>/<int:status>")
@inst_required
def inst_approve_teacher(tid, status):
    approve_teacher(tid, status)
    flash("Teacher status updated.", "success")
    return redirect(url_for("inst_teachers"))

@app.route("/institute/exams")
@inst_required
def inst_exams():
    iid = session["institute_id"]
    inst = _inst(); ps, pt = _inst_pending()
    return render_template("institute/exams.html",
        inst=inst, page="exams", exams=get_exams(iid),
        pending_students=ps, pending_teachers=pt)

@app.route("/institute/results")
@inst_required
def inst_results():
    iid = session["institute_id"]
    inst = _inst(); ps, pt = _inst_pending()
    return render_template("institute/results.html",
        inst=inst, page="results", results=all_institute_results(iid),
        pending_students=ps, pending_teachers=pt)

@app.route("/institute/homework")
@inst_required
def inst_homework():
    iid = session["institute_id"]
    inst = _inst(); ps, pt = _inst_pending()
    return render_template("institute/homework.html",
        inst=inst, page="homework", homework=get_homework(iid),
        pending_students=ps, pending_teachers=pt)

@app.route("/institute/notices", methods=["GET","POST"])
@inst_required
def inst_notices():
    iid = session["institute_id"]
    inst = _inst(); ps, pt = _inst_pending()
    if request.method == "POST":
        add_notice(iid, request.form["title"],
                   request.form.get("body",""), request.form.get("target","all"))
        flash("Notice posted.", "success")
        return redirect(url_for("inst_notices"))
    return render_template("institute/notices.html",
        inst=inst, page="notices", notices=get_notices(iid),
        pending_students=ps, pending_teachers=pt)

@app.route("/institute/blockchain")
@inst_required
def inst_blockchain():
    inst = _inst(); ps, pt = _inst_pending()
    return render_template("institute/blockchain.html",
        inst=inst, page="blockchain",
        chain=ledger.chain, valid=ledger.is_valid(),
        pending_students=ps, pending_teachers=pt)

@app.route("/institute/circulars", methods=["GET","POST"])
@inst_required
def inst_circulars():
    iid = session["institute_id"]
    inst = _inst(); ps, pt = _inst_pending()
    if request.method == "POST":
        f = request.files.get("file")
        file_data = f.read() if f and f.filename else None
        file_name = f.filename if f and f.filename else ""
        add_circular(iid, request.form["title"], request.form.get("body",""),
                     file_data, file_name, request.form.get("target","all"))
        flash("Circular posted.", "success")
        return redirect(url_for("inst_circulars"))
    return render_template("institute/circulars.html",
        inst=inst, page="circulars", circulars=get_circulars(iid),
        pending_students=ps, pending_teachers=pt)

@app.route("/institute/violations")
@inst_required
def inst_violations():
    iid = session["institute_id"]
    inst = _inst(); ps, pt = _inst_pending()
    return render_template("institute/violations.html",
        inst=inst, page="violations",
        violations=get_violations(iid=iid),
        pending_students=ps, pending_teachers=pt)

@app.route("/circular/file/<int:cid>")
def circular_file(cid):
    row = get_circular_file(cid)
    if row and row["file_data"]:
        return send_file(BytesIO(row["file_data"]),
                         download_name=row["file_name"] or "circular",
                         as_attachment=True)
    flash("File not found.", "error")
    return redirect(request.referrer or "/")

# ══════════════════════════════════════════════════════════
# TEACHER ROUTES
# ══════════════════════════════════════════════════════════

def _teacher():
    return get_teacher(session["teacher_id"])

def _teacher_classes():
    t = _teacher()
    raw = t.get("classes","")
    return [c.strip() for c in raw.split(",") if c.strip()] or ["All"]

@app.route("/teacher/dashboard")
@teacher_required
def tr_home():
    t = _teacher()
    inst = get_institute(t["institute_id"])
    exams = teacher_exams(t["id"])
    hw    = teacher_homework(t["id"])
    students = institute_students(t["institute_id"])
    cls_list = _teacher_classes()
    my_students = [s for s in students if s["class"] in cls_list and s["approved"]==1]
    return render_template("teacher/home.html",
        teacher=t, inst=inst, page="dashboard",
        exams=exams, hw=hw, student_count=len(my_students))

@app.route("/teacher/homework", methods=["GET","POST"])
@teacher_required
def tr_homework():
    t = _teacher()
    inst = get_institute(t["institute_id"])
    if request.method == "POST":
        f = request.files.get("file")
        file_data = f.read() if f and f.filename else None
        file_name = f.filename if f and f.filename else ""
        add_homework(t["institute_id"], t["id"],
                     request.form["subject"], request.form["class"],
                     request.form["title"], request.form.get("description",""),
                     file_data, file_name, request.form.get("due_date",""))
        flash("Homework posted!", "success")
        return redirect(url_for("tr_homework"))
    return render_template("teacher/homework.html",
        teacher=t, inst=inst, page="homework",
        homework=teacher_homework(t["id"]),
        classes=_teacher_classes())

@app.route("/teacher/homework/delete/<int:hid>")
@teacher_required
def tr_delete_hw(hid):
    delete_homework(hid)
    flash("Homework deleted.", "success")
    return redirect(url_for("tr_homework"))

@app.route("/teacher/exams", methods=["GET","POST"])
@teacher_required
def tr_exams():
    t = _teacher()
    inst = get_institute(t["institute_id"])
    if request.method == "POST":
        launch_at = request.form.get("launch_at", "").strip()
        # datetime-local gives "2025-06-10T14:30" — normalize to "2025-06-10 14:30"
        launch_at = launch_at.replace("T", " ")
        eid = create_exam(t["institute_id"], t["id"],
                          request.form["title"], request.form["subject"],
                          request.form["class"], request.form.get("exam_date",""),
                          request.form.get("exam_time",""),
                          int(request.form.get("duration",30)),
                          request.form.get("rules",""),
                          launch_at)
        flash("Exam created! Now add questions.", "success")
        return redirect(url_for("tr_exam_questions", eid=eid))
    return render_template("teacher/exams.html",
        teacher=t, inst=inst, page="exams",
        exams=teacher_exams(t["id"]), classes=_teacher_classes())

@app.route("/teacher/exam/<int:eid>/delete")
@teacher_required
def tr_delete_exam(eid):
    delete_exam(eid)
    flash("Exam deleted.", "success")
    return redirect(url_for("tr_exams"))

@app.route("/teacher/exam/<int:eid>/questions", methods=["GET","POST"])
@teacher_required
def tr_exam_questions(eid):
    t = _teacher()
    inst = get_institute(t["institute_id"])
    exam = get_exam(eid)
    if request.method == "POST":
        add_question(eid, request.form["question"],
                     request.form["option_a"], request.form["option_b"],
                     request.form["option_c"], request.form["option_d"],
                     request.form["correct"], int(request.form.get("marks",1)))
        flash("Question added!", "success")
        return redirect(url_for("tr_exam_questions", eid=eid))
    return render_template("teacher/questions.html",
        teacher=t, inst=inst, page="exams",
        exam=exam, questions=get_questions(eid))

@app.route("/teacher/exam/<int:eid>/results")
@teacher_required
def tr_exam_results(eid):
    t = _teacher()
    inst = get_institute(t["institute_id"])
    exam = get_exam(eid)
    violations = get_violations(eid=eid)
    return render_template("teacher/exam_results.html",
        teacher=t, inst=inst, page="results",
        exam=exam, results=exam_results(eid), violations=violations)

@app.route("/teacher/exam/<int:eid>/launch", methods=["POST"])
@teacher_required
def tr_launch_exam(eid):
    launch_at = request.form.get("launch_at","").strip().replace("T"," ")
    if not launch_at:
        flash("Please select a launch date and time.", "error")
        return redirect(url_for("tr_exams"))
    set_exam_launch(eid, launch_at)
    flash(f"Exam scheduled to launch at {launch_at}", "success")
    return redirect(url_for("tr_exams"))

@app.route("/teacher/exam/<int:eid>/launch_now")
@teacher_required
def tr_launch_now(eid):
    from datetime import datetime
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    set_exam_launch(eid, now)
    flash("Exam is now LIVE! Students can access it.", "success")
    return redirect(url_for("tr_exams"))

@app.route("/teacher/exam/<int:eid>/monitor")
@teacher_required
def tr_monitor(eid):
    t = _teacher()
    inst = get_institute(t["institute_id"])
    exam = get_exam(eid)
    students_list = [s for s in institute_students(t["institute_id"])
                     if s["class"] == exam["class"] and s["approved"] == 1]
    results_list  = exam_results(eid)
    submitted_ids = {r["student_id"] for r in results_list}
    violations_list = get_violations(eid=eid)
    return render_template("teacher/monitor.html",
        teacher=t, inst=inst, page="exams",
        exam=exam, students=students_list,
        submitted=len(submitted_ids),
        total_students=len(students_list),
        submitted_ids=submitted_ids,
        violations=violations_list)

@app.route("/teacher/circulars")
@teacher_required
def tr_circulars():
    t = _teacher()
    inst = get_institute(t["institute_id"])
    return render_template("teacher/circulars.html",
        teacher=t, inst=inst, page="circulars",
        circulars=get_circulars(t["institute_id"], target="teachers"))

@app.route("/teacher/result/<int:rid>/update", methods=["POST"])
@teacher_required
def tr_update_result(rid):
    new_score = request.form.get("new_score", type=int)
    total     = request.form.get("total", type=int, default=1)
    update_result_score(rid, new_score, total)
    flash("Score updated.", "success")
    return redirect(request.referrer or url_for("tr_home"))

@app.route("/teacher/results")
@teacher_required
def tr_results():
    t = _teacher()
    inst = get_institute(t["institute_id"])
    exams = teacher_exams(t["id"])
    all_res = []
    for e in exams:
        for r in exam_results(e["id"]):
            r["exam_title"] = e["title"]
            all_res.append(r)
    return render_template("teacher/results.html",
        teacher=t, inst=inst, page="results", results=all_res)

@app.route("/teacher/notices")
@teacher_required
def tr_notices():
    t = _teacher()
    inst = get_institute(t["institute_id"])
    return render_template("teacher/notices.html",
        teacher=t, inst=inst, page="notices",
        notices=get_notices(t["institute_id"], target="teachers"))

# ══════════════════════════════════════════════════════════
# STUDENT ROUTES
# ══════════════════════════════════════════════════════════

def _student():
    return get_student(session["student_id"])

@app.route("/student/dashboard")
@student_required
def st_home():
    s = _student()
    inst = get_institute(s["institute_id"])
    exams   = get_exams(s["institute_id"], cls=s["class"])
    hw      = get_homework(s["institute_id"], cls=s["class"])
    results = student_results(s["id"])
    avg = round(sum(r["score"]/r["total"]*100 for r in results if r["total"])/len(results)) if results else 0
    return render_template("student/home.html",
        student=s, inst=inst, page="dashboard",
        exams=exams, hw=hw, results=results, avg_score=avg)

@app.route("/student/homework")
@student_required
def st_homework():
    s = _student()
    inst = get_institute(s["institute_id"])
    hw = get_homework(s["institute_id"], cls=s["class"])
    subjects = list({h["subject"] for h in hw})
    return render_template("student/homework.html",
        student=s, inst=inst, page="homework",
        homework=hw, subjects=subjects)

@app.route("/student/exams")
@student_required
def st_exams():
    s = _student()
    inst = get_institute(s["institute_id"])
    exams = get_exams(s["institute_id"], cls=s["class"])
    live_exams = get_live_exams(s["institute_id"], s["class"])
    live_ids   = {e["id"] for e in live_exams}
    attempted  = {e["id"] for e in exams if already_attempted(e["id"], s["id"])}
    return render_template("student/exams.html",
        student=s, inst=inst, page="exams",
        exams=exams, live_exams=live_exams,
        live_ids=live_ids, attempted=attempted)

@app.route("/student/exam/<int:eid>")
@student_required
def st_take_exam(eid):
    s = _student()
    inst = get_institute(s["institute_id"])
    exam = get_exam(eid)

    if not exam or exam["class"] != s["class"]:
        flash("Exam not available for your class.", "error")
        return redirect(url_for("st_exams"))

    if already_attempted(eid, s["id"]):
        flash("You have already attempted this exam.", "info")
        return redirect(url_for("st_results"))

    # Check if exam is live
    from datetime import datetime
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    launch = exam.get("launch_at","")
    is_live = (exam.get("status") == "live") or (launch and launch <= now)

    if not is_live:
        flash(f"This exam is not open yet. It launches at: {launch or 'TBD'}", "error")
        return redirect(url_for("st_exams"))

    questions = get_questions(eid)
    if not questions:
        flash("This exam has no questions yet.", "error")
        return redirect(url_for("st_exams"))

    return render_template("student/take_exam.html",
        student=s, inst=inst, page="exams",
        exam=exam, questions=questions)

@app.route("/student/exam/<int:eid>/submit", methods=["POST"])
@student_required
def st_submit_exam(eid):
    s = _student()
    exam = get_exam(eid)
    questions = get_questions(eid)
    face_warnings = int(request.form.get("face_warnings", 0))
    tab_switches  = int(request.form.get("tab_switches",  0))
    noise_events  = int(request.form.get("noise_events",  0))
    eye_warnings  = int(request.form.get("eye_warnings",  0))
    lat = request.form.get("location_lat","")
    lng = request.form.get("location_lng","")

    score = 0
    total = sum(q["marks"] for q in questions)
    for q in questions:
        given = request.form.get(f"q_{q['id']}", "")
        if given == q["correct"]:
            score += q["marks"]

    bc_hash = ledger.record(s["name"], exam["title"], score, total)
    # Store combined warnings
    total_warnings = face_warnings + tab_switches
    save_result(eid, s["id"], score, total, bc_hash, total_warnings)

    # Log individual violations
    if face_warnings > 0:
        log_violation(eid, s["id"], "face_absent", f"{face_warnings} face warnings")
    if tab_switches > 0:
        log_violation(eid, s["id"], "tab_switch", f"{tab_switches} tab switches")
    if noise_events > 0:
        log_violation(eid, s["id"], "noise", f"{noise_events} noise events")
    if lat:
        log_violation(eid, s["id"], "location", f"lat={lat}, lng={lng}")

    pct = round(score/total*100) if total else 0
    flash(f"Exam submitted! Score: {score}/{total} ({pct}%) — {'Pass ✅' if pct>=50 else 'Fail ❌'}", "success")
    return redirect(url_for("st_results"))

@app.route("/student/exam/<int:eid>/result")
@student_required
def st_exam_result(eid):
    s = _student()
    inst = get_institute(s["institute_id"])
    exam = get_exam(eid)
    questions = get_questions(eid)

    # Get result
    result = get_result_by_exam_student(eid, s["id"])

    # Get written answers with feedback if graded
    written_answers = []
    if result:
        written_answers = get_written_answers_for_result(result["id"])

    # MCQ breakdown
    mcq_questions = [q for q in questions if q.get("qtype","mcq") == "mcq"]
    written_questions = [q for q in questions if q.get("qtype","mcq") in ("written","code")]
    mcq_total = sum(q["marks"] for q in mcq_questions)
    written_total = sum(q["marks"] for q in written_questions)
    written_graded = sum(wa["marks_given"] for wa in written_answers if wa.get("graded"))
    has_written = len(written_questions) > 0

    pct = round(result.get("score",0) / result.get("total",1) * 100) if result.get("total") else 0

    return render_template("student/exam_result.html",
        student=s, inst=inst, page="exams",
        exam=exam, result=result,
        mcq_questions=mcq_questions, written_questions=written_questions,
        written_answers=written_answers,
        mcq_total=mcq_total, written_total=written_total,
        written_graded=written_graded, has_written=has_written, pct=pct)

@app.route("/student/results")
@student_required
def st_results():
    s = _student()
    inst = get_institute(s["institute_id"])
    return render_template("student/results.html",
        student=s, inst=inst, page="results",
        results=student_results(s["id"]))

@app.route("/student/notices")
@student_required
def st_notices():
    s = _student()
    inst = get_institute(s["institute_id"])
    return render_template("student/notices.html",
        student=s, inst=inst, page="notices",
        notices=get_notices(s["institute_id"], target="students"))

@app.route("/student/circulars")
@student_required
def st_circulars():
    s = _student()
    inst = get_institute(s["institute_id"])
    return render_template("student/circulars.html",
        student=s, inst=inst, page="circulars",
        circulars=get_circulars(s["institute_id"], target="students"))

# ── Homework file download ─────────────────────────────────
@app.route("/homework/file/<int:hid>")
def hw_file(hid):
    row = get_homework_file(hid)
    if row and row["file_data"]:
        return send_file(BytesIO(row["file_data"]),
                         download_name=row["file_name"] or "file",
                         as_attachment=True)
    flash("File not found.", "error")
    return redirect(request.referrer or "/")

# ── Face check API ─────────────────────────────────────────
@app.route("/api/face_check", methods=["POST"])
def face_check():
    data = request.get_json()
    if not data or "image" not in data:
        return jsonify({"ok": False, "warning": "No image"})
    try:
        _, enc = data["image"].split(",", 1)
        img_bytes = base64.b64decode(enc)
        import cv2, numpy as np
        arr   = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cc    = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        faces = cc.detectMultiScale(gray, 1.1, 5)
        n = len(faces)
        if n == 0: return jsonify({"ok": False, "warning": "No face detected"})
        if n > 1:  return jsonify({"ok": False, "warning": f"{n} faces detected"})
        return jsonify({"ok": True, "warning": None})
    except Exception as e:
        return jsonify({"ok": True, "warning": str(e)})

# ══════════════════════════════════════════════════════════
# HOMEWORK SUBMISSION (student writes answer in platform)
# ══════════════════════════════════════════════════════════

@app.route("/student/homework/<int:hid>/submit", methods=["GET","POST"])
@student_required
def st_submit_homework(hid):
    s = _student()
    inst = get_institute(s["institute_id"])
    hw = get_homework_with_teacher(hid)
    if not hw:
        flash("Homework not found.", "error")
        return redirect(url_for("st_homework"))
    existing = get_hw_submission(hid, s["id"])
    if request.method == "POST":
        answer = request.form.get("answer","").strip()
        submit_homework(hid, s["id"], answer)
        flash("Homework submitted!", "success")
        return redirect(url_for("st_homework"))
    return render_template("student/submit_homework.html",
        student=s, inst=inst, page="homework", hw=hw, existing=existing)

@app.route("/teacher/homework/<int:hid>/submissions")
@teacher_required
def tr_hw_submissions(hid):
    t = _teacher()
    inst = get_institute(t["institute_id"])
    hw = get_homework_with_teacher(hid) or {}
    subs = get_hw_submissions(hid)
    # Add AI suggestions
    for sub in subs:
        sub["ai_suggestion"] = suggest_marks(
            hw.get("title","") + ". " + hw.get("description",""),
            sub.get("answer_text",""),
            10  # default max for homework
        )
    return render_template("teacher/hw_submissions.html",
        teacher=t, inst=inst, page="homework", hw=hw, submissions=subs)

@app.route("/teacher/hw_submission/<int:sub_id>/grade", methods=["POST"])
@teacher_required
def tr_grade_hw(sub_id):
    marks = request.form.get("marks", type=int, default=0)
    feedback = request.form.get("feedback","")
    grade_hw_submission(sub_id, marks, feedback)
    flash("Graded!", "success")
    return redirect(request.referrer or url_for("tr_homework"))

# ══════════════════════════════════════════════════════════
# MIXED EXAM (MCQ + Written questions)
# ══════════════════════════════════════════════════════════

@app.route("/teacher/exam/<int:eid>/add_question_v2", methods=["POST"])
@teacher_required
def tr_add_question_v2(eid):
    qtype = request.form.get("qtype","mcq")
    add_question_v2(eid,
        qtype,
        request.form.get("question",""),
        request.form.get("option_a",""),
        request.form.get("option_b",""),
        request.form.get("option_c",""),
        request.form.get("option_d",""),
        request.form.get("correct",""),
        int(request.form.get("marks",1)))
    flash("Question added!", "success")
    return redirect(url_for("tr_exam_questions", eid=eid))

@app.route("/student/exam/<int:eid>/submit_mixed", methods=["POST"])
@student_required
def st_submit_mixed(eid):
    s = _student()
    exam = get_exam(eid)
    questions = get_questions(eid)
    face_warnings = int(request.form.get("face_warnings", 0))
    tab_switches  = int(request.form.get("tab_switches",  0))
    noise_events  = int(request.form.get("noise_events",  0))
    lat = request.form.get("location_lat", "")
    lng = request.form.get("location_lng", "")

    # Calculate MCQ score first
    mcq_score = 0
    total = sum(q["marks"] for q in questions)
    for q in questions:
        qtype = q.get("qtype", "mcq")
        if qtype == "mcq":
            given = request.form.get(f"q_{q['id']}", "")
            if given == q["correct"]:
                mcq_score += q["marks"]

    # Record on blockchain
    bc_hash = ledger.record(s["name"], exam["title"], mcq_score, total)

    # Save result (score = MCQ score; written marks added later by teacher)
    total_warnings = face_warnings + tab_switches
    save_result(eid, s["id"], mcq_score, total, bc_hash, total_warnings)

    # Get result id
    result_row = get_result_by_exam_student(eid, s["id"])
    result_id = result_row["id"] if result_row else None

    # Save written/code answers
    if result_id:
        for q in questions:
            qtype = q.get("qtype", "mcq")
            if qtype in ("written", "code"):
                answer = request.form.get(f"q_{q['id']}_text", "")
                save_written_answer(result_id, q["id"], answer)

    # Log violations
    if face_warnings > 0: log_violation(eid, s["id"], "face_absent", f"{face_warnings} face warnings")
    if tab_switches  > 0: log_violation(eid, s["id"], "tab_switch",  f"{tab_switches} tab switches")
    if noise_events  > 0: log_violation(eid, s["id"], "noise",       f"{noise_events} noise events")
    if lat: log_violation(eid, s["id"], "location", f"lat={lat}, lng={lng}")

    has_written = any(q.get("qtype","mcq") in ("written","code") for q in questions)
    pct = round(mcq_score / total * 100) if total else 0

    # Redirect to dedicated result page
    return redirect(url_for("st_exam_result", eid=eid))

@app.route("/teacher/exam/<int:eid>/grade_written")
@teacher_required
def tr_grade_written(eid):
    t = _teacher()
    inst = get_institute(t["institute_id"])
    exam = get_exam(eid)
    answers = get_written_answers_for_exam(eid)
    # Add AI suggestions for each answer
    answers = bulk_suggest(answers)
    return render_template("teacher/grade_written.html",
        teacher=t, inst=inst, page="results",
        exam=exam, answers=answers)

@app.route("/teacher/written/<int:wid>/grade", methods=["POST"])
@teacher_required
def tr_grade_written_answer(wid):
    marks = request.form.get("marks", type=int, default=0)
    feedback = request.form.get("feedback","")
    grade_written_answer(wid, marks, feedback)
    flash("Graded!", "success")
    return redirect(request.referrer or url_for("tr_home"))

# ══════════════════════════════════════════════════════════
# CODE LAB — VS Code-like editor with Piston API execution
# ══════════════════════════════════════════════════════════

@app.route("/student/codelab")
@student_required
def st_codelab():
    s = _student()
    inst = get_institute(s["institute_id"])
    return render_template("student/codelab.html",
        student=s, inst=inst, page="codelab")

@app.route("/teacher/codelab")
@teacher_required
def tr_codelab():
    t = _teacher()
    inst = get_institute(t["institute_id"])
    return render_template("teacher/codelab.html",
        teacher=t, inst=inst, page="codelab")

@app.route("/api/run_code", methods=["POST"])
def run_code():
    """Execute code via Piston API (api.piston.rs — free, no auth needed)."""
    import urllib.request
    data     = request.get_json()
    language = data.get("language", "python")
    code     = data.get("code", "")
    stdin    = data.get("stdin", "")

    if language == "html":
        return jsonify({"output": "__HTML__", "error": ""})

    # Piston runtime names + versions (api.piston.rs)
    lang_map = {
        "python":     ("python",     "3.10.0"),
        "javascript": ("javascript", "18.15.0"),
        "java":       ("java",       "15.0.2"),
        "c":          ("c",          "10.2.0"),
        "cpp":        ("c++",        "10.2.0"),
        "typescript": ("typescript", "5.0.3"),
        "rust":       ("rust",       "1.68.2"),
        "go":         ("go",         "1.16.2"),
        "php":        ("php",        "8.2.3"),
        "ruby":       ("ruby",       "3.0.1"),
        "bash":       ("bash",       "5.2.0"),
    }

    if language not in lang_map:
        return jsonify({"output": "", "error": f"Language '{language}' not supported."})

    lang_name, lang_ver = lang_map[language]
    payload = json.dumps({
        "language": lang_name,
        "version":  lang_ver,
        "files":    [{"content": code}],
        "stdin":    stdin,
        "args":     [],
        "compile_timeout": 10000,
        "run_timeout":     5000,
    }).encode()

    # Try api.piston.rs first, fall back to emkc.org
    endpoints = [
        "https://api.piston.rs/api/v2/execute",
        "https://emkc.org/api/v2/piston/execute",
    ]

    last_err = ""
    for url in endpoints:
        try:
            req = urllib.request.Request(
                url, data=payload,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                result = json.loads(resp.read())
            run    = result.get("run", {})
            output = (run.get("stdout") or "") + (run.get("stderr") or "")
            return jsonify({"output": output or "(no output)", "error": ""})
        except Exception as e:
            last_err = str(e)
            continue

    return jsonify({"output": "", "error": f"All execution endpoints failed: {last_err}"})

@app.route("/api/ai_suggest", methods=["POST"])
def api_ai_suggest():
    """Live AI mark suggestion for a single answer."""
    data     = request.get_json()
    question = data.get("question", "")
    answer   = data.get("answer", "")
    max_marks = int(data.get("max_marks", 1))
    result = suggest_marks(question, answer, max_marks)
    return jsonify(result)

# ── Error handlers ─────────────────────────────────────────
@app.errorhandler(404)
def e404(e): return f"<h2>404 — Page not found</h2><a href='/'>Home</a>", 404

@app.errorhandler(500)
def e500(e): return f"<h2>500 — Server error: {e}</h2><a href='/'>Home</a>", 500

# ══════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("\n  EduPortal running -> http://127.0.0.1:5000\n")
    app.run(debug=False, port=5000)

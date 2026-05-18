"""
EduPortal — Rich dummy data seed
Run: python seed.py
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database import _conn, _h, init_db
from blockchain_ledger import ledger
from datetime import datetime, timedelta
import random

init_db()
c = _conn()
c.execute("PRAGMA foreign_keys = OFF")

# Clear all
for t in ["violations","results","questions","exams","homework","circulars",
          "notices","students","teachers","institutes"]:
    c.execute(f"DELETE FROM {t}")
c.execute("PRAGMA foreign_keys = ON")
c.commit()

# ── Institutes ─────────────────────────────────────────────
institutes = [
    ("Bright Future Academy",  "bright@academy.com",  "9001000001", "12 MG Road, Mumbai",    "academy",  "bright123"),
    ("St. Mary's College",     "admin@stmarys.edu",   "9002000002", "45 Church St, Delhi",   "college",  "stmarys123"),
    ("Excel Tuition Centre",   "info@exceltuition.in","9003000003", "7 Park Ave, Bangalore",  "tuition",  "excel123"),
]
inst_ids = []
for name, email, phone, addr, itype, pw in institutes:
    cur = c.execute("INSERT INTO institutes(name,email,phone,address,type,password) VALUES(?,?,?,?,?,?)",
                    (name, email, phone, addr, itype, _h(pw)))
    inst_ids.append(cur.lastrowid)
c.commit()
print(f"✅ {len(inst_ids)} institutes")

# ── Teachers ───────────────────────────────────────────────
teachers_data = [
    # (inst_idx, name, email, phone, subject, classes, pw)
    (0, "Dr. Priya Sharma",   "priya@bright.com",   "9101010101", "Mathematics",  "10A,10B,11A",  "priya123"),
    (0, "Mr. Arjun Mehta",    "arjun@bright.com",   "9101010102", "Physics",      "11A,11B,12A",  "arjun123"),
    (0, "Ms. Kavya Nair",     "kavya@bright.com",   "9101010103", "Chemistry",    "10A,10B,12A",  "kavya123"),
    (0, "Mr. Rohit Das",      "rohit@bright.com",   "9101010104", "English",      "10A,10B,11A,11B","rohit123"),
    (1, "Prof. James Wilson", "james@stmarys.com",  "9202020201", "Computer Sci", "CS-A,CS-B",    "james123"),
    (1, "Dr. Anita Roy",      "anita@stmarys.com",  "9202020202", "Mathematics",  "CS-A,CS-B,EC-A","anita123"),
    (2, "Ms. Deepa Iyer",     "deepa@excel.com",    "9303030301", "Science",      "8A,8B,9A",     "deepa123"),
    (2, "Mr. Suresh Kumar",   "suresh@excel.com",   "9303030302", "Mathematics",  "8A,8B,9A,9B",  "suresh123"),
]
teacher_ids = []
for iidx, name, email, phone, subj, cls, pw in teachers_data:
    cur = c.execute("INSERT INTO teachers(institute_id,name,email,phone,subject,classes,password,approved)"
                    " VALUES(?,?,?,?,?,?,?,1)",
                    (inst_ids[iidx], name, email, phone, subj, cls, _h(pw)))
    teacher_ids.append(cur.lastrowid)
c.commit()
print(f"✅ {len(teacher_ids)} teachers")

# ── Students ───────────────────────────────────────────────
students_data = [
    # (inst_idx, name, email, phone, class, roll, pw, approved)
    (0,"Alice Johnson",  "alice@student.com",  "9401010101","10A","BA001","alice123",1),
    (0,"Bob Williams",   "bob@student.com",    "9401010102","10A","BA002","bob123",1),
    (0,"Carol Davis",    "carol@student.com",  "9401010103","10B","BB001","carol123",1),
    (0,"David Martinez", "david@student.com",  "9401010104","10B","BB002","david123",1),
    (0,"Emma Wilson",    "emma@student.com",   "9401010105","11A","CA001","emma123",1),
    (0,"Frank Brown",    "frank@student.com",  "9401010106","11A","CA002","frank123",1),
    (0,"Grace Lee",      "grace@student.com",  "9401010107","11B","CB001","grace123",1),
    (0,"Henry Taylor",   "henry@student.com",  "9401010108","12A","DA001","henry123",1),
    (0,"Pending Student","pending@student.com","9401010109","10A","BA003","pending123",0),
    (1,"Irene Clark",    "irene@student.com",  "9402020201","CS-A","CS001","irene123",1),
    (1,"Jack Lewis",     "jack@student.com",   "9402020202","CS-A","CS002","jack123",1),
    (1,"Karen Hall",     "karen@student.com",  "9402020203","CS-B","CS003","karen123",1),
    (2,"Liam Young",     "liam@student.com",   "9403030301","8A","EA001","liam123",1),
    (2,"Mia King",       "mia@student.com",    "9403030302","8B","EB001","mia123",1),
    (2,"Noah Scott",     "noah@student.com",   "9403030303","9A","FA001","noah123",1),
]
student_ids = []
for iidx,name,email,phone,cls,roll,pw,appr in students_data:
    cur = c.execute("INSERT INTO students(institute_id,name,email,phone,class,roll_no,password,approved)"
                    " VALUES(?,?,?,?,?,?,?,?)",
                    (inst_ids[iidx],name,email,phone,cls,roll,_h(pw),appr))
    student_ids.append(cur.lastrowid)
c.commit()
print(f"✅ {len(student_ids)} students")

# ── Homework ───────────────────────────────────────────────
hw_data = [
    (0,0,0,"Mathematics","10A","Chapter 3 — Quadratic Equations","Solve exercises 3.1 to 3.5 from NCERT textbook.","2025-06-15"),
    (0,0,0,"Mathematics","10B","Chapter 3 — Quadratic Equations","Same as 10A — exercises 3.1 to 3.5.","2025-06-15"),
    (0,0,1,"Physics","11A","Wave Optics — Numericals","Solve 10 numericals from chapter 10.","2025-06-14"),
    (0,0,2,"Chemistry","10A","Periodic Table — Group Properties","Write properties of Group 1 and Group 2 elements.","2025-06-16"),
    (0,0,3,"English","10A","Essay Writing","Write a 500-word essay on 'Technology in Education'.","2025-06-13"),
    (0,0,3,"English","10B","Essay Writing","Write a 500-word essay on 'Technology in Education'.","2025-06-13"),
    (0,0,3,"English","11A","Poetry Analysis","Analyse the poem 'The Road Not Taken' by Robert Frost.","2025-06-17"),
    (1,1,4,"Computer Sci","CS-A","Data Structures — Linked Lists","Implement singly and doubly linked lists in Python.","2025-06-18"),
    (1,1,5,"Mathematics","CS-A","Discrete Mathematics","Solve problems on graph theory from chapter 7.","2025-06-19"),
    (2,2,6,"Science","8A","Photosynthesis Diagram","Draw and label the process of photosynthesis.","2025-06-12"),
    (2,2,7,"Mathematics","8A","Fractions & Decimals","Complete worksheet pages 45-48.","2025-06-11"),
    (2,2,7,"Mathematics","9A","Algebra — Linear Equations","Solve 20 problems from exercise 4.3.","2025-06-14"),
]
for iidx,_,tidx,subj,cls,title,desc,due in hw_data:
    c.execute("INSERT INTO homework(institute_id,teacher_id,subject,class,title,description,due_date)"
              " VALUES(?,?,?,?,?,?,?)",
              (inst_ids[iidx],teacher_ids[tidx],subj,cls,title,desc,due))
c.commit()
print(f"✅ {len(hw_data)} homework entries")

# ── Exams ──────────────────────────────────────────────────
now = datetime.now()
def dt(days=0, hours=0):
    d = now + timedelta(days=days, hours=hours)
    return d.strftime("%Y-%m-%d"), d.strftime("%H:%M"), d.strftime("%Y-%m-%d %H:%M")

exams_data = [
    # (iidx, tidx, title, subject, class, days_offset, duration, rules)
    (0,0,0,"Mathematics Unit Test 1","Mathematics","10A",  1, 45, "No calculators. Show all working."),
    (0,0,0,"Mathematics Unit Test 1","Mathematics","10B",  1, 45, "No calculators. Show all working."),
    (0,0,1,"Physics Mid-Term","Physics","11A",              2, 60, "Formula sheet allowed. No phones."),
    (0,0,2,"Chemistry Quiz","Chemistry","10A",              0, 30, "MCQ only. No negative marking."),
    (0,0,3,"English Grammar Test","English","10A",          3, 40, "Attempt all questions."),
    (1,1,4,"Data Structures Exam","Computer Sci","CS-A",    2, 90, "Open notes allowed. No internet."),
    (1,1,5,"Discrete Math Test","Mathematics","CS-B",       1, 60, "Show all proofs."),
    (2,2,6,"Science Chapter Test","Science","8A",           1, 30, "MCQ only."),
    (2,2,7,"Math Weekly Test","Mathematics","9A",           0, 25, "Attempt all 10 questions."),
]
exam_ids = []
for iidx,_,tidx,title,subj,cls,day_off,dur,rules in exams_data:
    edate, etime, launch = dt(days=day_off)
    # Make first 2 exams launch NOW (live) for demo
    if len(exam_ids) < 2:
        launch = (now - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M")
        status = "live"
    else:
        status = "scheduled"
    cur = c.execute("INSERT INTO exams(institute_id,teacher_id,title,subject,class,exam_date,exam_time,duration,rules,launch_at,status)"
                    " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (inst_ids[iidx],teacher_ids[tidx],title,subj,cls,edate,etime,dur,rules,launch,status))
    exam_ids.append(cur.lastrowid)
c.commit()
print(f"✅ {len(exam_ids)} exams")

# ── Questions ──────────────────────────────────────────────
questions_map = {
    0: [  # Math 10A
        ("What is the discriminant of ax²+bx+c=0?","b²-4ac","b²+4ac","4ac-b²","2b-4ac","A",2),
        ("If discriminant > 0, roots are?","Real & equal","Complex","Real & distinct","Imaginary","C",1),
        ("Sum of roots of x²-5x+6=0?","5","6","-5","-6","A",1),
        ("Product of roots of x²-5x+6=0?","5","6","-5","-6","B",1),
        ("Solve: x²-4=0","x=±2","x=±4","x=2","x=4","A",2),
        ("Which method solves any quadratic?","Factoring","Completing square","Quadratic formula","All of these","D",1),
        ("Roots of x²+1=0 are?","Real","Complex","Zero","Rational","B",2),
        ("If one root is 3 and product is 12, other root is?","4","3","6","9","A",1),
    ],
    2: [  # Physics 11A
        ("Speed of light in vacuum?","3×10⁸ m/s","3×10⁶ m/s","3×10¹⁰ m/s","3×10⁴ m/s","A",2),
        ("Snell's law relates?","Reflection angles","Refraction angles","Diffraction","Polarisation","B",1),
        ("Total internal reflection occurs when?","Angle < critical","Angle > critical","Angle = 90°","Any angle","B",2),
        ("Wavelength of visible light range?","400-700 nm","100-400 nm","700-1000 nm","200-500 nm","A",1),
        ("Huygens principle applies to?","Particles only","Waves only","Both","Neither","B",1),
    ],
    3: [  # Chemistry 10A
        ("Atomic number of Carbon?","6","12","8","14","A",1),
        ("Noble gases are in group?","1","17","18","16","C",1),
        ("Most electronegative element?","Oxygen","Chlorine","Fluorine","Nitrogen","C",2),
        ("Valency of Nitrogen?","2","3","4","5","B",1),
        ("Chemical formula of water?","H₂O","HO","H₂O₂","HO₂","A",1),
        ("pH of pure water?","0","7","14","1","B",1),
    ],
    5: [  # CS Data Structures
        ("Time complexity of binary search?","O(n)","O(log n)","O(n²)","O(1)","B",2),
        ("Stack uses which principle?","FIFO","LIFO","Random","Priority","B",1),
        ("Queue uses which principle?","LIFO","FIFO","Random","Priority","B",1),
        ("Linked list node contains?","Data only","Pointer only","Data & pointer","Neither","C",1),
        ("Which is NOT a linear data structure?","Array","Stack","Tree","Queue","C",2),
        ("Hash table average lookup?","O(n)","O(log n)","O(1)","O(n²)","C",2),
        ("DFS uses which structure?","Queue","Stack","Heap","Array","B",1),
        ("BFS uses which structure?","Stack","Queue","Tree","Graph","B",1),
    ],
    7: [  # Science 8A
        ("Photosynthesis occurs in?","Mitochondria","Nucleus","Chloroplast","Cell wall","C",1),
        ("Chemical formula of glucose?","C₆H₁₂O₆","C₁₂H₂₂O₁₁","CH₄","CO₂","A",1),
        ("Which gas is released in photosynthesis?","CO₂","N₂","O₂","H₂","C",1),
        ("Chlorophyll absorbs which light?","Green","Red & Blue","Yellow","White","B",2),
        ("Stomata are found in?","Roots","Stem","Leaves","Flowers","C",1),
    ],
    8: [  # Math 9A
        ("Solve: 2x+5=11","x=2","x=3","x=4","x=5","B",1),
        ("If 3x=15, x=?","3","4","5","6","C",1),
        ("Slope of y=3x+2?","2","3","1","0","B",1),
        ("Area of triangle with base 6, height 4?","12","24","10","8","A",1),
        ("√144=?","11","12","13","14","B",1),
        ("LCM of 4 and 6?","8","12","24","6","B",1),
        ("HCF of 12 and 18?","3","6","9","12","B",1),
        ("2³=?","6","8","9","12","B",1),
        ("Perimeter of square with side 5?","20","25","10","15","A",1),
        ("0.5 as fraction?","1/4","1/3","1/2","2/3","C",1),
    ],
}
for exam_idx, qs in questions_map.items():
    eid = exam_ids[exam_idx]
    for q,a,b,cc,d,correct,marks in qs:
        c.execute("INSERT INTO questions(exam_id,question,option_a,option_b,option_c,option_d,correct,marks)"
                  " VALUES(?,?,?,?,?,?,?,?)", (eid,q,a,b,cc,d,correct,marks))
c.commit()
print("✅ Questions seeded")

# ── Results (past exams) ───────────────────────────────────
past_results = [
    # (exam_idx, student_idx, score, total)
    (3, 0, 5, 6),  # Alice — Chemistry
    (3, 1, 4, 6),  # Bob — Chemistry
    (4, 0, 7, 8),  # Alice — English
    (4, 1, 6, 8),  # Bob — English
    (7, 12, 4, 5), # Liam — Science
    (8, 14, 8, 10),# Noah — Math
    (8, 12, 7, 10),# Liam — Math
]
for eidx, sidx, score, total in past_results:
    eid = exam_ids[eidx]
    sid = student_ids[sidx]
    sname = students_data[sidx][1]
    etitle = exams_data[eidx][3]
    bc = ledger.record(sname, etitle, score, total)
    pct = round(score/total*100)
    status = "Pass" if pct >= 50 else "Fail"
    try:
        c.execute("INSERT INTO results(exam_id,student_id,score,total,status,blockchain_hash,face_warnings)"
                  " VALUES(?,?,?,?,?,?,?)", (eid,sid,score,total,status,bc,random.randint(0,2)))
    except Exception: pass
c.commit()
print("✅ Results seeded")

# ── Violations ─────────────────────────────────────────────
violations = [
    (exam_ids[3], student_ids[1], "face_absent",  "No face detected at 10:15"),
    (exam_ids[3], student_ids[0], "tab_switch",   "Student switched tab at 10:22"),
    (exam_ids[7], student_ids[12],"multiple_faces","2 faces detected at 09:35"),
]
for eid,sid,vtype,detail in violations:
    c.execute("INSERT INTO violations(exam_id,student_id,type,detail) VALUES(?,?,?,?)",
              (eid,sid,vtype,detail))
c.commit()
print("✅ Violations seeded")

# ── Notices ────────────────────────────────────────────────
notices = [
    (inst_ids[0],"Exam Schedule Released","All mid-term exams are scheduled for June 10-20. Check your timetable.","all"),
    (inst_ids[0],"Holiday Notice","Institute will remain closed on June 5 for Foundation Day.","all"),
    (inst_ids[0],"Teacher Meeting","All teachers must attend the staff meeting on June 8 at 10 AM.","teachers"),
    (inst_ids[0],"Fee Reminder","Last date for fee payment is June 30.","students"),
    (inst_ids[1],"Semester Results","Semester 2 results will be declared on June 25.","all"),
    (inst_ids[2],"New Batch Starting","New batch for Class 10 starts July 1. Register now.","all"),
]
for iid,title,body,target in notices:
    c.execute("INSERT INTO notices(institute_id,title,body,target) VALUES(?,?,?,?)",
              (iid,title,body,target))
c.commit()
print("✅ Notices seeded")

# ── Circulars ──────────────────────────────────────────────
circulars = [
    (inst_ids[0],"Annual Sports Day Circular","Annual Sports Day will be held on July 15. All students must participate in at least one event. Registration forms available at the office.","all"),
    (inst_ids[0],"Exam Guidelines 2025","Please read the attached exam guidelines carefully. Violation of rules will result in cancellation of exam.","students"),
    (inst_ids[1],"Semester Timetable","Attached is the complete timetable for Semester 3. Classes begin June 1.","all"),
]
for iid,title,body,target in circulars:
    c.execute("INSERT INTO circulars(institute_id,title,body,file_data,file_name,target) VALUES(?,?,?,?,?,?)",
              (iid,title,body,None,"",target))
c.commit()
print("Circulars seeded")

# ── Homework Submissions (students write answers) ──────────
# Get homework IDs we just inserted
hw_rows = c.execute("SELECT id,class,subject FROM homework ORDER BY id").fetchall()
hw_ids  = [dict(r) for r in hw_rows]

# Map class -> student ids
class_students = {}
for i, (iidx,name,email,phone,cls,roll,pw,appr) in enumerate(students_data):
    if appr:
        class_students.setdefault(cls, []).append(student_ids[i])

sample_answers = {
    "Mathematics": [
        "I solved all exercises from 3.1 to 3.5. For quadratic equations, I used the discriminant formula b²-4ac to determine the nature of roots. Exercise 3.1 had 5 problems, all solved using factoring method. Exercise 3.2 required completing the square. The answers matched the back of the book.",
        "Completed exercises 3.1 to 3.5. Used quadratic formula for most problems. Found that when discriminant is negative, roots are complex. Struggled with exercise 3.4 but eventually got it right after reviewing the examples.",
        "Solved all problems. Key formula: x = (-b ± √(b²-4ac)) / 2a. Applied this to all 5 exercises. Exercise 3.5 was the hardest — it involved word problems that needed setting up the equation first.",
    ],
    "English": [
        "Technology in Education has transformed the way we learn. From smart classrooms to online platforms, technology has made education more accessible. Students can now access resources from anywhere in the world. However, it also brings challenges like screen addiction and reduced physical activity. Overall, technology is a powerful tool when used wisely in education.",
        "The impact of technology on education is profound. Digital tools like tablets, laptops, and educational apps have replaced traditional textbooks in many schools. Teachers can now use interactive whiteboards and video lessons to make learning more engaging. The COVID-19 pandemic showed us how important online education is. Technology bridges the gap between students and quality education.",
        "Technology has revolutionized education in the 21st century. E-learning platforms, virtual classrooms, and AI tutors are changing how students learn. While technology offers many benefits like personalized learning and instant feedback, it also creates a digital divide between rich and poor students. We must ensure equal access to technology for all students.",
    ],
    "Physics": [
        "Solved 10 numericals from Chapter 10 on Wave Optics. Problem 1: Used Snell's law n1 sin θ1 = n2 sin θ2 to find refraction angle. Problem 2: Applied Young's double slit formula λ = yd/D. Problems 3-5 involved diffraction grating calculations. Problems 6-10 were on polarization and Brewster's angle.",
        "Completed all 10 numericals. The most challenging was problem 7 involving thin film interference. Used the formula 2nt = mλ for constructive interference. All answers verified with the formula sheet provided.",
    ],
    "Science": [
        "Photosynthesis is the process by which plants make food using sunlight. The equation is: 6CO2 + 6H2O + light energy → C6H12O6 + 6O2. The process occurs in chloroplasts. Light reactions happen in the thylakoid membrane and dark reactions (Calvin cycle) happen in the stroma. Chlorophyll absorbs red and blue light but reflects green light.",
        "I drew and labeled the photosynthesis diagram. Key parts: chloroplast (site of photosynthesis), thylakoid (light reactions), stroma (dark reactions), chlorophyll (light-absorbing pigment). The inputs are CO2, water, and sunlight. The outputs are glucose and oxygen.",
    ],
    "Computer Sci": [
        "Implemented singly linked list in Python:\n\nclass Node:\n    def __init__(self, data):\n        self.data = data\n        self.next = None\n\nclass LinkedList:\n    def __init__(self):\n        self.head = None\n    \n    def append(self, data):\n        new_node = Node(data)\n        if not self.head:\n            self.head = new_node\n            return\n        current = self.head\n        while current.next:\n            current = current.next\n        current.next = new_node\n\nAlso implemented doubly linked list with prev and next pointers.",
        "Implemented both singly and doubly linked lists. For singly: each node has data and next pointer. For doubly: each node has data, next, and prev pointers. Tested with insert, delete, and traverse operations. Time complexity: O(1) for insert at head, O(n) for search.",
    ],
}

submissions_added = 0
for hw in hw_ids:
    cls = hw["class"]
    subj = hw["subject"]
    sids = class_students.get(cls, [])
    answers = sample_answers.get(subj, ["Completed the homework as assigned. All problems solved."])
    for i, sid in enumerate(sids[:3]):  # max 3 submissions per homework
        ans = answers[i % len(answers)]
        try:
            c.execute("INSERT OR IGNORE INTO hw_submissions(homework_id,student_id,answer_text) VALUES(?,?,?)",
                      (hw["id"], sid, ans))
            submissions_added += 1
        except Exception:
            pass

# Grade some submissions
c.execute("UPDATE hw_submissions SET marks=8, feedback='Excellent work! Very detailed.', graded=1 WHERE id=1")
c.execute("UPDATE hw_submissions SET marks=7, feedback='Good effort. Check formula in Q3.', graded=1 WHERE id=2")
c.execute("UPDATE hw_submissions SET marks=9, feedback='Outstanding! Perfect solution.', graded=1 WHERE id=3")
c.commit()
print(f"Homework submissions seeded: {submissions_added}")

c.close()

print("\n" + "="*55)
print("🎉  EduPortal Demo Data Ready!")
print("="*55)
print("\n🏫 INSTITUTES:")
for name,email,_,_,itype,pw in institutes:
    print(f"   {itype.upper():10s}  {email:30s}  pw: {pw}")
print("\n👨‍🏫 TEACHERS (all approved):")
for _,name,email,_,subj,cls,pw in teachers_data:
    print(f"   {name:22s}  {email:28s}  pw: {pw}")
print("\n👨‍🎓 STUDENTS (approved):")
for iidx,name,email,_,cls,roll,pw,appr in students_data:
    if appr:
        print(f"   {name:20s}  Class {cls:6s}  {email:28s}  pw: {pw}")
print("\n⚠️  Pending: pending@student.com / pending123")
print("="*55)

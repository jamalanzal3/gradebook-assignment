import shlex
import db_manager
import mysql.connector

active_class_id = None
active_class_name = "None"

def main():
    global active_class_id, active_class_name
    print("--- Python Grading System Started ---")

    while True:
        try:
            user_input = input(f"[{active_class_name}] > ").strip()
            if not user_input: continue

            parts = shlex.split(user_input)
            command = parts[0].lower()

            if command == "exit": break

            elif command == "new-class":      handle_new_class(parts)
            elif command == "list-classes":   handle_list_classes()
            elif command == "select-class":   handle_select_class(parts)
            elif command == "show-class":     handle_show_class()

            elif command == "add-category":   handle_add_category(parts)
            elif command == "show-categories":handle_show_categories()
            elif command == "add-assignment": handle_add_assignment(parts)
            elif command == "show-assignment":handle_show_assignments()

            elif command == "add-student":    handle_add_student(parts)
            elif command == "show-students":  handle_show_students(parts)
            elif command == "grade":          handle_grade(parts)

            elif command == "student-grades": handle_student_grades(parts)
            elif command == "gradebook":      handle_gradebook()

            else: print(f"Unknown command: {command}")

        except Exception as e:
            print(f"Error: {e}")

# --- HELPERS ---

def _require_class():
    if not active_class_id:
        print("No active class. Use select-class first.")
        return False
    return True

# --- CLASS MANAGEMENT ---

def handle_new_class(parts):
    if len(parts) < 5:
        print("Usage: new-class CourseNumber Term Section Description")
        return
    conn = db_manager.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO class (course_number, term, section, description) VALUES (%s, %s, %s, %s)",
        (parts[1], parts[2], int(parts[3]), parts[4])
    )
    conn.commit()
    print("Class created.")
    conn.close()

def handle_list_classes():
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.course_number, c.term, c.section, c.description, COUNT(e.student_id) as count
        FROM class c LEFT JOIN enrollment e ON c.id = e.class_id
        GROUP BY c.id
        ORDER BY c.term DESC, c.course_number, c.section
    """)
    rows = cursor.fetchall()
    if not rows:
        print("No classes found.")
    for row in rows:
        print(f"{row['course_number']} {row['term']} Sec {row['section']}: {row['description']} ({row['count']} students)")
    conn.close()

def handle_select_class(parts):
    global active_class_id, active_class_name
    if len(parts) < 2:
        print("Usage: select-class CourseNumber [Term [Section]]")
        return
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)

    sql = "SELECT id, course_number, term, section FROM class WHERE course_number = %s"
    params = [parts[1]]

    if len(parts) >= 3:
        sql += " AND term = %s"
        params.append(parts[2])
    if len(parts) >= 4:
        sql += " AND section = %s"
        params.append(int(parts[3]))
    else:
        sql += " ORDER BY term DESC, section ASC"

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("No class found.")
    elif len(rows) > 1:
        print("Multiple sections found. Be more specific (add term or section number).")
        for r in rows:
            print(f"  {r['course_number']} {r['term']} Sec {r['section']}")
    else:
        active_class_id = rows[0]['id']
        active_class_name = f"{rows[0]['course_number']} {rows[0]['term']} Sec {rows[0]['section']}"
        print(f"Activated: {active_class_name}")

def handle_show_class():
    if not _require_class(): return
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.course_number, c.term, c.section, c.description, COUNT(e.student_id) as count
        FROM class c LEFT JOIN enrollment e ON c.id = e.class_id
        WHERE c.id = %s GROUP BY c.id
    """, (active_class_id,))
    row = cursor.fetchone()
    if row:
        print(f"Course:      {row['course_number']}")
        print(f"Term:        {row['term']}")
        print(f"Section:     {row['section']}")
        print(f"Description: {row['description']}")
        print(f"Students:    {row['count']}")
    conn.close()

# --- CATEGORY & ASSIGNMENT MANAGEMENT ---

def handle_add_category(parts):
    if len(parts) < 3:
        print("Usage: add-category Name Weight")
        return
    if not _require_class(): return
    conn = db_manager.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO category (name, weight, class_id) VALUES (%s, %s, %s)",
        (parts[1], float(parts[2]), active_class_id)
    )
    conn.commit()
    print("Category added.")
    conn.close()

def handle_show_categories():
    if not _require_class(): return
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT name, weight FROM category WHERE class_id = %s ORDER BY id", (active_class_id,))
    rows = cursor.fetchall()
    if not rows:
        print("No categories found.")
        conn.close()
        return
    total_w = sum(r['weight'] for r in rows)
    for row in rows:
        scaled = (row['weight'] / total_w * 100) if total_w > 0 else 0
        print(f"  {row['name']}: {row['weight']} (scaled: {scaled:.2f}%)")
    conn.close()

def handle_add_assignment(parts):
    if len(parts) < 5:
        print("Usage: add-assignment Name Category Description Points")
        return
    if not _require_class(): return
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id FROM category WHERE name = %s AND class_id = %s", (parts[2], active_class_id))
    cat = cursor.fetchone()
    if not cat:
        print(f"Category '{parts[2]}' not found.")
        conn.close()
        return

    # Enforce: no two assignments in the same class can share a name
    cursor.execute("""
        SELECT a.id FROM assignment a JOIN category c ON a.category_id = c.id
        WHERE a.name = %s AND c.class_id = %s
    """, (parts[1], active_class_id))
    if cursor.fetchone():
        print(f"Error: Assignment '{parts[1]}' already exists in this class.")
        conn.close()
        return

    cursor.execute(
        "INSERT INTO assignment (name, description, point_value, category_id, class_id) VALUES (%s, %s, %s, %s, %s)",
        (parts[1], parts[3], int(parts[4]), cat['id'], active_class_id)
    )
    conn.commit()
    print("Assignment added.")
    conn.close()

def handle_show_assignments():
    if not _require_class(): return
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.name as cat, a.name, a.point_value FROM category c
        LEFT JOIN assignment a ON c.id = a.category_id
        WHERE c.class_id = %s ORDER BY c.id, a.id
    """, (active_class_id,))
    last_cat = None
    found_any = False
    for row in cursor.fetchall():
        if row['cat'] != last_cat:
            print(f"\n[{row['cat']}]")
            last_cat = row['cat']
            found_any = True
        if row['name']:
            print(f"  {row['name']} ({row['point_value']}pts)")
    if not found_any:
        print("No categories found.")
    conn.close()

# --- STUDENT MANAGEMENT ---

def handle_add_student(parts):
    if not _require_class(): return
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)

    if len(parts) == 2:
        # Enroll-only: student must already exist
        username = parts[1]
        cursor.execute("SELECT student_id FROM student WHERE username = %s", (username,))
        if not cursor.fetchone():
            print(f"Error: Student '{username}' not found.")
            conn.close()
            return

    elif len(parts) >= 4:
        # Full add: create or update student, then enroll
        username, sid = parts[1], parts[2]
        last = parts[3]
        first = parts[4] if len(parts) >= 5 else ""
        full_name = f"{first} {last}".strip() if first else last

        cursor.execute("SELECT full_name FROM student WHERE username = %s", (username,))
        row = cursor.fetchone()
        if row:
            if row['full_name'].lower() != full_name.lower():
                print(f"Warning: Updating name from '{row['full_name']}' to '{full_name}'")
                cursor.execute("UPDATE student SET full_name = %s WHERE username = %s", (full_name, username))
                conn.commit()
        else:
            cursor.execute(
                "INSERT INTO student (username, student_id_val, full_name) VALUES (%s, %s, %s)",
                (username, sid, full_name)
            )
            conn.commit()

    else:
        print("Usage: add-student username  OR  add-student username studentid Last [First]")
        conn.close()
        return

    # Check for duplicate enrollment before inserting
    cursor.execute("""
        SELECT 1 FROM enrollment e JOIN student s ON e.student_id = s.student_id
        WHERE s.username = %s AND e.class_id = %s
    """, (username, active_class_id))
    if cursor.fetchone():
        print(f"Student '{username}' is already enrolled in this class.")
        conn.close()
        return

    cursor.execute("""
        INSERT INTO enrollment (student_id, class_id)
        SELECT student_id, %s FROM student WHERE username = %s
    """, (active_class_id, username))
    conn.commit()
    print(f"Enrolled: {username}")
    conn.close()

def handle_show_students(parts):
    if not _require_class(): return
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """
        SELECT s.username, s.student_id_val, s.full_name
        FROM student s JOIN enrollment e ON s.student_id = e.student_id
        WHERE e.class_id = %s
    """
    params = [active_class_id]
    if len(parts) == 2:
        sql += " AND (s.username LIKE %s OR s.full_name LIKE %s)"
        q = f"%{parts[1]}%"
        params.extend([q, q])
    sql += " ORDER BY s.full_name"
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    if not rows:
        print("No students found.")
    else:
        for row in rows:
            print(f"{row['username']:<15} {row['student_id_val']:<10} {row['full_name']}")
    conn.close()

def handle_grade(parts):
    if len(parts) < 4:
        print("Usage: grade AssignmentName Username Points")
        return
    if not _require_class(): return
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT a.id, a.point_value FROM assignment a
        JOIN category c ON a.category_id = c.id
        WHERE a.name = %s AND c.class_id = %s
    """, (parts[1], active_class_id))
    assign = cursor.fetchone()
    if not assign:
        print(f"Assignment '{parts[1]}' not found.")
        conn.close()
        return

    cursor.execute("SELECT student_id FROM student WHERE username = %s", (parts[2],))
    student = cursor.fetchone()
    if not student:
        print(f"Student '{parts[2]}' not found.")
        conn.close()
        return

    score = int(parts[3])
    if score > assign['point_value']:
        print(f"Warning: Score {score} exceeds max {assign['point_value']}")

    cursor.execute("""
        INSERT INTO grade (student_id, assignment_id, points) VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE points = VALUES(points)
    """, (student['student_id'], assign['id'], score))
    conn.commit()
    print("Grade updated.")
    conn.close()

# --- GRADE REPORTING ---

def handle_student_grades(parts):
    if len(parts) < 2:
        print("Usage: student-grades username")
        return
    if not _require_class(): return
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT student_id FROM student WHERE username = %s", (parts[1],))
    student = cursor.fetchone()
    if not student:
        print(f"Student '{parts[1]}' not found.")
        conn.close()
        return

    cursor.execute("SELECT SUM(weight) as total_w FROM category WHERE class_id = %s", (active_class_id,))
    total_w = cursor.fetchone()['total_w'] or 1

    cursor.execute("""
        SELECT c.name as cat, c.weight, a.name as assign_name, a.point_value, g.points
        FROM category c
        JOIN assignment a ON c.id = a.category_id
        LEFT JOIN grade g ON a.id = g.assignment_id AND g.student_id = %s
        WHERE c.class_id = %s
        ORDER BY c.id, a.id
    """, (student['student_id'], active_class_id))
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("No assignments found for this class.")
        return

    # Group rows by category
    categories = {}
    cat_order = []
    for row in rows:
        cat = row['cat']
        if cat not in categories:
            categories[cat] = {'weight': row['weight'], 'assignments': []}
            cat_order.append(cat)
        categories[cat]['assignments'].append(row)

    print(f"\nGrade Report for {parts[1]}:")

    total_grade = 0.0       # weighted sum over ALL assignments (missing = 0)
    att_weighted = 0.0      # weighted sum over ATTEMPTED assignments only
    att_weight_sum = 0.0    # sum of category weights that have attempted assignments

    for cat in cat_order:
        data = categories[cat]
        scaled_w = (data['weight'] / total_w) * 100
        print(f"\n[{cat}] (Weight: {scaled_w:.2f}%)")

        # Per-category totals: treat missing grades as 0 for total, exclude for attempted
        cat_max  = sum(a['point_value'] for a in data['assignments'])
        cat_pts  = sum(a['points'] or 0  for a in data['assignments'])
        att_max  = sum(a['point_value']  for a in data['assignments'] if a['points'] is not None)
        att_pts  = sum(a['points']       for a in data['assignments'] if a['points'] is not None)

        for a in data['assignments']:
            pts = a['points']
            print(f"  {a['assign_name']}: {pts if pts is not None else '--'}/{a['point_value']}")

        if cat_max > 0:
            cat_score = cat_pts / cat_max
            total_grade += cat_score * scaled_w
            print(f"  Subtotal: {cat_pts}/{cat_max} = {cat_score*100:.1f}%  ({cat_score * scaled_w:.2f}% of total)")

        if att_max > 0:
            att_weighted  += (att_pts / att_max) * data['weight']
            att_weight_sum += data['weight']

    att_grade = (att_weighted / att_weight_sum * 100) if att_weight_sum > 0 else 0.0

    print(f"\nTOTAL GRADE:     {total_grade:.2f}%  (missing assignments count as 0)")
    print(f"ATTEMPTED GRADE: {att_grade:.2f}%  (only graded assignments)")

def handle_gradebook():
    if not _require_class(): return
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)

    # First aggregate per student per category, then compute weighted grades across categories.
    # This correctly applies category weights: score = (cat_pts / cat_max) per category,
    # not per individual assignment, so point values within a category are respected.
    sql = """
        WITH cat_scores AS (
            SELECT
                s.student_id, s.username, s.student_id_val, s.full_name,
                c.weight,
                SUM(IFNULL(g.points, 0))                                              AS cat_pts,
                SUM(a.point_value)                                                    AS cat_max,
                SUM(CASE WHEN g.points IS NOT NULL THEN a.point_value ELSE 0 END)     AS att_max,
                SUM(CASE WHEN g.points IS NOT NULL THEN g.points        ELSE 0 END)   AS att_pts
            FROM student s
            JOIN enrollment e ON s.student_id = e.student_id
            JOIN category   c ON e.class_id    = c.class_id
            JOIN assignment a ON c.id          = a.category_id
            LEFT JOIN grade g ON s.student_id  = g.student_id AND a.id = g.assignment_id
            WHERE e.class_id = %s
            GROUP BY s.student_id, s.username, s.student_id_val, s.full_name, c.id, c.weight
        ),
        total_weight AS (
            SELECT SUM(weight) AS total_w FROM category WHERE class_id = %s
        )
        SELECT
            cs.username, cs.student_id_val, cs.full_name,
            SUM(CASE WHEN cs.cat_max > 0
                     THEN (cs.cat_pts / cs.cat_max) * cs.weight ELSE 0 END)
              / NULLIF(tw.total_w, 0) * 100                                           AS total_score,
            NULLIF(SUM(CASE WHEN cs.att_max > 0
                            THEN (cs.att_pts / cs.att_max) * cs.weight ELSE 0 END), 0)
              / NULLIF(SUM(CASE WHEN cs.att_max > 0 THEN cs.weight ELSE 0 END), 0) * 100
                                                                                      AS attempted_score
        FROM cat_scores cs
        CROSS JOIN total_weight tw
        GROUP BY cs.student_id, cs.username, cs.student_id_val, cs.full_name, tw.total_w
        ORDER BY cs.full_name
    """
    cursor.execute(sql, (active_class_id, active_class_id))
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("No students enrolled.")
        return

    print(f"\n{'Username':<15} {'ID':<10} {'Name':<22} {'Total':>8} {'Attempted':>10}")
    print("-" * 70)
    for r in rows:
        total = r['total_score']    or 0.0
        att   = r['attempted_score'] or 0.0
        print(f"{r['username']:<15} {r['student_id_val']:<10} {r['full_name']:<22} {total:>7.2f}% {att:>9.2f}%")

if __name__ == "__main__":
    main()

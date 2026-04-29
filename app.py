import shlex
import db_manager
import mysql.connector

# Global variables to track state
active_class_id = None
active_class_name = "None"

def main():
    global active_class_id, active_class_name
    print("--- Python Grading System Started ---")
    
    while True:
        try:
            user_input = input(f"[{active_class_name}] > ").strip()
            if not user_input: continue
            
            # shlex.split handles to quotes automatically 
            parts = shlex.split(user_input)
            command = parts[0].lower()

            if command == "exit": break
            
            # --- Class Management ---
            elif command == "new-class": handle_new_class(parts)
            elif command == "list-classes": handle_list_classes()
            elif command == "select-class": handle_select_class(parts)
            elif command == "show-class": print(f"Active: {active_class_name}") # FIXED
            
            # --- Category & Assignment Management ---
            elif command == "add-category": handle_add_category(parts)
            elif command == "show-categories": handle_show_categories()
            elif command == "add-assignment": handle_add_assignment(parts)
            elif command == "show-assignment": handle_show_assignments()
            
            # --- Student Management ---
            elif command == "add-student": handle_add_student(parts)
            elif command == "show-students": handle_show_students(parts)
            elif command == "grade": handle_grade(parts)
            
            # --- Grade Reporting ---
            elif command == "student-grades": handle_student_grades(parts)
            elif command == "gradebook": handle_gradebook()
            
            else: print(f"Unknown command: {command}")

        except Exception as e:
            print(f"Error: {e}")

# --- IMPLEMENTATIONS ---

def handle_new_class(parts):
    conn = db_manager.get_connection()
    cursor = conn.cursor()
    sql = "INSERT INTO class (course_number, term, section, description) VALUES (%s, %s, %s, %s)"
    cursor.execute(sql, (parts[1], parts[2], parts[3], parts[4]))
    conn.commit()
    print("Class created.")
    conn.close()

def handle_list_classes():
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """
        SELECT c.course_number, c.term, c.section, COUNT(e.student_id) as count 
        FROM class c LEFT JOIN enrollment e ON c.id = e.class_id GROUP BY c.id
    """
    cursor.execute(sql)
    for row in cursor.fetchall():
        print(f"{row['course_number']} {row['term']} {row['section']} ({row['count']} students)")
    conn.close()

def handle_select_class(parts):
    global active_class_id, active_class_name
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Requirement: "selects the only section in the most recent term"
    sql = "SELECT id, course_number, term FROM class WHERE course_number = %s"
    params = [parts[1]]
    
    if len(parts) >= 3:
        sql += " AND term = %s"
        params.append(parts[2])
    if len(parts) == 4:
        sql += " AND section = %s"
        params.append(parts[3])
    else:
        sql += " ORDER BY term DESC, section ASC"
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    
    if not rows: print("No class found.")
    elif len(rows) > 1 and len(parts) < 4: print("Multiple sections found. Be specific.")
    else:
        active_class_id = rows[0]['id']
        active_class_name = f"{rows[0]['course_number']} {rows[0]['term']}"
        print(f"Activated: {active_class_name}")
    conn.close()

def handle_add_category(parts):
    conn = db_manager.get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO category (name, weight, class_id) VALUES (%s, %s, %s)", 
                   (parts[1], float(parts[2]), active_class_id))
    conn.commit()
    print("Category added.")
    conn.close()

def handle_show_categories():
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT name, weight FROM category WHERE class_id = %s", (active_class_id,))
    for row in cursor.fetchall():
        print(f"{row['name']}: {row['weight']}%")
    conn.close()

def handle_add_assignment(parts):
    # Requirement: add-assignment name Category Description points
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id FROM category WHERE name = %s AND class_id = %s", (parts[2], active_class_id))
    cat = cursor.fetchone()
    if not cat: print("Category not found."); return
    
    sql = "INSERT INTO assignment (name, description, point_value, category_id) VALUES (%s, %s, %s, %s)"
    cursor.execute(sql, (parts[1], parts[3], int(parts[4]), cat['id']))
    conn.commit()
    print("Assignment added.")
    conn.close()

def handle_show_assignments():
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """
        SELECT c.name as cat, a.name, a.point_value FROM category c 
        LEFT JOIN assignment a ON c.id = a.category_id WHERE c.class_id = %s ORDER BY c.id
    """
    cursor.execute(sql, (active_class_id,))
    last_cat = ""
    for row in cursor.fetchall():
        if row['cat'] != last_cat:
            print(f"[{row['cat']}]")
            last_cat = row['cat']
        if row['name']: print(f"  {row['name']} ({row['point_value']}pts)")
    conn.close()

def handle_add_student(parts):
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    if len(parts) == 2: # enroll only
        username = parts[1]
    else: # full add
        username, sid = parts[1], parts[2]
        full_name = f"{parts[4]} {parts[3]}" if len(parts) >= 5 else parts[3]
        
        cursor.execute("SELECT full_name FROM student WHERE username = %s", (username,))
        row = cursor.fetchone()
        if row:
            if row['full_name'].lower() != full_name.lower():
                print(f"Warning: Name mismatch. Updating name to: {full_name}")
                cursor.execute("UPDATE student SET full_name = %s WHERE username = %s", (full_name, username))
        else:
            cursor.execute("INSERT INTO student (username, student_id_val, full_name) VALUES (%s, %s, %s)", 
                           (username, sid, full_name))
    try:
        cursor.execute("INSERT INTO enrollment (student_id, class_id) SELECT student_id, %s FROM student WHERE username = %s", 
                       (active_class_id, username))
        conn.commit()
        print(f"Enrolled: {username}")
    except: print("Enrollment failed (already enrolled or student missing).")
    conn.close()

def handle_show_students(parts):
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    sql = "SELECT s.username, s.full_name FROM student s JOIN enrollment e ON s.student_id = e.student_id WHERE e.class_id = %s"
    params = [active_class_id]
    if len(parts) == 2:
        sql += " AND (s.username LIKE %s OR s.full_name LIKE %s)"
        q = f"%{parts[1]}%"
        params.extend([q, q])
    cursor.execute(sql, params)
    for row in cursor.fetchall(): print(f"{row['username']}: {row['full_name']}")
    conn.close()

def handle_grade(parts):
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT a.id, a.point_value FROM assignment a JOIN category c ON a.category_id = c.id WHERE a.name = %s AND c.class_id = %s", (parts[1], active_class_id))
    assign = cursor.fetchone()
    if not assign: print("Assignment not found."); return
    
    score = int(parts[3])
    if score > assign['point_value']: print(f"Warning: Score {score} exceeds max {assign['point_value']}")
    
    sql = """
        INSERT INTO grade (student_id, assignment_id, points) 
        SELECT s.student_id, %s, %s FROM student s WHERE s.username = %s 
        ON DUPLICATE KEY UPDATE points = VALUES(points)
    """
    cursor.execute(sql, (assign['id'], score, parts[2]))
    conn.commit()
    print("Grade updated.")
    conn.close()

def handle_student_grades(parts):
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """
        SELECT c.name as cat, c.weight, a.name as assign, a.point_value, g.points, 
        (c.weight / (SELECT SUM(weight) FROM category WHERE class_id = %s)) * 100 as scaled_w 
        FROM category c JOIN assignment a ON c.id = a.category_id 
        LEFT JOIN grade g ON a.id = g.assignment_id AND g.student_id = (SELECT student_id FROM student WHERE username = %s) 
        WHERE c.class_id = %s ORDER BY c.id
    """
    cursor.execute(sql, (active_class_id, parts[1], active_class_id))
    last_cat, total_p, total_max, att_p, att_max = "", 0, 0, 0, 0
    print(f"\nReport for {parts[1]}:")
    for row in cursor.fetchall():
        if row['cat'] != last_cat:
            print(f"\n[{row['cat']}] (Weight: {row['scaled_w']:.2f}%)")
            last_cat = row['cat']
        pts = row['points']
        print(f"  {row['assign']}: {pts if pts is not None else '--'}/{row['point_value']}")
        total_max += row['point_value']; total_p += (pts or 0)
        if pts is not None: att_max += row['point_value']; att_p += pts
    
    if total_max > 0:
        print(f"\nTOTAL GRADE: {(total_p/total_max)*100:.2f}% | ATTEMPTED: {(att_p/att_max if att_max > 0 else 0)*100:.2f}%")
    conn.close()

def handle_gradebook():
    conn = db_manager.get_connection()
    cursor = conn.cursor(dictionary=True)
    sql = """
        SELECT s.username, s.student_id_val, s.full_name, 
          SUM((IFNULL(g.points, 0) / a.point_value) * (c.weight / (SELECT SUM(weight) FROM category WHERE class_id = %s))) as total_score, 
          SUM(CASE WHEN g.points IS NOT NULL THEN (g.points / a.point_value) * c.weight ELSE 0 END) / 
          NULLIF(SUM(CASE WHEN g.points IS NOT NULL THEN c.weight ELSE 0 END), 0) * 100 as attempted_score 
        FROM student s 
        JOIN enrollment e ON s.student_id = e.student_id 
        JOIN category c ON e.class_id = c.class_id 
        JOIN assignment a ON c.id = a.category_id 
        LEFT JOIN grade g ON s.student_id = g.student_id AND a.id = g.assignment_id 
        WHERE e.class_id = %s 
        GROUP BY s.student_id
    """
    cursor.execute(sql, (active_class_id, active_class_id))
    print(f"\n{'Username':<12} {'ID':<8} {'Name':<20} {'Total':<10} {'Attempted':<10}")
    print("-" * 65)
    for r in cursor.fetchall():
        total = r['total_score'] * 100
        att = r['attempted_score'] or 0.0
        print(f"{r['username']:<12} {r['student_id_val']:<8} {r['full_name']:<20} {total:>7.2f}% {att:>9.2f}%")
    conn.close()

if __name__ == "__main__":
    main()
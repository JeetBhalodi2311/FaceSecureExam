import sqlite3
import numpy as np
import io

DB_NAME = "exam_system.db"

def adapt_array(arr):
    out = io.BytesIO()
    np.save(out, arr)
    out.seek(0)
    return sqlite3.Binary(out.read())

def convert_array(text):
    out = io.BytesIO(text)
    out.seek(0)
    return np.load(out)

# Register adapter
sqlite3.register_adapter(np.ndarray, adapt_array)
sqlite3.register_converter("ARRAY", convert_array)

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Users table - Add password if not exists
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT,
                    full_name TEXT NOT NULL,
                    face_embedding ARRAY NOT NULL,
                    role TEXT DEFAULT 'student'
                 )''')
    
    # Check if password column exists (migration)
    try:
        c.execute("SELECT password FROM users LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE users ADD COLUMN password TEXT")
        conn.commit()

    # Check if role column exists (migration)
    try:
        c.execute("SELECT role FROM users LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'student'")
        conn.commit()
    
    # Questions table
    c.execute('''CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_text TEXT NOT NULL,
                    option_a TEXT NOT NULL,
                    option_b TEXT NOT NULL,
                    option_c TEXT NOT NULL,
                    option_d TEXT NOT NULL,
                    correct_answer TEXT NOT NULL
                 )''')
    
    # Exam results table
    c.execute('''CREATE TABLE IF NOT EXISTS exam_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    score INTEGER,
                    status TEXT,
                    verification_distance REAL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                 )''')
    # Check if total_questions column exists (migration)
    try:
        c.execute("SELECT total_questions FROM exam_results LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE exam_results ADD COLUMN total_questions INTEGER DEFAULT 5")
        conn.commit()

    # Check if grade column exists (migration)
    try:
        c.execute("SELECT grade FROM exam_results LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE exam_results ADD COLUMN grade TEXT")
        conn.commit()

    # Check if pass_fail column exists (migration)
    try:
        c.execute("SELECT pass_fail FROM exam_results LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE exam_results ADD COLUMN pass_fail TEXT")
        conn.commit()

    # Check if subject column exists in questions (migration)
    try:
        c.execute("SELECT subject FROM questions LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE questions ADD COLUMN subject TEXT DEFAULT 'General'")
        conn.commit()

    # Check if subject column exists in exam_results (migration)
    try:
        c.execute("SELECT subject FROM exam_results LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE exam_results ADD COLUMN subject TEXT DEFAULT 'General'")
        conn.commit()

    # Subjects table
    c.execute('''CREATE TABLE IF NOT EXISTS subjects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL
                 )''')
    
    # Seed initial subjects if empty
    c.execute("SELECT COUNT(*) FROM subjects")
    if c.fetchone()[0] == 0:
        initial_subjects = ['Python', 'Java', 'Mathematics', 'Science']
        for sub in initial_subjects:
            c.execute("INSERT OR IGNORE INTO subjects (name) VALUES (?)", (sub,))

    # Check if question_count column exists in subjects (migration)
    try:
        c.execute("SELECT question_count FROM subjects LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE subjects ADD COLUMN question_count INTEGER DEFAULT 5")
        conn.commit()

    conn.commit()
    conn.close()

def add_user(username, password, full_name, embedding, role='student'):
    try:
        conn = sqlite3.connect(DB_NAME, detect_types=sqlite3.PARSE_DECLTYPES)
        c = conn.cursor()
        c.execute("INSERT INTO users (username, password, full_name, face_embedding, role) VALUES (?, ?, ?, ?, ?)",
                  (username, password, full_name, embedding, role))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def get_user_by_username(username):
    conn = sqlite3.connect(DB_NAME, detect_types=sqlite3.PARSE_DECLTYPES)
    c = conn.cursor()
    c.execute("SELECT id, username, password, full_name, face_embedding, role FROM users WHERE username=?", (username,))
    user = c.fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = sqlite3.connect(DB_NAME, detect_types=sqlite3.PARSE_DECLTYPES)
    c = conn.cursor()
    c.execute("SELECT id, username, password, full_name, face_embedding, role FROM users WHERE id=?", (user_id,))
    user = c.fetchone()
    conn.close()
    return user

def save_exam_result(user_id, score, status, distance, total_questions=5, grade=None, pass_fail=None, subject='Python'):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO exam_results (user_id, score, status, verification_distance, total_questions, grade, pass_fail, subject) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
              (user_id, score, status, distance, total_questions, grade, pass_fail, subject))
    conn.commit()
    last_id = c.lastrowid
    conn.close()
    return last_id

def get_exam_results_by_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # Access columns by name
    c = conn.cursor()
    c.execute("SELECT * FROM exam_results WHERE user_id=? ORDER BY timestamp DESC", (user_id,))
    results = [dict(row) for row in c.fetchall()]
    conn.close()
    return results

# --- Question Bank Functions ---

def add_question(question, opt_a, opt_b, opt_c, opt_d, correct, subject='Python'):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO questions (question_text, option_a, option_b, option_c, option_d, correct_answer, subject) VALUES (?, ?, ?, ?, ?, ?, ?)",
              (question, opt_a, opt_b, opt_c, opt_d, correct, subject))
    conn.commit()
    conn.close()

def get_all_questions():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM questions ORDER BY id DESC")
    questions = [dict(row) for row in c.fetchall()]
    conn.close()
    return questions

def delete_question(q_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM questions WHERE id=?", (q_id,))
    conn.commit()
    conn.close()

def update_question(q_id, question, opt_a, opt_b, opt_c, opt_d, correct, subject='Python'):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""UPDATE questions 
                 SET question_text=?, option_a=?, option_b=?, option_c=?, option_d=?, correct_answer=?, subject=? 
                 WHERE id=?""",
              (question, opt_a, opt_b, opt_c, opt_d, correct, subject, q_id))
    conn.commit()
    conn.close()

def get_random_questions(limit=5, subject=None):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    if subject and subject != 'All':
        c.execute("SELECT * FROM questions WHERE subject=? ORDER BY RANDOM() LIMIT ?", (subject, limit))
    else:
        c.execute("SELECT * FROM questions ORDER BY RANDOM() LIMIT ?", (limit,))
    questions = [dict(row) for row in c.fetchall()]
    conn.close()
    return questions

def get_all_subjects():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("SELECT id, name, question_count FROM subjects ORDER BY name ASC")
        subjects = [dict(id=row[0], name=row[1], question_count=row[2]) for row in c.fetchall()]
    except sqlite3.OperationalError:
        # Fallback if column doesn't exist yet (though init_db should catch it)
        c.execute("SELECT id, name FROM subjects ORDER BY name ASC")
        subjects = [dict(id=row[0], name=row[1], question_count=5) for row in c.fetchall()]
    conn.close()
    return subjects

def add_subject(name, count=5):
    try:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO subjects (name, question_count) VALUES (?, ?)", (name, count))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def update_subject_count(s_id, count):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE subjects SET question_count=? WHERE id=?", (count, s_id))
    conn.commit()
    conn.close()

def get_subject_config(name):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("SELECT question_count FROM subjects WHERE name=?", (name,))
        res = c.fetchone()
        count = res[0] if res else 5
    except:
        count = 5
    conn.close()
    return count

def delete_subject(s_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM subjects WHERE id=?", (s_id,))
    conn.commit()
    conn.close()

# --- Admin Functions ---

def get_all_users():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT id, username, full_name, role FROM users ORDER BY id DESC")
    users = [dict(row) for row in c.fetchall()]
    conn.close()
    return users

def delete_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE id=?", (user_id,))
    c.execute("DELETE FROM exam_results WHERE user_id=?", (user_id,)) # Cascade delete results
    conn.commit()
    conn.close()

def get_all_exam_results():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    # Join with users to get names
    c.execute('''
        SELECT e.*, u.full_name, u.username 
        FROM exam_results e 
        JOIN users u ON e.user_id = u.id 
        ORDER BY e.timestamp DESC
    ''')
    results = [dict(row) for row in c.fetchall()]
    conn.close()
    return results

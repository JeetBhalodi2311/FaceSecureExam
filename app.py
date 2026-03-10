

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
import os
from datetime import datetime
import base64
import numpy as np
import cv2
from werkzeug.security import generate_password_hash, check_password_hash
from authlib.integrations.flask_client import OAuth
from dotenv import load_dotenv
import db_manager
import face_verify
import sqlite3

# Load environment variables from .env file
load_dotenv()

# ALLOW HTTP FOR LOCALHOST (Fixes "Insecure Transport" errors) - MUST BE SET EARLY
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_demo'

# Session Config for Localhost Development
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# Google OAuth Config - REPLACE WITH YOUR KEYS
app.config['GOOGLE_CLIENT_ID'] = os.environ.get('GOOGLE_CLIENT_ID', 'YOUR_GOOGLE_CLIENT_ID')
app.config['GOOGLE_CLIENT_SECRET'] = os.environ.get('GOOGLE_CLIENT_SECRET', 'YOUR_GOOGLE_CLIENT_SECRET')

oauth = OAuth(app)
google = oauth.register(
    name='google',
    client_id=app.config['GOOGLE_CLIENT_ID'],
    client_secret=app.config['GOOGLE_CLIENT_SECRET'],
    access_token_url='https://accounts.google.com/o/oauth2/token',
    access_token_params=None,
    authorize_url='https://accounts.google.com/o/oauth2/auth',
    authorize_params=None,
    api_base_url='https://www.googleapis.com/oauth2/v1/',
    userinfo_endpoint='https://openidconnect.googleapis.com/v1/userinfo',  # This is only for OpenID Connect compliant servers
    client_kwargs={'scope': 'email profile'},
)

# Initialize DB
db_manager.init_db()

@app.template_filter('format_date')
def format_date(value):
    if not value: return ""
    try:
        # Expected format from SQLite: YYYY-MM-DD HH:MM:SS
        dt = datetime.strptime(str(value), '%Y-%m-%d %H:%M:%S')
        # Format: 15 Jan 2026
        return f"{dt.day} {dt.strftime('%b')} {dt.year}"
    except ValueError:
        return value

@app.before_request
def ensure_localhost():
    """Force usage of localhost instead of 127.0.0.1 to match Google Redirect URI"""
    if '127.0.0.1' in request.host:
        target = request.url.replace('127.0.0.1', 'localhost')
        return redirect(target, code=301)

@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('home'))
    
    # Fetch results
    results = db_manager.get_exam_results_by_user(session['user_id'])
    
    # Defensive cleaning of subject names
    import ast
    import html
    for r in results:
        s = r.get('subject')
        if s and isinstance(s, str) and ('{' in s or '&#' in s):
            try:
                # Unescape HTML entities if present
                s_clean = html.unescape(s)
                if s_clean.startswith('{'):
                    s_dict = ast.literal_eval(s_clean)
                    if isinstance(s_dict, dict) and 'name' in s_dict:
                        r['subject'] = s_dict['name']
            except:
                pass


    # Calculate Subject Stats for Graph & Display
    subject_stats = {}
    for r in results:
        sub = r['subject']
        if sub not in subject_stats:
            subject_stats[sub] = {
                'highest_score': r['score'],
                'total_attempts': 1,
                'latest_score': r['score'], # Results are ordered by desc timestamp
                'total_questions': r['total_questions'],
                'latest_grade': r['grade']
            }
        else:
            stats = subject_stats[sub]
            stats['total_attempts'] += 1
            if r['score'] > stats['highest_score']:
                stats['highest_score'] = r['score']

    subjects = db_manager.get_all_subjects()
    return render_template('dashboard.html', results=results, subjects=subjects, subject_stats=subject_stats)

@app.route('/register_page')
def register_page():
    return render_template('register.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username')
    password = request.form.get('password')
    role = request.form.get('role') # 'student' or 'staff' (which maps to 'admin' in DB usually, but let's check)
    
    # Map 'staff' to 'admin' if that's how we stored it, or keep 'staff'.
    # In db_manager.add_user, we default to 'student'.
    # In register_user, we pass 'admin' if selected.
    # In index.html, the value is 'staff' or 'student'.
    # Let's standardize. If index.html sends 'staff', we should probably check against 'admin' or 'staff'.
    # The user requested "admin register login page is include", implying 'admin'.
    # However, index.html has value="staff". I should probably change index.html to value="admin" or handle mapping here.
    # Let's assume 'staff' in UI means 'admin' in DB for now, or just check what's in DB.
    
    user = db_manager.get_user_by_username(username)
    
    if user:
        # User tuple: (id, username, password_hash, full_name, embedding, role)
        # Check password
        stored_password = user[2]
        stored_role = user[5]
        
        # Role Verification
        # If user selected 'staff' but is 'student', deny.
        # If user selected 'student' but is 'admin', maybe allow? Or deny?
        # Let's enforce strict matching for better security/UX.
        
        target_role = 'admin' if role == 'staff' else role
        
        if stored_role != target_role:
             flash(f'Invalid role selected. You are registered as {stored_role}.', 'error')
             return redirect(url_for('home'))

        if stored_password and check_password_hash(stored_password, password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['full_name'] = user[3]
            session['role'] = stored_role
            
            if stored_role == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        elif stored_password is None:
             # Legacy user without password or Google User
             flash('Please login with the method you registered with (Face/Google).', 'error')
             return redirect(url_for('home'))
        else:
            flash('Invalid password.', 'error')
            return redirect(url_for('home'))
    else:
        flash('User not found. Please register first.', 'error')
        return redirect(url_for('home'))

@app.route('/login/google')
def google_login():
    if app.config['GOOGLE_CLIENT_ID'] == 'YOUR_GOOGLE_CLIENT_ID':
        flash('Google Login not configured. Please set GOOGLE_CLIENT_ID.', 'error')
        return redirect(url_for('home'))
    
    # FORCE the redirect URI to match exactly what is in Google Cloud Console
    # This prevents errors if you access via 127.0.0.1 but registered localhost
    redirect_uri = 'http://localhost:5000/auth/google'
    print(f"DEBUG: Sending Redirect URI to Google: {redirect_uri}")
    
    return google.authorize_redirect(redirect_uri)

@app.route('/auth/google')
def google_auth():
    try:
        token = google.authorize_access_token()
        resp = google.get('userinfo')
        user_info = resp.json()
        
        email = user_info['email']
        name = user_info['name']
        
        # Check if user exists in DB
        user = db_manager.get_user_by_username(email)
        
        if not user:
            # User doesn't exist -> Redirect to Face Registration Page
            session['google_setup_user'] = {
                'email': email,
                'name': name
            }
            return redirect(url_for('complete_registration'))
        else:
            flash(f'Welcome back, {name}!', 'status-success')
            # Log them in logic...
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['full_name'] = user[3]
            return redirect(url_for('dashboard'))
        
    except Exception as e:
        print(f"Google Auth Error: {e}")
        flash(f'Google Login Failed: {str(e)}', 'error')
        return redirect(url_for('home'))

@app.route('/complete_registration')
def complete_registration():
    if 'google_setup_user' not in session:
        return redirect(url_for('home'))
    return render_template('complete_registration.html')

@app.route('/finish_google_signup', methods=['POST'])
def finish_google_signup():
    if 'google_setup_user' not in session:
        return jsonify({'success': False, 'error': 'Session expired. Login again.'})
        
    try:
        data = request.json
        image_data = data.get('image')
        
        google_user = session['google_setup_user']
        email = google_user['email']
        name = google_user['name']
        
        # Process Image
        header, encoded = image_data.split(",", 1)
        data = base64.b64decode(encoded)
        nparr = np.frombuffer(data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        face = face_verify.extract_face(img)
        if face is None:
            return jsonify({'success': False, 'error': 'No face detected'})
            
        embedding = face_verify.get_embedding(face)
        if embedding is None:
            return jsonify({'success': False, 'error': 'Face processing failed. Please try again.'})
        
        # Add User to DB
        db_manager.add_user(username=email, password=None, full_name=name, embedding=embedding)
        
        # Log them in
        user = db_manager.get_user_by_username(email)
        session['user_id'] = user[0]
        session['username'] = user[1]
        session['full_name'] = user[3]
        
        # Clear setup session
        session.pop('google_setup_user', None)
        
        return jsonify({'success': True})
        
    except Exception as e:
         print(f"Signup error: {e}")
         return jsonify({'success': False, 'error': str(e)})

@app.route('/verify_exam_face', methods=['POST'])
def verify_exam_face():
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
    try:
        data = request.json
        image_data = data.get('image')
        
        # Get registered user embedding
        user = db_manager.get_user_by_id(session['user_id'])
        if not user or user[4] is None:
            return jsonify({'success': False, 'error': 'No registered face ID found. Please re-register.'})
            
        registered_embedding = user[4]
        
        # Process Live Image
        header, encoded = image_data.split(",", 1)
        image_bytes = base64.b64decode(encoded)
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Verify Face
        is_verified, distance, message = face_verify.verify_user(img, registered_embedding)
        
        if is_verified:
            return jsonify({'success': True})
        else:
            return jsonify({'success': False, 'error': message})
            
    except Exception as e:
        print(f"Verification error: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route('/test_page')
def test_page():
    if 'user_id' not in session:
        return redirect(url_for('home'))
    subject = request.args.get('subject', 'General')
    return render_template('test.html', subject=subject)

@app.route('/get_questions')
def get_questions():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    subject = request.args.get('subject', 'General')
    
    # Get configured question count for this subject
    limit = db_manager.get_subject_config(subject)
    
    questions = db_manager.get_random_questions(limit=limit, subject=subject)
    # Convert to list of dicts
    q_list = []
    for q in questions:
        q_list.append({
            'id': q['id'],
            'question': q['question_text'],
            'options': {
                'a': q['option_a'],
                'b': q['option_b'],
                'c': q['option_c'],
                'd': q['option_d']
            },
            'correct': q['correct_answer'] # Sending correct answer to client for now (simplest for this architecture)
        })
    
    # If no questions in DB, return defaults (fallback)
    if not q_list:
        # Default Questions (Basic Programming)
        default_questions = [
            {
                'id': 1,
                'question': 'What is the correct syntax to output "Hello World" in Python?',
                'options': {'a': 'echo "Hello World"', 'b': 'print("Hello World")', 'c': 'p("Hello World")', 'd': 'printf("Hello World")'},
                'correct': 'b'
            },
            {
                'id': 2,
                'question': 'Which of the following is NOT a valid variable name in Python?',
                'options': {'a': 'my_var', 'b': '_myvar', 'c': '2myvar', 'd': 'myVar'},
                'correct': 'c'
            },
            {
                'id': 3,
                'question': 'How do you start a "for" loop in Python?',
                'options': {'a': 'for x in y:', 'b': 'for x in y', 'c': 'loop x in y:', 'd': 'foreach x in y'},
                'correct': 'a'
            },
            {
                'id': 4,
                'question': 'Which symbol is used for comments in Python?',
                'options': {'a': '//', 'b': '/* */', 'c': '#', 'd': '<!-- -->'},
                'correct': 'c'
            },
            {
                'id': 5,
                'question': 'What is the output of 2 ** 3 in Python?',
                'options': {'a': '6', 'b': '8', 'c': '5', 'd': '9'},
                'correct': 'b'
            }
        ]
        return jsonify(default_questions)
        
    return jsonify(q_list)

@app.route('/register_user', methods=['POST'])
def register_user():
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        full_name = data.get('full_name')
        image_data = data.get('image')
        role = data.get('role', 'student')
        secret_code = data.get('secret_code')

        # Secret code check removed as per user request
        
        # Decode image
        header, encoded = image_data.split(",", 1)
        data = base64.b64decode(encoded)
        nparr = np.frombuffer(data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Extract face and get embedding
        face = face_verify.extract_face(img)
        if face is None:
            return jsonify({'success': False, 'error': 'No face detected'})
            
        embedding = face_verify.get_embedding(face)
        if embedding is None:
            return jsonify({'success': False, 'error': 'Face processing failed. Please try again with better lighting.'})
        
        # Hash password
        hashed_pw = generate_password_hash(password) if password else None

        # Save to DB
        success = db_manager.add_user(username, hashed_pw, full_name, embedding, role)
        if success:
            return jsonify({'success': True})
        else:
            return jsonify({'success': False, 'error': 'Username already exists'})
            
    except Exception as e:
        print(f"Registration error: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/submit_test', methods=['POST'])
def submit_test():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    try:
        data = request.json
        image_data = data.get('image')
        score = data.get('score')
        total_questions = data.get('total_questions', 5)
        subject = data.get('subject', 'General')
        
        # Decode image
        header, encoded = image_data.split(",", 1)
        img_bytes = base64.b64decode(encoded)
        nparr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR) # BGR format
        
        # NOTE: face_verify.verify_user calls extract_face, which now expects BGR
        # So we do NOT convert to RGB here anymore.
        
        # Get registered user embedding
        # NOTE: Handle case where Google User might not have embedding in DB? 
        # For now, assuming only registered users can verify.
        user = db_manager.get_user_by_username(session['username'])
        if not user:
             return jsonify({'error': 'User authentication data not found', 'verified': False}), 403

        registered_embedding = user[4] # 5th element is embedding (id, user, pass, full, embed)
        
        is_verified, distance, message = face_verify.verify_user(img, registered_embedding)
        
        status = "Verified" if is_verified else "Failed"
        if message == "Multiple faces detected! Exam invalidated.":
            status = "Cheating Suspected"
        
        # Log result
        # Grade Logic (Dynamic)
        if total_questions > 0:
            percentage = (score / total_questions) * 100
        else:
            percentage = 0

        grade = 'F'
        if percentage >= 90:
            grade = 'A+'
        elif percentage >= 80:
            grade = 'A'
        elif percentage >= 70:
            grade = 'B'
        elif percentage >= 60:
            grade = 'C'
        elif percentage >= 50:
            grade = 'D'
            
        pass_fail = "Pass" if percentage >= 40 else "Fail" # Pass if >= 40%
        
        # If cheating suspected, fail them
        if status == "Cheating Suspected":
            pass_fail = "Fail"
            grade = "F"
        
        result_id = db_manager.save_exam_result(session['user_id'], score, status, float(distance), total_questions, grade, pass_fail, subject)
        
        return jsonify({
            'verified': is_verified,
            'distance': float(distance),
            'grade': grade,
            'pass_fail': pass_fail,
            'score': score,
            'message': message,
            'result_id': result_id
        })
        
    except Exception as e:
        print(f"Submission error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/result_page')
def result_page():
    return render_template('result.html')

# --- Admin Routes ---

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Access Denied: Admins only.', 'error')
        return redirect(url_for('home'))
    
    users = db_manager.get_all_users()
    results = db_manager.get_all_exam_results()
    
    # Defensive cleaning of subject names
    import ast
    import html
    for r in results:
        s = r.get('subject')
        if s and isinstance(s, str) and ('{' in s or '&#' in s):
            try:
                s_clean = html.unescape(s)
                if s_clean.startswith('{'):
                    s_dict = ast.literal_eval(s_clean)
                    if isinstance(s_dict, dict) and 'name' in s_dict:
                        r['subject'] = s_dict['name']
            except:
                pass

    questions = db_manager.get_all_questions()
    
    # Also clean questions
    for q in questions:
        s = q.get('subject')
        if s and isinstance(s, str) and ('{' in s or '&#' in s):
            try:
                s_clean = html.unescape(s)
                if s_clean.startswith('{'):
                    s_dict = ast.literal_eval(s_clean)
                    if isinstance(s_dict, dict) and 'name' in s_dict:
                        q['subject'] = s_dict['name']
            except:
                pass

    subjects = db_manager.get_all_subjects()
    
    return render_template('admin_dashboard.html', 
                           users=users, 
                           results=results, 
                           questions=questions,
                           subjects=subjects)

@app.route('/admin/add_subject', methods=['POST'])
def add_subject():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    data = request.json
    count = int(data.get('count', 5))
    if db_manager.add_subject(data['name'], count):
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Subject already exists'})

@app.route('/admin/update_subject_count', methods=['POST'])
def update_subject_count():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    data = request.json
    try:
        db_manager.update_subject_count(data['id'], int(data['count']))
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/admin/delete_subject/<int:s_id>', methods=['POST'])
def delete_subject(s_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    db_manager.delete_subject(s_id)
    return jsonify({'success': True})

@app.route('/admin/add_question', methods=['POST'])
def add_question():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    data = request.json
    try:
        db_manager.add_question(
            data['question'],
            data['option_a'],
            data['option_b'],
            data['option_c'],
            data['option_d'],
            data['correct'],
            data.get('subject', 'Python')
        )
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/admin/delete_question/<int:q_id>', methods=['POST'])
def delete_question(q_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    db_manager.delete_question(q_id)
    return jsonify({'success': True})

@app.route('/admin/edit_question/<int:q_id>', methods=['POST'])
def edit_question(q_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    try:
        data = request.json
        db_manager.update_question(
            q_id,
            data['question'],
            data['option_a'],
            data['option_b'],
            data['option_c'],
            data['option_d'],
            data['correct'],
            data.get('subject', 'Python')
        )
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    # Prevent self-deletion
    if user_id == session.get('user_id'):
        return jsonify({'success': False, 'error': 'Cannot delete your own account'}), 400
    
    try:
        db_manager.delete_user(user_id)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/admin/register', methods=['GET', 'POST'])
def admin_register():
    if request.method == 'GET':
        return render_template('admin_register.html')
    
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        full_name = data.get('full_name')
        secret_code = data.get('secret_code')
        image_data = data.get('image') # Admin also needs face for consistency, or maybe not?
        # Let's require face for now to keep it consistent with DB schema (embedding is NOT NULL)
        
        if secret_code != "ADMIN_SECRET_123": # Simple hardcoded secret
            return jsonify({'success': False, 'error': 'Invalid Secret Code'})

        # Decode image
        header, encoded = image_data.split(",", 1)
        data = base64.b64decode(encoded)
        nparr = np.frombuffer(data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        face = face_verify.extract_face(img)
        if face is None:
            return jsonify({'success': False, 'error': 'No face detected'})
            
        embedding = face_verify.get_embedding(face)
        if embedding is None:
            return jsonify({'success': False, 'error': 'Face processing failed. Please try again with better lighting.'})
        hashed_pw = generate_password_hash(password)

        success = db_manager.add_user(username, hashed_pw, full_name, embedding, role='admin')
        if success:
            return jsonify({'success': True})
        else:
            return jsonify({'success': False, 'error': 'Username already exists'})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
import io
from flask import send_file

# ... (existing imports)

@app.route('/download_certificate/<int:result_id>')
def download_certificate(result_id):
    if 'user_id' not in session:
        return redirect(url_for('home'))
        
    # Get result details
    # We need a function to get a specific result, or just query DB directly here for simplicity
    conn = sqlite3.connect(db_manager.DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM exam_results WHERE id=? AND user_id=?", (result_id, session['user_id']))
    result = c.fetchone()
    conn.close()
    
    if not result:
        flash("Certificate not found.", "error")
        return redirect(url_for('dashboard'))
        
    if result['status'] != 'Verified' or result['score'] < 2:
        flash("Not eligible for certificate.", "error")
        return redirect(url_for('dashboard'))

    # Generate PDF
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Border
    c.setStrokeColorRGB(0.2, 0.4, 0.8)
    c.setLineWidth(5)
    c.rect(0.5*inch, 0.5*inch, width-1*inch, height-1*inch)
    
    # Title
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(width/2, height-2*inch, "Certificate of Completion")
    
    # Subtitle
    c.setFont("Helvetica", 14)
    c.drawCentredString(width/2, height-2.5*inch, "This is to certify that")
    
    # Name
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(width/2, height-3.5*inch, session['full_name'])
    
    # Text
    c.setFont("Helvetica", 14)
    c.drawCentredString(width/2, height-4.5*inch, "has successfully passed the")
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(width/2, height-5*inch, "FaceSecure Basic Programming Exam")
    
    # Score
    c.setFont("Helvetica", 14)
    c.drawCentredString(width/2, height-6*inch, f"Score: {result['score']}/5")
    
    # Date
    c.setFont("Helvetica-Oblique", 12)
    c.drawCentredString(width/2, height-7*inch, f"Date: {result['timestamp']}")
    
    # Signature
    c.line(width/2 - 1.5*inch, height-8.5*inch, width/2 + 1.5*inch, height-8.5*inch)
    c.setFont("Helvetica", 10)
    c.drawCentredString(width/2, height-8.7*inch, "Authorized Signature")
    
    c.save()
    buffer.seek(0)
    
    return send_file(buffer, as_attachment=True, download_name=f"Certificate_{session['username']}.pdf", mimetype='application/pdf')

if __name__ == '__main__':
    # Pre-load models
    face_verify.init_models()
    app.run(debug=True, port=5000)

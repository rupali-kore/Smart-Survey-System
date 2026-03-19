from flask import Flask, request, render_template, redirect, url_for, session, send_file, make_response, flash
import mysql.connector
import pandas as pd
import os
from fpdf import FPDF 

app = Flask(__name__)
app.secret_key = 'final_year_project_key'

# Database Connection Function
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Mai@2005", 
        database="survey_db"
    )

# --- USER SIDE ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/survey')
def survey_page():
    return render_template('survey.html')

@app.route('/submit', methods=['POST'])
def submit():
    if request.method == 'POST':
        full_name = f"{request.form.get('name')} {request.form.get('last_name')}"
        email = request.form.get('email')
        study_level = request.form.get('study_level')
        tools = ", ".join(request.form.getlist('tools'))
        ease = request.form.get('ease')
        accuracy = request.form.get('accuracy')
        speed = request.form.get('speed')
        future = request.form.get('future')
        feedback = request.form.get('feedback')

        db = get_db_connection()
        cursor = db.cursor()
        query = """INSERT INTO responses (name, email, study_level, tools, ease, accuracy, speed, future, feedback) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        values = (full_name, email, study_level, tools, ease, accuracy, speed, future, feedback)
        
        cursor.execute(query, values)
        db.commit()
        cursor.close()
        db.close()
        return "<h1>Thank you! Survey submitted successfully.</h1><a href='/'>Go to Home</a>"

# --- LOGIN & LOGOUT ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()
        
        db = get_db_connection()
        cursor = db.cursor()
        
        cursor.execute("SELECT * FROM admin_users WHERE username = %s AND password = %s", (username, password))
        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user:
            session['logged_in'] = True
            return redirect(url_for('view_results'))
        else:
            return "<script>alert('Invalid Credentials!'); window.location='/login';</script>"
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('index'))

# --- ADMIN PANEL ---
@app.route('/admin')
def view_results():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
        
    db = get_db_connection()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM responses")
    data_from_db = cursor.fetchall() 
    cursor.execute("SELECT COUNT(*) FROM responses")
    count = cursor.fetchone()[0]
    cursor.close()
    db.close()
    return render_template('admin.html', responses=data_from_db, total_count=count)

# --- EXCEL EXPORT (Old) ---
@app.route('/export')
def export_data():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("SELECT name, email, study_level, tools, ease, accuracy, future, feedback FROM responses") 
        data = cursor.fetchall()
        df = pd.DataFrame(data, columns=['Name', 'Email', 'Study Level', 'AI Tools', 'Ease', 'Accuracy', 'Future', 'Feedback'])
        file_path = 'survey_report.xlsx'
        df.to_excel(file_path, index=False)
        cursor.close()
        db.close()
        return send_file(file_path, as_attachment=True)
    except Exception as e:
        return f"Error: {str(e)}"

# --- ⭐ NEW: PDF EXPORT ---
@app.route('/export_pdf')
def export_pdf():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True) # Dictionary mapping sathi
        cursor.execute("SELECT name, email, study_level, feedback FROM responses") 
        results = cursor.fetchall()

        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(200, 10, txt="Smart Survey Analytics Report", ln=True, align='C')
        pdf.ln(10)

        # Header
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(45, 10, "Name", 1)
        pdf.cell(65, 10, "Email", 1)
        pdf.cell(35, 10, "Study Level", 1)
        pdf.cell(45, 10, "Feedback", 1)
        pdf.ln()

        # Data
        pdf.set_font("Arial", size=10)
        for row in results:
            pdf.cell(45, 10, str(row['name'])[:20], 1)
            pdf.cell(65, 10, str(row['email'])[:30], 1)
            pdf.cell(35, 10, str(row['study_level']), 1)
            pdf.cell(45, 10, str(row['feedback'])[:20], 1)
            pdf.ln()

        cursor.close()
        db.close()

        response = make_response(pdf.output(dest='S').encode('latin-1'))
        response.headers.set('Content-Disposition', 'attachment', filename='survey_report.pdf')
        response.headers.set('Content-Type', 'application/pdf')
        return response
    except Exception as e:
        return f"Error: {str(e)}"

# --- PASSWORD RESET & OTHERS ---
@app.route('/forgot_password')
def forgot_password():
    return render_template('reset_password.html') 

@app.route('/update_password', methods=['POST'])
def update_password():
    if request.method == 'POST':
        username = request.form.get('username')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if new_password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('forgot_password'))

        try:
            db = get_db_connection()
            cur = db.cursor() 
            cur.execute("UPDATE admin_users SET password = %s WHERE username = %s", (new_password, username))
            db.commit()
            cur.close()
            db.close()
            return redirect(url_for('login', success=1))
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')
            return redirect(url_for('forgot_password'))
        
@app.route('/delete/<int:id>')
def delete_response(id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("DELETE FROM responses WHERE id = %s", (id,))
        db.commit()
        cursor.close()
        db.close()
        return redirect(url_for('view_results', deleted=1))
    except Exception as e:
        return f"Error: {str(e)}"

@app.route('/quiz')
def quiz():
    return render_template('quiz.html')

@app.route('/quiz_submit', methods=['POST'])
def quiz_submit():
    questions_info = {
        'q1': {'q': 'Who is the Father of AI?', 'a': 'John McCarthy'},
        'q2': {'q': 'Language for AI?', 'a': 'Python'},
        'q3': {'q': 'Full form of NLP?', 'a': 'Natural Language Processing'},
        'q4': {'q': 'Example of Narrow AI?', 'a': 'Siri / Alexa'},
        'q5': {'q': 'ML is subset of?', 'a': 'Artificial Intelligence'},
        'q6': {'q': 'Turing Test is for?', 'a': "A machine's intelligence"},
        'q7': {'q': 'Technology to "see"?', 'a': 'Computer Vision'},
        'q8': {'q': 'ChatGPT is based on?', 'a': 'Large Language Models (LLM)'},
        'q9': {'q': 'Deep Learning mimics?', 'a': 'The human brain'},
        'q10': {'q': 'Tesla cars use?', 'a': 'Automation & AI'}
    }
    score = 0
    review_data = {}
    for q_id, info in questions_info.items():
        user_ans = request.form.get(q_id)
        is_correct = (user_ans == info['a'])
        if is_correct: score += 1
        review_data[q_id] = {
            'question': info['q'],
            'user_ans': user_ans if user_ans else "Not Answered",
            'correct_ans': info['a'],
            'is_correct': is_correct
        }
    msg = "Excellent! " if score >= 8 else "Good Job! " if score >= 5 else "Nice try! "
    return render_template('quiz_result.html', score=score, total=10, message=msg, review_data=review_data)

if __name__ == '__main__':
    app.run(debug=True)
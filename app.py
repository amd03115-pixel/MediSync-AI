from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import init_db, get_db
import hashlib
import os

app = Flask(__name__)
app.secret_key = 'medisync_secret_key_2024'

# ─── Helpers ─────────────────────────────────────────────────────────────────

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ─── Auth Routes ─────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('doctor_dashboard') if session.get('role') == 'doctor' else url_for('patient_dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name     = request.form['name'].strip()
        email    = request.form['email'].strip().lower()
        password = request.form['password']
        age      = request.form.get('age', '').strip()
        gender   = request.form.get('gender', '').strip()
        phone    = request.form.get('phone', '').strip()

        if not name or not email or not password:
            flash('All required fields must be filled.', 'error')
            return redirect(url_for('register'))

        db = get_db()
        if db.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone():
            flash('Email already registered. Please login.', 'error')
            db.close()
            return redirect(url_for('register'))

        db.execute(
            'INSERT INTO users (name, email, password, role, age, gender, phone) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (name, email, hash_password(password), 'patient', age, gender, phone)
        )
        db.commit()
        db.close()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email    = request.form['email'].strip().lower()
        password = request.form['password']
        db   = get_db()
        user = db.execute(
            'SELECT * FROM users WHERE email = ? AND password = ?',
            (email, hash_password(password))
        ).fetchone()
        db.close()
        if user:
            session['user_id'] = user['id']
            session['role']    = user['role']
            session['name']    = user['name']
            return redirect(url_for('doctor_dashboard') if user['role'] == 'doctor' else url_for('patient_dashboard'))
        flash('Invalid email or password.', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# ─── Patient Routes ──────────────────────────────────────────────────────────

@app.route('/patient/dashboard')
def patient_dashboard():
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))
    status_filter = request.args.get('status', 'All')
    db = get_db()
    query = '''SELECT a.*, u.name AS doctor_name, u.specialization
               FROM appointments a JOIN users u ON a.doctor_id = u.id
               WHERE a.patient_id = ?'''
    params = [session['user_id']]
    if status_filter != 'All':
        query += ' AND a.status = ?'
        params.append(status_filter)
    query += ' ORDER BY a.date DESC, a.time DESC'
    appointments = db.execute(query, params).fetchall()
    all_appts = db.execute(
        'SELECT status FROM appointments WHERE patient_id = ?', (session['user_id'],)
    ).fetchall()
    db.close()
    stats = {
        'total':     len(all_appts),
        'pending':   sum(1 for a in all_appts if a['status'] == 'Pending'),
        'approved':  sum(1 for a in all_appts if a['status'] == 'Approved'),
        'completed': sum(1 for a in all_appts if a['status'] == 'Completed'),
    }
    return render_template('patient_dashboard.html', appointments=appointments,
                           stats=stats, status_filter=status_filter)

@app.route('/patient/profile', methods=['GET', 'POST'])
def patient_profile():
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))
    db = get_db()
    if request.method == 'POST':
        db.execute('''UPDATE users SET name=?, phone=?, age=?, gender=?,
                      blood_group=?, allergies=?, emergency_contact=?, address=?
                      WHERE id=?''',
            (request.form['name'], request.form.get('phone',''),
             request.form.get('age',''), request.form.get('gender',''),
             request.form.get('blood_group',''), request.form.get('allergies',''),
             request.form.get('emergency_contact',''), request.form.get('address',''),
             session['user_id'])
        )
        db.commit()
        session['name'] = request.form['name']
        flash('Profile updated successfully!', 'success')
        db.close()
        return redirect(url_for('patient_profile'))
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    db.close()
    return render_template('patient_profile.html', user=user)

@app.route('/patient/book', methods=['GET', 'POST'])
def book_appointment():
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))
    db = get_db()
    if request.method == 'POST':
        doctor_id = request.form['doctor_id']
        date      = request.form['date']
        time      = request.form['time']
        reason    = request.form.get('reason', '').strip()
        if not doctor_id or not date or not time:
            flash('Please fill all required fields.', 'error')
        else:
            # Check for duplicate booking
            existing = db.execute(
                'SELECT id FROM appointments WHERE patient_id=? AND doctor_id=? AND date=? AND status != "Cancelled"',
                (session['user_id'], doctor_id, date)
            ).fetchone()
            if existing:
                flash('You already have an appointment with this doctor on that date.', 'error')
            else:
                db.execute(
                    'INSERT INTO appointments (patient_id, doctor_id, date, time, reason, status) VALUES (?, ?, ?, ?, ?, ?)',
                    (session['user_id'], doctor_id, date, time, reason, 'Pending')
                )
                db.commit()
                flash('Appointment booked successfully!', 'success')
                db.close()
                return redirect(url_for('patient_dashboard'))
    doctors = db.execute("SELECT id, name, specialization FROM users WHERE role='doctor' ORDER BY name").fetchall()
    db.close()
    return render_template('book_appointment.html', doctors=doctors)

@app.route('/patient/cancel/<int:appt_id>', methods=['POST'])
def cancel_appointment(appt_id):
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))
    db = get_db()
    appt = db.execute(
        'SELECT * FROM appointments WHERE id = ? AND patient_id = ?',
        (appt_id, session['user_id'])
    ).fetchone()
    if appt and appt['status'] == 'Pending':
        db.execute("UPDATE appointments SET status='Cancelled' WHERE id=?", (appt_id,))
        db.commit()
        flash('Appointment cancelled.', 'success')
    else:
        flash('Cannot cancel this appointment.', 'error')
    db.close()
    return redirect(url_for('patient_dashboard'))

@app.route('/patient/appointment/<int:appt_id>')
def appointment_detail(appt_id):
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))
    db = get_db()
    appt = db.execute(
        '''SELECT a.*, u.name AS doctor_name, u.specialization, u.email AS doctor_email
           FROM appointments a JOIN users u ON a.doctor_id = u.id
           WHERE a.id = ? AND a.patient_id = ?''',
        (appt_id, session['user_id'])
    ).fetchone()
    db.close()
    if not appt:
        flash('Appointment not found.', 'error')
        return redirect(url_for('patient_dashboard'))
    return render_template('appointment_detail.html', appt=appt)

# ─── Doctor Routes ───────────────────────────────────────────────────────────

@app.route('/doctor/dashboard')
def doctor_dashboard():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))
    status_filter = request.args.get('status', 'All')
    date_filter   = request.args.get('date', '')
    db = get_db()
    query = '''SELECT a.*, u.name AS patient_name, u.age, u.gender,
                      u.blood_group, u.allergies, u.phone
               FROM appointments a JOIN users u ON a.patient_id = u.id
               WHERE a.doctor_id = ?'''
    params = [session['user_id']]
    if status_filter != 'All':
        query += ' AND a.status = ?';  params.append(status_filter)
    if date_filter:
        query += ' AND a.date = ?';     params.append(date_filter)
    query += ' ORDER BY a.date ASC, a.time ASC'
    appointments = db.execute(query, params).fetchall()
    all_appts = db.execute(
        'SELECT status FROM appointments WHERE doctor_id = ?', (session['user_id'],)
    ).fetchall()
    doctor = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    db.close()
    stats = {
        'total':     len(all_appts),
        'pending':   sum(1 for a in all_appts if a['status'] == 'Pending'),
        'approved':  sum(1 for a in all_appts if a['status'] == 'Approved'),
        'completed': sum(1 for a in all_appts if a['status'] == 'Completed'),
    }
    return render_template('doctor_dashboard.html', appointments=appointments,
                           stats=stats, doctor=doctor,
                           status_filter=status_filter, date_filter=date_filter)

@app.route('/doctor/appointment/<int:appt_id>/update', methods=['POST'])
def update_appointment(appt_id):
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))
    status       = request.form['status']
    notes        = request.form.get('notes', '').strip()
    prescription = request.form.get('prescription', '').strip()
    db = get_db()
    db.execute(
        'UPDATE appointments SET status=?, notes=?, prescription=? WHERE id=? AND doctor_id=?',
        (status, notes, prescription, appt_id, session['user_id'])
    )
    db.commit()
    db.close()
    flash(f'Appointment updated to {status}.', 'success')
    return redirect(url_for('doctor_dashboard'))

@app.route('/doctor/profile')
def doctor_profile():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))
    db = get_db()
    doctor = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    stats  = {
        'total':     db.execute('SELECT COUNT(*) FROM appointments WHERE doctor_id=?',(session['user_id'],)).fetchone()[0],
        'pending':   db.execute("SELECT COUNT(*) FROM appointments WHERE doctor_id=? AND status='Pending'",(session['user_id'],)).fetchone()[0],
        'approved':  db.execute("SELECT COUNT(*) FROM appointments WHERE doctor_id=? AND status='Approved'",(session['user_id'],)).fetchone()[0],
        'completed': db.execute("SELECT COUNT(*) FROM appointments WHERE doctor_id=? AND status='Completed'",(session['user_id'],)).fetchone()[0],
    }
    db.close()
    return render_template('doctor_profile.html', doctor=doctor, stats=stats)

# ─── Entry Point ─────────────────────────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)

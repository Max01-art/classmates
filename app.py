from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory
import json
import os
from datetime import datetime
import urllib.parse

app = Flask(__name__)
app.secret_key = 'classmate-secret-key-2024'

# FAILU CEĻI
DATA_FILE = 'data.json'
SUBJECTS_FILE = 'subjects.json'
HOST_PASSWORD = "admin123"

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []

def save_data(tests):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(tests, f, ensure_ascii=False, indent=2)

def load_subjects():
    if os.path.exists(SUBJECTS_FILE):
        try:
            with open(SUBJECTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []

def save_subjects(subjects):
    with open(SUBJECTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(subjects, f, ensure_ascii=False, indent=2)

def is_host():
    return session.get('is_host', False)

def calculate_days_left(test_date_str):
    try:
        test_date = datetime.strptime(test_date_str, '%Y-%m-%d').date()
        today = datetime.now().date()
        days_left = (test_date - today).days
        return days_left
    except:
        return 999

# PWA ROUTES
@app.route('/manifest.json')
def serve_manifest():
    return send_from_directory('.', 'manifest.json')

@app.route('/sw.js')
def serve_sw():
    return send_from_directory('.', 'sw.js', mimetype='application/javascript')

# PUSH API (Vienkāršota versija)
@app.route('/api/push/vapid_public_key')
def vapid_public_key():
    return jsonify({
        'publicKey': 'BElW7examplekey12345notrealkeyjustfordemo'
    })

@app.route('/api/push/subscribe', methods=['POST'])
def push_subscribe():
    subscription = request.get_json()
    print(f"Push abonēts: {subscription}")
    return jsonify({'status': 'success'})

@app.route('/api/push/unsubscribe', methods=['POST'])
def push_unsubscribe():
    return jsonify({'status': 'success'})

# GALVENĀS LAPAS
@app.route('/')
def index():
    tests = load_data()
    subjects = load_subjects()
    now = datetime.now()
    
    for test in tests:
        test['days_left'] = calculate_days_left(test['date'])
    
    # Grupē testus pa priekšmetiem
    tests_by_subject = {}
    for test in tests:
        subject_name = test['subject']
        if subject_name not in tests_by_subject:
            tests_by_subject[subject_name] = []
        tests_by_subject[subject_name].append(test)
    
    return render_template('index.html', 
                         tests_by_subject=tests_by_subject, 
                         subjects=subjects,
                         is_host=is_host(), 
                         now=now)

@app.route('/all')
def all_tests():
    tests = load_data()
    subjects = load_subjects()
    now = datetime.now()
    
    for test in tests:
        test['days_left'] = calculate_days_left(test['date'])
    
    return render_template('all.html', 
                         tests=tests, 
                         subjects=subjects,
                         is_host=is_host(), 
                         now=now)

@app.route('/subject/<subject_name>')
def subject_tests(subject_name):
    tests = load_data()
    subjects = load_subjects()
    now = datetime.now()
    
    subject_tests = [test for test in tests if test['subject'] == subject_name]
    
    for test in subject_tests:
        test['days_left'] = calculate_days_left(test['date'])
    
    return render_template('subject.html', 
                         subject_name=subject_name,
                         tests=subject_tests,
                         subjects=subjects,
                         is_host=is_host(), 
                         now=now)

# AUTENTIFIKĀCIJA
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form.get('password') == HOST_PASSWORD:
            session['is_host'] = True
            return redirect('/')
        return render_template('login.html', error="Nepareiza parole!")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('is_host', None)
    return redirect('/')

# PIEVIENOŠANAS LAPAS
@app.route('/add', methods=['GET', 'POST'])
def add_test():
    if not is_host():
        return redirect('/login')
    
    subjects = load_subjects()
    
    if request.method == 'POST':
        tests = load_data()
        new_test = {
            'id': len(tests) + 1,
            'subject': request.form.get('subject'),
            'type': request.form.get('type'),
            'date': request.form.get('date'),
            'description': request.form.get('description', '')
        }
        tests.append(new_test)
        save_data(tests)
        return redirect('/')
    
    min_date = datetime.now().strftime('%Y-%m-%d')
    return render_template('add.html', 
                         min_date=min_date, 
                         subjects=subjects)

@app.route('/add_subject', methods=['GET', 'POST'])
def add_subject():
    if not is_host():
        return redirect('/login')
    
    if request.method == 'POST':
        subjects = load_subjects()
        subject_name = request.form.get('subject_name')
        
        if subject_name and subject_name not in [s['name'] for s in subjects]:
            new_subject = {
                'id': len(subjects) + 1,
                'name': subject_name,
                'color': request.form.get('color', '#3498db'),
                'created_date': datetime.now().strftime('%Y-%m-%d %H:%M')
            }
            subjects.append(new_subject)
            save_subjects(subjects)
        
        return redirect('/')
    
    return render_template('add_subject.html')

# DZĒŠANAS LAPAS
@app.route('/delete_subject/<int:subject_id>')
def delete_subject(subject_id):
    if not is_host():
        return redirect('/login')
    
    subjects = load_subjects()
    subject_to_delete = next((s for s in subjects if s['id'] == subject_id), None)
    
    if subject_to_delete:
        subjects = [s for s in subjects if s['id'] != subject_id]
        save_subjects(subjects)
        
        tests = load_data()
        tests = [t for t in tests if t['subject'] != subject_to_delete['name']]
        save_data(tests)
    
    return redirect('/')

@app.route('/delete/<int:test_id>')
def delete_test(test_id):
    if not is_host():
        return redirect('/login')
    
    tests = load_data()
    tests = [t for t in tests if t['id'] != test_id]
    save_data(tests)
    return redirect('/all')

# KALENDĀRA EKSPORTS
@app.route('/calendar/<int:test_id>')
def download_calendar(test_id):
    tests = load_data()
    test = next((t for t in tests if t['id'] == test_id), None)
    
    if not test:
        return "Darbs nav atrasts", 404
    
    event_id = f"test_{test['id']}@classmate-system"
    start_date = test['date']
    
    ical_content = f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Classmate System//Test Calendar//EN
BEGIN:VEVENT
UID:{event_id}
DTSTAMP:{datetime.now().strftime('%Y%m%dT%H%M%SZ')}
DTSTART;VALUE=DATE:{start_date.replace('-', '')}
DTEND;VALUE=DATE:{start_date.replace('-', '')}
SUMMARY:{test['subject']} - {test['type']}
DESCRIPTION:{test.get('description', 'Kontroldarbs')}
LOCATION:Skola
STATUS:CONFIRMED
END:VEVENT
END:VCALENDAR"""
    
    filename = f"{test['subject']}_{test['date']}.ics"
    
    from flask import Response
    response = Response(ical_content, mimetype='text/calendar')
    response.headers['Content-Disposition'] = f'attachment; filename={filename}'
    
    return response

@app.route('/calendar/all')
def download_all_calendar():
    tests = load_data()
    upcoming_tests = [t for t in tests if calculate_days_left(t['date']) >= 0]
    
    ical_events = []
    ical_events.append("BEGIN:VCALENDAR")
    ical_events.append("VERSION:2.0")
    ical_events.append("PRODID:-//Classmate System//All Tests//EN")
    
    for test in upcoming_tests:
        event_id = f"test_{test['id']}@classmate-system"
        start_date = test['date']
        
        ical_events.extend([
            "BEGIN:VEVENT",
            f"UID:{event_id}",
            f"DTSTAMP:{datetime.now().strftime('%Y%m%dT%H%M%SZ')}",
            f"DTSTART;VALUE=DATE:{start_date.replace('-', '')}",
            f"DTEND;VALUE=DATE:{start_date.replace('-', '')}",
            f"SUMMARY:{test['subject']} - {test['type']}",
            f"DESCRIPTION:{test.get('description', 'Kontroldarbs')}",
            "LOCATION:Skola",
            "STATUS:CONFIRMED",
            "END:VEVENT"
        ])
    
    ical_events.append("END:VCALENDAR")
    ical_content = "\r\n".join(ical_events)
    
    from flask import Response
    response = Response(ical_content, mimetype='text/calendar')
    response.headers['Content-Disposition'] = 'attachment; filename=all_tests.ics'
    
    return response

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
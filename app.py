import os
import shutil
from functools import wraps
from datetime import datetime
from flask import (
    Flask, render_template, request, redirect, url_for, 
    flash, session, send_from_directory, abort, jsonify
)
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from database import query_db, execute_db, get_db_status
from screening import screen_document, is_ocr_available

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def allowed_file(filename):
    """Validates file extension."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def login_required(f):
    """Decorator to enforce session authentication on protected routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

# Context processor for templates (e.g. current year and active status)
@app.template_filter('format_dt')
def format_dt(value):
    """Uniformly formats datetime strings or datetime objects."""
    if not value:
        return 'Recent'
    if isinstance(value, str):
        try:
            # Handle standard SQLite format 'YYYY-MM-DD HH:MM:SS'
            dt = datetime.strptime(value.split('.')[0], '%Y-%m-%d %H:%M:%S')
            return dt.strftime('%Y-%m-%d %H:%M')
        except Exception:
            return value
    if hasattr(value, 'strftime'):
        return value.strftime('%Y-%m-%d %H:%M')
    return str(value)

@app.context_processor
def inject_global_vars():
    return {
        'current_year': datetime.now().year,
        'is_logged_in': 'user_id' in session,
        'logged_user': session.get('username', '')
    }

# =============================================================================
# 1. PUBLIC ROUTES
# =============================================================================

@app.route('/')
def index():
    """Home landing page."""
    return render_template('index.html')

@app.route('/about')
def about():
    """About page with problem, technology, and legal limitations."""
    return render_template('about.html')

# =============================================================================
# 2. AUTHENTICATION ROUTES
# =============================================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login with Werkzeug password hash verification."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        identifier = (request.form.get('username') or '').strip()
        password = request.form.get('password', '')
        
        if not identifier or not password:
            flash('Please enter both username/email and password.', 'danger')
            return render_template('login.html')
            
        user = query_db(
            "SELECT * FROM users WHERE username = %s OR email = %s",
            (identifier, identifier),
            one=True
        )
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f"Welcome back, {user['username']}!", 'success')
            next_page = request.args.get('next')
            return redirect(next_page if next_page else url_for('dashboard'))
        else:
            flash('Invalid username/email or password.', 'danger')
            
    return render_template('login.html')

@app.route('/logout', methods=['GET', 'POST'])
def logout():
    """Logs the user out and clears session."""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

# =============================================================================
# 3. DASHBOARD & SCREENING WORKFLOW
# =============================================================================

@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard displaying summary metrics and recent screenings."""
    # Summary Metrics from database
    total_screenings = query_db("SELECT COUNT(*) as cnt FROM screenings", one=True)['cnt']
    
    risk_counts = query_db(
        "SELECT risk_level, COUNT(*) as cnt FROM screening_results GROUP BY risk_level"
    )
    low_count = sum(r['cnt'] for r in risk_counts if r['risk_level'] == 'LOW')
    med_count = sum(r['cnt'] for r in risk_counts if r['risk_level'] == 'MEDIUM')
    high_count = sum(r['cnt'] for r in risk_counts if r['risk_level'] == 'HIGH')
    
    # Recent 5 Screenings
    recent_screenings = query_db('''
        SELECT s.id, s.full_name, s.document_type, s.document_number, s.screening_date,
               r.risk_score, r.risk_level
        FROM screenings s
        LEFT JOIN screening_results r ON s.id = r.screening_id
        ORDER BY s.id DESC LIMIT 6
    ''')
    
    return render_template(
        'dashboard.html',
        total=total_screenings,
        low_risk=low_count,
        med_risk=med_count,
        high_risk=high_count,
        recent=recent_screenings
    )

@app.route('/screening', methods=['GET', 'POST'])
@login_required
def screening():
    """Document screening intake form and analysis trigger."""
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        dob = request.form.get('dob', '').strip()
        gender = request.form.get('gender', '').strip()
        document_type = request.form.get('document_type', '').strip()
        document_number = request.form.get('document_number', '').strip()
        
        # Validation checks
        if not full_name or not document_type or not document_number:
            flash('Full Name, Document Type, and Document Number are required.', 'danger')
            return render_template('screening.html', form_data=request.form)
            
        file = request.files.get('document_file')
        use_demo_sample = request.form.get('use_demo_sample') == 'true'
        
        saved_filename = ""
        target_path = ""
        
        if use_demo_sample or not file or file.filename == '':
            # If demo sample selected or no file attached during demo
            demo_source = os.path.join(Config.BASE_DIR, 'static', 'demo', 'sample_id.png')
            saved_filename = f"demo_sample_{int(datetime.now().timestamp())}.png"
            target_path = os.path.join(app.config['UPLOAD_FOLDER'], saved_filename)
            shutil.copyfile(demo_source, target_path)
        else:
            if not allowed_file(file.filename):
                flash('Invalid file format. Allowed formats: JPG, JPEG, PNG, PDF.', 'danger')
                return render_template('screening.html', form_data=request.form)
                
            orig_name = secure_filename(file.filename)
            timestamp = int(datetime.now().timestamp())
            saved_filename = f"{timestamp}_{orig_name}"
            target_path = os.path.join(app.config['UPLOAD_FOLDER'], saved_filename)
            file.save(target_path)
            
        # Check duplicate document numbers in past screenings
        dup_record = query_db(
            "SELECT COUNT(*) as cnt FROM screenings WHERE document_number = %s",
            (document_number,),
            one=True
        )
        dup_count = dup_record['cnt'] if dup_record else 0

        # Execute Document Screening Pipeline
        candidate_info = {
            'full_name': full_name,
            'dob': dob,
            'gender': gender,
            'document_type': document_type,
            'document_number': document_number
        }
        
        result_data = screen_document(candidate_info, target_path, existing_count=dup_count)
        
        # Persist screening record into MySQL/Database
        screening_id = execute_db('''
            INSERT INTO screenings (user_id, full_name, dob, gender, document_type, document_number, document_filename)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        ''', (
            session.get('user_id'),
            full_name,
            dob if dob else None,
            gender if gender else None,
            document_type,
            document_number,
            saved_filename
        ))
        
        # Persist screening result summary
        result_id = execute_db('''
            INSERT INTO screening_results 
            (screening_id, risk_score, risk_level, recommendation, ocr_status, ocr_text, image_width, image_height, blur_score, is_blurry)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (
            screening_id,
            result_data['risk_score'],
            result_data['risk_level'],
            result_data['recommendation'],
            result_data['ocr_status'],
            result_data['ocr_text'],
            result_data['image_width'],
            result_data['image_height'],
            result_data['blur_score'],
            1 if result_data['is_blurry'] else 0
        ))
        
        # Persist individual risk indicators
        for ind in result_data['indicators']:
            execute_db('''
                INSERT INTO risk_indicators (screening_result_id, indicator_code, indicator_name, category, score_impact, status, details)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            ''', (
                result_id,
                ind.get('code', 'UNKNOWN'),
                ind.get('name', 'Indicator'),
                ind.get('category', 'General'),
                ind.get('score_impact', 0),
                ind.get('status', 'PASS'),
                ind.get('details', '')
            ))
            
        flash('Screening analysis completed successfully.', 'success')
        return redirect(url_for('result', screening_id=screening_id))
        
    return render_template('screening.html', form_data={})

@app.route('/result/<int:screening_id>')
@login_required
def result(screening_id):
    """Detailed screening analysis report page."""
    screening_data = query_db('''
        SELECT s.*, r.id as result_id, r.risk_score, r.risk_level, r.recommendation,
               r.ocr_status, r.ocr_text, r.image_width, r.image_height, r.blur_score, r.is_blurry
        FROM screenings s
        JOIN screening_results r ON s.id = r.screening_id
        WHERE s.id = %s
    ''', (screening_id,), one=True)
    
    if not screening_data:
        flash('Screening record not found.', 'danger')
        return redirect(url_for('history'))
        
    indicators = query_db('''
        SELECT * FROM risk_indicators
        WHERE screening_result_id = %s
        ORDER BY score_impact DESC, status ASC
    ''', (screening_data['result_id'],))
    
    return render_template(
        'result.html',
        screening=screening_data,
        indicators=indicators
    )

@app.route('/history')
@login_required
def history():
    """Screening history with live filtering."""
    search = request.args.get('search', '').strip()
    filter_risk = request.args.get('risk', '').strip()
    
    query = '''
        SELECT s.id, s.full_name, s.document_type, s.document_number, s.screening_date,
               r.risk_score, r.risk_level
        FROM screenings s
        LEFT JOIN screening_results r ON s.id = r.screening_id
        WHERE 1=1
    '''
    params = []
    
    if search:
        query += " AND (s.full_name LIKE %s OR s.document_number LIKE %s)"
        params.extend([f"%{search}%", f"%{search}%"])
        
    if filter_risk in ['LOW', 'MEDIUM', 'HIGH']:
        query += " AND r.risk_level = %s"
        params.append(filter_risk)
        
    query += " ORDER BY s.id DESC"
    
    records = query_db(query, params)
    
    return render_template(
        'history.html',
        screenings=records,
        search=search,
        selected_risk=filter_risk
    )

@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """User settings and password update."""
    user = query_db("SELECT * FROM users WHERE id = %s", (session['user_id'],), one=True)
    
    if request.method == 'POST':
        current_pw = request.form.get('current_password', '')
        new_pw = request.form.get('new_password', '')
        confirm_pw = request.form.get('confirm_password', '')
        
        if not check_password_hash(user['password_hash'], current_pw):
            flash('Current password is incorrect.', 'danger')
        elif len(new_pw) < 6:
            flash('New password must be at least 6 characters.', 'danger')
        elif new_pw != confirm_pw:
            flash('New passwords do not match.', 'danger')
        else:
            new_hash = generate_password_hash(new_pw)
            execute_db("UPDATE users SET password_hash = %s WHERE id = %s", (new_hash, user['id']))
            flash('Password updated successfully!', 'success')
            
    db_info = get_db_status()
    ocr_status = "Available (Live Engine)" if is_ocr_available() else "Demo Mode Enabled (Simulated OCR)"
    
    return render_template(
        'settings.html',
        user=user,
        db_info=db_info,
        ocr_status=ocr_status
    )

@app.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    """Safely serves uploaded document images for preview in results."""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# =============================================================================
# 4. ERROR HANDLERS
# =============================================================================

@app.errorhandler(404)
def page_not_found(e):
    return render_template('base.html', custom_content="<div class='container section text-center'><h2>404 - Page Not Found</h2><p>The requested page could not be located.</p><a href='/' class='btn btn-primary'>Return Home</a></div>"), 404

@app.errorhandler(413)
def file_too_large(e):
    flash('Uploaded file is too large! Maximum allowed size is 5 MB.', 'danger')
    return redirect(request.url), 413

@app.errorhandler(500)
def server_error(e):
    return render_template('base.html', custom_content="<div class='container section text-center'><h2>500 - Server Error</h2><p>An unexpected server error occurred. Please try again.</p><a href='/' class='btn btn-primary'>Return Home</a></div>"), 500

if __name__ == '__main__':
    # Starts local Flask development server
    print("Starting VeriShield web server on http://127.0.0.1:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)

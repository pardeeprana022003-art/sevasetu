import os
import json
import sqlite3
from datetime import datetime, date, timedelta
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session, jsonify, g
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix
from init_db import init_db

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
app.secret_key = os.environ.get("SECRET_KEY", "sevasetu-secret-key-super-secure-2026")
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=31)

# Configure session cookies for iframe & Cloud Run compatibility
app.config['SESSION_COOKIE_SAMESITE'] = 'None'
app.config['SESSION_COOKIE_SECURE'] = True
app.config['SESSION_COOKIE_HTTPONLY'] = True

DB_NAME = "database.db"

# Always ensure database tables and seed data are initialized
init_db()

# Database Connection Helper
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_NAME)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON;")
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

# Context Processor for User Info in Templates
@app.context_processor
def inject_user():
    user = None
    if 'user_id' in session:
        db = get_db()
        user = db.execute("SELECT id, name, email, role FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    return dict(current_user=user)

# Auth Decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash("Access denied. Administrator privilege required.", "danger")
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Helper function to compute user progress percentage
def get_user_progress_data(user_id):
    db = get_db()
    total_tasks = db.execute("SELECT COUNT(*) FROM tasks WHERE user_id = ?", (user_id,)).fetchone()[0]
    completed_tasks = db.execute("SELECT COUNT(*) FROM tasks WHERE user_id = ? AND completed = 1", (user_id,)).fetchone()[0]
    
    total_goals = db.execute("SELECT COUNT(*) FROM goals WHERE user_id = ?", (user_id,)).fetchone()[0]
    completed_goals = db.execute("SELECT COUNT(*) FROM goals WHERE user_id = ? AND status = 'Completed'", (user_id,)).fetchone()[0]
    
    progress_pct = int((completed_tasks / total_tasks * 100)) if total_tasks > 0 else 0
    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "total_goals": total_goals,
        "completed_goals": completed_goals,
        "progress_pct": progress_pct
    }

# ==================== ROUTES ====================

# 1. LANDING PAGE
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    db = get_db()
    featured_opportunities = db.execute(
        "SELECT * FROM opportunities ORDER BY id DESC LIMIT 6"
    ).fetchall()
    return render_template('index.html', featured_opportunities=featured_opportunities)

# 2. SIGN UP
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validations
        if not name or not email or not password:
            flash("All required fields must be filled out.", "danger")
            return render_template('signup.html', name=name, email=email)
            
        if '@' not in email or '.' not in email:
            flash("Please enter a valid email address.", "danger")
            return render_template('signup.html', name=name, email=email)

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template('signup.html', name=name, email=email)

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template('signup.html', name=name, email=email)

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            flash("An account with this email already exists. Please sign in.", "warning")
            return render_template('signup.html', name=name)

        # Grant admin role if email matches primary admin or if this is the first registered user
        user_count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        user_role = 'admin' if (user_count == 0 or email == 'pardeeprana022003@gmail.com') else 'user'

        password_hash = generate_password_hash(password)
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (name, email, password_hash, user_role)
        )
        user_id = cursor.lastrowid
        
        # Initialize Profile & Financial records
        cursor.execute("INSERT INTO profiles (user_id) VALUES (?)", (user_id,))
        cursor.execute("INSERT INTO financials (user_id) VALUES (?)", (user_id,))
        db.commit()

        session.permanent = True
        session['user_id'] = user_id
        session['user_name'] = name
        session['role'] = user_role

        flash(f"Welcome to SevaSetu! Account created as {user_role.title()}. Please complete your transition profile.", "success")
        return redirect(url_for('profile'))

    return render_template('signup.html')

# 3. SIGN IN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash("Please provide both email and password.", "danger")
            return render_template('login.html', email=email)

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user and check_password_hash(user['password_hash'], password):
            session.permanent = True
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['role'] = user['role']
            flash(f"Welcome back, {user['name']}!", "success")
            
            next_url = request.args.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid email or password. You can reset your password or sign in with 1-click below.", "danger")
            return render_template('login.html', email=email, login_failed=True)

    return render_template('login.html')

# 3b. PASSWORD RESET
@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        new_password = request.form.get('new_password', '')
        
        if not email or not new_password:
            flash("Please enter both email and new password.", "danger")
            return render_template('reset_password.html', email=email)

        if len(new_password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template('reset_password.html', email=email)

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        
        if not user:
            flash("No account found with this email address. Please sign up.", "warning")
            return redirect(url_for('signup'))

        new_hash = generate_password_hash(new_password)
        db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user['id']))
        db.commit()

        session.permanent = True
        session['user_id'] = user['id']
        session['user_name'] = user['name']
        session['role'] = user['role']

        flash(f"Password reset successfully! Welcome back, {user['name']}.", "success")
        return redirect(url_for('dashboard'))

    return render_template('reset_password.html', email=request.args.get('email', ''))

# 4. LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    flash("You have been signed out safely.", "info")
    return redirect(url_for('login'))

# 5. USER PROFILE
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user_id = session['user_id']
    db = get_db()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        age = request.form.get('age')
        education = request.form.get('education', '')
        degree = request.form.get('degree', '')
        service_exp = request.form.get('service_exp', '')
        tech_skills = request.form.get('tech_skills', '')
        other_skills = request.form.get('other_skills', '')
        interests = request.form.get('interests', '')
        preferred_career = request.form.get('preferred_career', '')
        location = request.form.get('location', '')
        employment_status = request.form.get('employment_status', '')
        target_career = request.form.get('target_career', '')
        target_date = request.form.get('target_date', '')
        financial_goal = request.form.get('financial_goal', 0)
        higher_study = request.form.get('higher_study', 'No')
        abroad_interest = request.form.get('abroad_interest', 'No')
        business_interest = request.form.get('business_interest', 'No')

        # Update user name
        if name:
            db.execute("UPDATE users SET name = ? WHERE id = ?", (name, user_id))
            session['user_name'] = name

        # Update or insert profile
        db.execute('''
            UPDATE profiles SET
                age = ?, education = ?, degree = ?, service_exp = ?, tech_skills = ?,
                other_skills = ?, interests = ?, preferred_career = ?, location = ?,
                employment_status = ?, target_career = ?, target_date = ?,
                financial_goal = ?, higher_study = ?, abroad_interest = ?, business_interest = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (
            age if age else None, education, degree, service_exp, tech_skills,
            other_skills, interests, preferred_career, location, employment_status,
            target_career, target_date, financial_goal, higher_study, abroad_interest,
            business_interest, user_id
        ))
        db.commit()
        flash("Transition profile updated successfully!", "success")
        return redirect(url_for('dashboard'))

    user = db.execute("SELECT name, email FROM users WHERE id = ?", (user_id,)).fetchone()
    profile = db.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    return render_template('profile.html', user=user, profile=profile)

# 6. DASHBOARD
@app.route('/dashboard')
@login_required
def dashboard():
    user_id = session['user_id']
    db = get_db()
    
    user = db.execute("SELECT name, email FROM users WHERE id = ?", (user_id,)).fetchone()
    profile = db.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    
    progress_data = get_user_progress_data(user_id)
    
    # Fetch user goals by mission category
    goals = db.execute("SELECT * FROM goals WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    
    # Categories for Dashboard Mission Cards
    categories = ['Career', 'Learning', 'Job', 'Financial', 'Education', 'Personal Development']
    category_missions = {}
    for cat in categories:
        cat_goals = db.execute("SELECT * FROM goals WHERE user_id = ? AND category = ?", (user_id, cat)).fetchall()
        category_missions[cat] = cat_goals

    # Today's tasks
    today_str = date.today().strftime('%Y-%m-%d')
    todays_tasks = db.execute('''
        SELECT t.*, g.title as goal_title 
        FROM tasks t
        LEFT JOIN goals g ON t.goal_id = g.id
        WHERE t.user_id = ? AND (t.deadline IS NULL OR t.deadline <= ? OR t.completed = 0)
        ORDER BY t.completed ASC, t.id DESC LIMIT 8
    ''', (user_id, today_str)).fetchall()

    # Application count
    apps_count = db.execute("SELECT COUNT(*) FROM applications WHERE user_id = ?", (user_id,)).fetchone()[0]
    skills_count = db.execute("SELECT COUNT(*) FROM skills WHERE user_id = ?", (user_id,)).fetchone()[0]

    return render_template(
        'dashboard.html',
        user=user,
        profile=profile,
        progress_data=progress_data,
        goals=goals,
        category_missions=category_missions,
        todays_tasks=todays_tasks,
        apps_count=apps_count,
        skills_count=skills_count
    )

# 7. OPPORTUNITY EXPLORER
@app.route('/opportunities')
def opportunities():
    db = get_db()
    cat_filter = request.args.get('category', '').strip()
    sub_filter = request.args.get('subcategory', '').strip()
    diff_filter = request.args.get('difficulty', '').strip()
    search_q = request.args.get('q', '').strip()

    query = "SELECT * FROM opportunities WHERE 1=1"
    params = []

    if cat_filter:
        query += " AND category = ?"
        params.append(cat_filter)

    if sub_filter:
        query += " AND subcategory = ?"
        params.append(sub_filter)

    if diff_filter:
        query += " AND difficulty = ?"
        params.append(diff_filter)

    if search_q:
        query += " AND (title LIKE ? OR description LIKE ? OR required_skills LIKE ?)"
        params.append(f"%{search_q}%")
        params.append(f"%{search_q}%")
        params.append(f"%{search_q}%")

    query += " ORDER BY id DESC"
    opportunities_list = db.execute(query, params).fetchall()

    categories_list = [
        "Government", "Defence & Security", "Private Sector",
        "Technology", "Education", "Business", "Abroad"
    ]

    return render_template(
        'opportunities.html',
        opportunities=opportunities_list,
        categories=categories_list,
        selected_cat=cat_filter,
        selected_sub=sub_filter,
        selected_diff=diff_filter,
        search_q=search_q
    )

# 8. OPPORTUNITY DETAILS
@app.route('/opportunities/<int:op_id>')
def opportunity_detail(op_id):
    db = get_db()
    opportunity = db.execute("SELECT * FROM opportunities WHERE id = ?", (op_id,)).fetchone()
    if not opportunity:
        flash("Opportunity not found.", "danger")
        return redirect(url_for('opportunities'))

    roadmap = []
    if opportunity['roadmap_json']:
        try:
            roadmap = json.loads(opportunity['roadmap_json'])
        except Exception:
            roadmap = []

    # Check if user already added this opportunity as a mission
    is_added = False
    if 'user_id' in session:
        existing_goal = db.execute(
            "SELECT id FROM goals WHERE user_id = ? AND opportunity_id = ?",
            (session['user_id'], op_id)
        ).fetchone()
        if existing_goal:
            is_added = True

    return render_template('opportunity_detail.html', opportunity=opportunity, roadmap=roadmap, is_added=is_added)

# 9. ADD OPPORTUNITY TO MY MISSION
@app.route('/opportunities/<int:op_id>/add_mission', methods=['POST'])
@login_required
def add_to_mission(op_id):
    user_id = session['user_id']
    db = get_db()
    opportunity = db.execute("SELECT * FROM opportunities WHERE id = ?", (op_id,)).fetchone()
    
    if not opportunity:
        flash("Opportunity not found.", "danger")
        return redirect(url_for('opportunities'))

    # Check if goal already exists
    existing = db.execute(
        "SELECT id FROM goals WHERE user_id = ? AND opportunity_id = ?",
        (user_id, op_id)
    ).fetchone()

    if existing:
        flash("This opportunity is already in your active missions!", "info")
        return redirect(url_for('mission_detail', goal_id=existing['id']))

    # Create new Goal
    cursor = db.cursor()
    cursor.execute('''
        INSERT INTO goals (user_id, opportunity_id, title, description, category, deadline, status, progress)
        VALUES (?, ?, ?, ?, ?, ?, 'In Progress', 0)
    ''', (
        user_id,
        op_id,
        f"Mission: {opportunity['title']}",
        opportunity['description'],
        opportunity['category'] if opportunity['category'] in ['Career', 'Learning', 'Job', 'Financial', 'Education', 'Personal Development'] else 'Career',
        date.today().strftime('%Y-%m-%d')
    ))
    goal_id = cursor.lastrowid

    # Create tasks from roadmap steps
    roadmap = []
    if opportunity['roadmap_json']:
        try:
            roadmap = json.loads(opportunity['roadmap_json'])
        except Exception:
            roadmap = []

    for step in roadmap:
        cursor.execute('''
            INSERT INTO tasks (goal_id, user_id, title, category, completed)
            VALUES (?, ?, ?, ?, 0)
        ''', (goal_id, user_id, step, opportunity['category']))

    db.commit()
    flash(f"'{opportunity['title']}' has been added to your personal missions!", "success")
    return redirect(url_for('mission_detail', goal_id=goal_id))

# 10. MISSIONS / GOAL SYSTEM
@app.route('/missions', methods=['GET', 'POST'])
@login_required
def missions():
    user_id = session['user_id']
    db = get_db()

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', 'Career')
        deadline = request.form.get('deadline', '')

        if not title:
            flash("Mission title is required.", "danger")
        else:
            cursor = db.cursor()
            cursor.execute('''
                INSERT INTO goals (user_id, title, description, category, deadline, status, progress)
                VALUES (?, ?, ?, ?, ?, 'In Progress', 0)
            ''', (user_id, title, description, category, deadline if deadline else None))
            db.commit()
            flash("New Mission created successfully!", "success")
            return redirect(url_for('missions'))

    goals_raw = db.execute("SELECT * FROM goals WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    
    # Calculate progress for each goal
    goals_with_progress = []
    for g_item in goals_raw:
        total_tasks = db.execute("SELECT COUNT(*) FROM tasks WHERE goal_id = ?", (g_item['id'],)).fetchone()[0]
        comp_tasks = db.execute("SELECT COUNT(*) FROM tasks WHERE goal_id = ? AND completed = 1", (g_item['id'],)).fetchone()[0]
        pct = int((comp_tasks / total_tasks * 100)) if total_tasks > 0 else 0
        
        # Update goal progress in DB
        db.execute("UPDATE goals SET progress = ? WHERE id = ?", (pct, g_item['id']))
        goals_with_progress.append({
            "goal": g_item,
            "total_tasks": total_tasks,
            "completed_tasks": comp_tasks,
            "pct": pct
        })
    db.commit()

    return render_template('missions.html', goals_data=goals_with_progress)

# 11. MISSION DETAIL & MILESTONE TASKS
@app.route('/missions/<int:goal_id>', methods=['GET', 'POST'])
@login_required
def mission_detail(goal_id):
    user_id = session['user_id']
    db = get_db()

    goal = db.execute("SELECT * FROM goals WHERE id = ? AND user_id = ?", (goal_id, user_id)).fetchone()
    if not goal:
        flash("Mission not found or unauthorized.", "danger")
        return redirect(url_for('missions'))

    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add_task':
            task_title = request.form.get('task_title', '').strip()
            task_desc = request.form.get('task_description', '').strip()
            task_deadline = request.form.get('task_deadline', '')
            if task_title:
                db.execute('''
                    INSERT INTO tasks (goal_id, user_id, title, category, description, deadline, completed)
                    VALUES (?, ?, ?, ?, ?, ?, 0)
                ''', (goal_id, user_id, task_title, goal['category'], task_desc, task_deadline if task_deadline else None))
                db.commit()
                flash("New milestone task added to mission!", "success")
        elif action == 'update_goal':
            status = request.form.get('status', 'In Progress')
            deadline = request.form.get('deadline', '')
            db.execute("UPDATE goals SET status = ?, deadline = ? WHERE id = ?", (status, deadline, goal_id))
            db.commit()
            flash("Mission details updated.", "success")
        elif action == 'delete_goal':
            db.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
            db.commit()
            flash("Mission deleted successfully.", "info")
            return redirect(url_for('missions'))
        return redirect(url_for('mission_detail', goal_id=goal_id))

    tasks = db.execute("SELECT * FROM tasks WHERE goal_id = ? ORDER BY completed ASC, id ASC", (goal_id,)).fetchall()
    
    total_tasks = len(tasks)
    comp_tasks = sum(1 for t in tasks if t['completed'] == 1)
    progress_pct = int((comp_tasks / total_tasks * 100)) if total_tasks > 0 else 0

    return render_template(
        'mission_detail.html',
        goal=goal,
        tasks=tasks,
        total_tasks=total_tasks,
        comp_tasks=comp_tasks,
        progress_pct=progress_pct
    )

# 12. TASK TOGGLE & DELETE
@app.route('/tasks/<int:task_id>/toggle', methods=['POST'])
@login_required
def toggle_task(task_id):
    user_id = session['user_id']
    db = get_db()

    task = db.execute("SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)).fetchone()
    if task:
        new_status = 0 if task['completed'] == 1 else 1
        comp_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S') if new_status == 1 else None
        db.execute("UPDATE tasks SET completed = ?, completed_at = ? WHERE id = ?", (new_status, comp_at, task_id))
        
        # Update parent goal progress
        goal_id = task['goal_id']
        t_count = db.execute("SELECT COUNT(*) FROM tasks WHERE goal_id = ?", (goal_id,)).fetchone()[0]
        c_count = db.execute("SELECT COUNT(*) FROM tasks WHERE goal_id = ? AND completed = 1", (goal_id,)).fetchone()[0]
        pct = int((c_count / t_count * 100)) if t_count > 0 else 0
        status_text = 'Completed' if pct == 100 and t_count > 0 else 'In Progress'
        db.execute("UPDATE goals SET progress = ?, status = ? WHERE id = ?", (pct, status_text, goal_id))
        
        db.commit()
        flash("Task status updated!", "success")

    redirect_to = request.referrer or url_for('dashboard')
    return redirect(redirect_to)

@app.route('/tasks/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    user_id = session['user_id']
    db = get_db()
    db.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))
    db.commit()
    flash("Task deleted.", "info")
    return redirect(request.referrer or url_for('dashboard'))

# 13. CAREER ROADMAP TEMPLATES
@app.route('/roadmaps')
def roadmaps():
    db = get_db()
    # Fetch roadmaps from opportunities
    opps = db.execute("SELECT id, title, category, description, roadmap_json FROM opportunities").fetchall()
    
    roadmap_list = []
    for op in opps:
        steps = []
        if op['roadmap_json']:
            try:
                steps = json.loads(op['roadmap_json'])
            except Exception:
                steps = []
        roadmap_list.append({
            "id": op['id'],
            "title": op['title'],
            "category": op['category'],
            "description": op['description'],
            "steps": steps
        })

    return render_template('roadmaps.html', roadmaps=roadmap_list)

# 14. DAILY JOURNEY TRACKING
@app.route('/daily', methods=['GET', 'POST'])
@login_required
def daily():
    user_id = session['user_id']
    db = get_db()
    today_str = date.today().strftime('%Y-%m-%d')

    if request.method == 'POST':
        task_title = request.form.get('title', '').strip()
        category = request.form.get('category', 'General')
        if task_title:
            # Check if default daily goal exists or create one
            default_goal = db.execute("SELECT id FROM goals WHERE user_id = ? AND title = 'Daily Mission Tracker'", (user_id,)).fetchone()
            if not default_goal:
                cursor = db.cursor()
                cursor.execute("INSERT INTO goals (user_id, title, description, category) VALUES (?, 'Daily Mission Tracker', 'Daily operational tasks', 'Career')", (user_id,))
                goal_id = cursor.lastrowid
            else:
                goal_id = default_goal['id']

            db.execute('''
                INSERT INTO tasks (goal_id, user_id, title, category, deadline, completed)
                VALUES (?, ?, ?, ?, ?, 0)
            ''', (goal_id, user_id, task_title, category, today_str))
            db.commit()
            flash("Daily task added!", "success")
            return redirect(url_for('daily'))

    # Fetch all tasks for today or active uncompleted tasks
    todays_tasks = db.execute('''
        SELECT t.*, g.title as goal_title 
        FROM tasks t
        LEFT JOIN goals g ON t.goal_id = g.id
        WHERE t.user_id = ?
        ORDER BY t.completed ASC, t.id DESC
    ''', (user_id,)).fetchall()

    total_tasks = len(todays_tasks)
    completed_tasks = sum(1 for t in todays_tasks if t['completed'] == 1)
    daily_pct = int((completed_tasks / total_tasks * 100)) if total_tasks > 0 else 0

    # Streak calculation (consecutive days with completed tasks)
    streak = 1 if completed_tasks > 0 else 0

    return render_template(
        'daily.html',
        todays_tasks=todays_tasks,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        daily_pct=daily_pct,
        streak=streak,
        today_str=today_str
    )

# 15. FINANCIAL GOAL TRACKER
@app.route('/financial', methods=['GET', 'POST'])
@login_required
def financial():
    user_id = session['user_id']
    db = get_db()

    if request.method == 'POST':
        monthly_income = float(request.form.get('monthly_income', 0) or 0)
        monthly_expenses = float(request.form.get('monthly_expenses', 0) or 0)
        current_savings = float(request.form.get('current_savings', 0) or 0)
        target_savings = float(request.form.get('target_savings', 0) or 0)
        target_date = request.form.get('target_date', '')
        monthly_target = float(request.form.get('monthly_target', 0) or 0)

        db.execute('''
            UPDATE financials SET
                monthly_income = ?, monthly_expenses = ?, current_savings = ?,
                target_savings = ?, target_date = ?, monthly_target = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (monthly_income, monthly_expenses, current_savings, target_savings, target_date, monthly_target, user_id))
        db.commit()
        flash("Financial goals and budget updated!", "success")
        return redirect(url_for('financial'))

    fin = db.execute("SELECT * FROM financials WHERE user_id = ?", (user_id,)).fetchone()
    
    # Calculations
    net_savings = (fin['monthly_income'] - fin['monthly_expenses']) if fin else 0
    rem_target = max(0, fin['target_savings'] - fin['current_savings']) if fin else 0
    progress_pct = int((fin['current_savings'] / fin['target_savings'] * 100)) if fin and fin['target_savings'] > 0 else 0
    
    # Months needed
    req_months = int(rem_target / fin['monthly_target']) if fin and fin['monthly_target'] > 0 else 0

    return render_template(
        'financial.html',
        fin=fin,
        net_savings=net_savings,
        rem_target=rem_target,
        progress_pct=progress_pct,
        req_months=req_months
    )

# 16. SKILLS TRACKER
@app.route('/skills', methods=['GET', 'POST'])
@login_required
def skills():
    user_id = session['user_id']
    db = get_db()

    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add_skill':
            skill_name = request.form.get('skill_name', '').strip()
            current_level = request.form.get('current_level', 'Beginner')
            target_level = request.form.get('target_level', 'Job Ready')
            start_date = request.form.get('start_date', '')
            target_date = request.form.get('target_date', '')
            resources = request.form.get('resources', '').strip()
            projects = request.form.get('projects', '').strip()

            if skill_name:
                level_map = {'Beginner': 25, 'Intermediate': 50, 'Advanced': 75, 'Job Ready': 100}
                progress = level_map.get(current_level, 25)
                db.execute('''
                    INSERT INTO skills (user_id, skill_name, current_level, target_level, progress, start_date, target_date, resources, projects)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (user_id, skill_name, current_level, target_level, progress, start_date, target_date, resources, projects))
                db.commit()
                flash("Skill added to your tracker!", "success")
        elif action == 'update_level':
            skill_id = request.form.get('skill_id')
            current_level = request.form.get('current_level')
            level_map = {'Beginner': 25, 'Intermediate': 50, 'Advanced': 75, 'Job Ready': 100}
            progress = level_map.get(current_level, 25)
            db.execute("UPDATE skills SET current_level = ?, progress = ? WHERE id = ? AND user_id = ?", (current_level, progress, skill_id, user_id))
            db.commit()
            flash("Skill level updated!", "success")
        elif action == 'delete_skill':
            skill_id = request.form.get('skill_id')
            db.execute("DELETE FROM skills WHERE id = ? AND user_id = ?", (skill_id, user_id))
            db.commit()
            flash("Skill deleted.", "info")
        return redirect(url_for('skills'))

    user_skills = db.execute("SELECT * FROM skills WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    return render_template('skills.html', skills=user_skills)

# 17. APPLICATION TRACKER
@app.route('/applications', methods=['GET', 'POST'])
@login_required
def applications():
    user_id = session['user_id']
    db = get_db()

    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add_application':
            organization = request.form.get('organization', '').strip()
            job_title = request.form.get('job_title', '').strip()
            app_date = request.form.get('application_date', '')
            deadline = request.form.get('deadline', '')
            status = request.form.get('status', 'Interested')
            interview_date = request.form.get('interview_date', '')
            notes = request.form.get('notes', '').strip()

            if organization and job_title:
                db.execute('''
                    INSERT INTO applications (user_id, organization, job_title, application_date, deadline, status, interview_date, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (user_id, organization, job_title, app_date, deadline, status, interview_date, notes))
                db.commit()
                flash("Application tracked successfully!", "success")
        elif action == 'update_status':
            app_id = request.form.get('app_id')
            status = request.form.get('status')
            interview_date = request.form.get('interview_date', '')
            result = request.form.get('result', '')
            notes = request.form.get('notes', '')
            
            db.execute('''
                UPDATE applications SET status = ?, interview_date = ?, result = ?, notes = ?
                WHERE id = ? AND user_id = ?
            ''', (status, interview_date, result, notes, app_id, user_id))
            db.commit()
            flash("Application status updated!", "success")
        elif action == 'delete_application':
            app_id = request.form.get('app_id')
            db.execute("DELETE FROM applications WHERE id = ? AND user_id = ?", (app_id, user_id))
            db.commit()
            flash("Application removed.", "info")
        return redirect(url_for('applications'))

    apps_list = db.execute("SELECT * FROM applications WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    return render_template('applications.html', applications=apps_list)

# 18. PERSONAL DEVELOPMENT
@app.route('/personal_dev', methods=['GET', 'POST'])
@login_required
def personal_dev():
    user_id = session['user_id']
    db = get_db()

    topics = [
        {"title": "Physical Fitness & Tactical Conditioning", "desc": "Maintain military stamina through structured daily routines, endurance training, and health discipline.", "cat": "Personal Development"},
        {"title": "English Fluency & Professional Communication", "desc": "Master corporate spoken English, presentation skills, and professional email correspondence.", "cat": "Personal Development"},
        {"title": "Civilian Interview Mastery", "desc": "Learn how to articulate military leadership, problem-solving, and teamwork into high-impact interview responses.", "cat": "Personal Development"},
        {"title": "Public Speaking & Confidence", "desc": "Develop articulate speaking skills for public forums, team briefings, and executive meetings.", "cat": "Personal Development"},
        {"title": "Financial Discipline & Budgeting", "desc": "Build long-term wealth habits, emergency fund management, and debt-free investment practices.", "cat": "Financial"},
        {"title": "Digital Skills & Modern Workplace Tools", "desc": "Master MS Office, Google Workspace, Slack, Zoom, and AI productivity tools for modern workplaces.", "cat": "Learning"},
        {"title": "Resume & LinkedIn Optimization", "desc": "Craft ATS-compliant resumes that convert military duties into high-value civilian keywords.", "cat": "Personal Development"},
        {"title": "Networking & Professional Relations", "desc": "Build meaningful connections with industry leaders, ex-servicemen alumni, and corporate recruiters.", "cat": "Personal Development"}
    ]

    if request.method == 'POST':
        topic_title = request.form.get('title')
        topic_desc = request.form.get('desc')
        topic_cat = request.form.get('cat', 'Personal Development')

        db.execute('''
            INSERT INTO goals (user_id, title, description, category, deadline, status, progress)
            VALUES (?, ?, ?, ?, ?, 'In Progress', 0)
        ''', (user_id, f"Goal: {topic_title}", topic_desc, topic_cat, date.today().strftime('%Y-%m-%d')))
        db.commit()
        flash(f"'{topic_title}' converted into a active goal in your missions!", "success")
        return redirect(url_for('missions'))

    return render_template('personal_dev.html', topics=topics)

# 19. ADMIN PANEL & USER TRACKING
@app.route('/admin')
@admin_required
def admin():
    db = get_db()
    users_raw = db.execute("SELECT id, name, email, role, created_at FROM users ORDER BY id DESC").fetchall()
    
    # Enrich user data with progress stats for user tracking
    users = []
    for u in users_raw:
        u_id = u['id']
        prof = db.execute("SELECT * FROM profiles WHERE user_id = ?", (u_id,)).fetchone()
        goals_count = db.execute("SELECT COUNT(*) FROM goals WHERE user_id = ?", (u_id,)).fetchone()[0]
        completed_goals = db.execute("SELECT COUNT(*) FROM goals WHERE user_id = ? AND status = 'Completed'", (u_id,)).fetchone()[0]
        apps_count = db.execute("SELECT COUNT(*) FROM applications WHERE user_id = ?", (u_id,)).fetchone()[0]
        skills_count = db.execute("SELECT COUNT(*) FROM skills WHERE user_id = ?", (u_id,)).fetchone()[0]
        
        users.append({
            'id': u_id,
            'name': u['name'],
            'email': u['email'],
            'role': u['role'],
            'created_at': u['created_at'],
            'target_career': prof['target_career'] if prof else None,
            'education': prof['education'] if prof else None,
            'service_exp': prof['service_exp'] if prof else None,
            'goals_count': goals_count,
            'completed_goals': completed_goals,
            'apps_count': apps_count,
            'skills_count': skills_count
        })

    opportunities = db.execute("SELECT * FROM opportunities ORDER BY id DESC").fetchall()
    
    total_users = len(users)
    total_opps = len(opportunities)
    total_goals = db.execute("SELECT COUNT(*) FROM goals").fetchone()[0]
    total_apps = db.execute("SELECT COUNT(*) FROM applications").fetchone()[0]

    return render_template(
        'admin.html',
        users=users,
        opportunities=opportunities,
        total_users=total_users,
        total_opps=total_opps,
        total_goals=total_goals,
        total_apps=total_apps
    )

@app.route('/admin/user/<int:user_id>')
@admin_required
def admin_user_detail(user_id):
    db = get_db()
    user = db.execute("SELECT id, name, email, role, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for('admin'))

    profile = db.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    goals = db.execute("SELECT * FROM goals WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    skills = db.execute("SELECT * FROM skills WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    applications = db.execute("SELECT * FROM applications WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    financial = db.execute("SELECT * FROM financials WHERE user_id = ?", (user_id,)).fetchone()
    tasks = db.execute("SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()

    return render_template(
        'admin_user_detail.html',
        user=user,
        profile=profile,
        goals=goals,
        skills=skills,
        applications=applications,
        financial=financial,
        tasks=tasks
    )

@app.route('/admin/user/delete/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    db = get_db()
    if user_id == session.get('user_id'):
        flash("You cannot delete your active logged-in account.", "danger")
        return redirect(url_for('admin'))

    db.execute("PRAGMA foreign_keys = ON;")
    db.execute("DELETE FROM users WHERE id = ?", (user_id,))
    db.commit()
    flash("User account and associated data deleted.", "info")
    return redirect(url_for('admin'))

@app.route('/admin/opportunity/add', methods=['POST'])
@admin_required
def admin_add_opportunity():
    db = get_db()
    title = request.form.get('title', '').strip()
    category = request.form.get('category', 'Government')
    subcategory = request.form.get('subcategory', '').strip()
    description = request.form.get('description', '').strip()
    eligibility = request.form.get('eligibility', '').strip()
    required_education = request.form.get('required_education', '').strip()
    required_skills = request.form.get('required_skills', '').strip()
    experience_req = request.form.get('experience_req', '').strip()
    exams = request.form.get('exams', '').strip()
    courses = request.form.get('courses', '').strip()
    roadmap_raw = request.form.get('roadmap', '').strip()
    documents_req = request.form.get('documents_req', '').strip()
    application_process = request.form.get('application_process', '').strip()
    application_url = request.form.get('application_url', '').strip()
    prep_time = request.form.get('prep_time', '').strip()
    difficulty = request.form.get('difficulty', 'Intermediate')
    career_progression = request.form.get('career_progression', '').strip()
    expected_salary = request.form.get('expected_salary', '').strip()

    # Parse roadmap steps into JSON array
    roadmap_steps = [line.strip() for line in roadmap_raw.split('\n') if line.strip()]
    roadmap_json = json.dumps(roadmap_steps)

    if title and description:
        db.execute('''
            INSERT INTO opportunities (
                title, category, subcategory, description, eligibility,
                required_education, required_skills, experience_req, exams,
                courses, roadmap_json, documents_req, application_process,
                application_url, prep_time, difficulty, career_progression, expected_salary
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            title, category, subcategory, description, eligibility,
            required_education, required_skills, experience_req, exams,
            courses, roadmap_json, documents_req, application_process,
            application_url, prep_time, difficulty, career_progression, expected_salary
        ))
        db.commit()
        flash("New opportunity added to portal successfully!", "success")

    return redirect(url_for('admin'))

@app.route('/admin/opportunity/delete/<int:op_id>', methods=['POST'])
@admin_required
def admin_delete_opportunity(op_id):
    db = get_db()
    db.execute("DELETE FROM opportunities WHERE id = ?", (op_id,))
    db.commit()
    flash("Opportunity deleted from database.", "info")
    return redirect(url_for('admin'))

@app.route('/admin/user/role/<int:user_id>', methods=['POST'])
@admin_required
def admin_change_role(user_id):
    db = get_db()
    new_role = request.form.get('role', 'user')
    db.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
    db.commit()
    flash("User role updated.", "success")
    return redirect(url_for('admin'))


# 20. ERROR HANDLERS
@app.errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('errors/500.html'), 500


if __name__ == '__main__':
    # Ensure database is initialized before running server
    if not os.path.exists(DB_NAME):
        from init_db import init_db
        init_db()
        
    port = int(os.environ.get('PORT', 3000))
    print(f"Starting SevaSetu Flask server on http://0.0.0.0:{port}...")
    app.run(host='0.0.0.0', port=port, debug=True)

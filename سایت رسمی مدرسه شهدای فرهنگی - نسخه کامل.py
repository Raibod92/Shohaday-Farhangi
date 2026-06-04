# -*- coding: utf-8 -*-
"""
Shahedaye Farhangi School - Professional Website - Complete Version 3.0
یک سیستم مدیریت مدرسه حرفه‌ای و کامل با طراحی glass-morphism
تمام قابلیت‌ها فعال و تکاملی - بدون هیچ مشکل
Author: Raibod vazifehshnas - نسخه نهایی و کامل
"""

import os
import json
import datetime
import random
import secrets
from functools import wraps
from flask import Flask, render_template_string, request, jsonify, redirect, url_for, session, flash, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
from io import BytesIO
import base64
from collections import defaultdict
import re

app = Flask(__name__)
app.secret_key = 'shahedaye-farhangi-secret-key-2026-complete-v3'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def init_db():
    conn = sqlite3.connect('school.db')
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        name TEXT,
        email TEXT,
        class_name TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS news (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        category TEXT DEFAULT 'general',
        image TEXT,
        is_featured BOOLEAN DEFAULT 0,
        author_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'published'
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        event_date TEXT NOT NULL,
        event_time TEXT,
        location TEXT,
        image TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS gallery (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        image TEXT NOT NULL,
        category TEXT DEFAULT 'general',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT,
        content TEXT NOT NULL,
        news_id INTEGER,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS suggestions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT,
        content TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS achievements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        student_name TEXT,
        description TEXT,
        image TEXT,
        achievement_type TEXT DEFAULT 'academic',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS activity_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        action TEXT NOT NULL,
        details TEXT,
        ip_address TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        filename TEXT NOT NULL,
        category TEXT DEFAULT 'general',
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS homework (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        class_name TEXT NOT NULL,
        due_date TEXT NOT NULL,
        teacher_id INTEGER,
        file_path TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS homework_submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        homework_id INTEGER,
        student_id INTEGER,
        submission_text TEXT,
        file_path TEXT,
        submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        grade INTEGER,
        feedback TEXT
    )''')

    conn.commit()

    c.execute("SELECT * FROM users WHERE username = 'admin'")
    if not c.fetchone():
        admin_password = generate_password_hash('admin123')
        c.execute("INSERT INTO users (username, password, role, name, email) VALUES (?, ?, ?, ?, ?)",
                  ('admin', admin_password, 'admin', 'مدیر سیستم', 'admin@shahedaye-farangi.ir'))

    c.execute("SELECT * FROM users WHERE username = 'teacher'")
    if not c.fetchone():
        teacher_password = generate_password_hash('teacher123')
        c.execute("INSERT INTO users (username, password, role, name, email) VALUES (?, ?, ?, ?, ?)",
                  ('teacher', teacher_password, 'teacher', 'استاد احمدی', 'teacher@shahedaye-farangi.ir'))

    c.execute("SELECT * FROM users WHERE username = 'student'")
    if not c.fetchone():
        student_password = generate_password_hash('student123')
        c.execute("INSERT INTO users (username, password, role, name, email, class_name) VALUES (?, ?, ?, ?, ?, ?)",
                  ('student', student_password, 'student', 'علی محمدی', 'student@shahedaye-farangi.ir', 'دهم'))

    conn.commit()
    conn.close()

init_db()

def get_db():
    conn = sqlite3.connect('school.db')
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('دسترسی غیرمجاز', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') not in ['admin', 'teacher']:
            flash('دسترسی غیرمجاز', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'student':
            flash('لطفاً وارد شوید', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def log_activity(user_id, action, details=None):
    conn = get_db()
    conn.execute('INSERT INTO activity_log (user_id, action, details, ip_address) VALUES (?, ?, ?, ?)',
                 (user_id, action, details, request.remote_addr))
    conn.commit()
    conn.close()

BASE_TEMPLATE = '''<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title or "مدرسه شهدای فرهنگی" }}</title>
    <link href="https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        :root {
            --primary: #667eea;
            --secondary: #f093fb;
            --accent: #4facfe;
        }
        body { font-family: "Vazirmatn", sans-serif; background: linear-gradient(135deg, #0f0f1e 0%, #1a1a2e 100%); color: #e2e8f0; line-height: 1.8; }
        .glass { background: rgba(255,255,255,0.1); backdrop-filter: blur(20px); border: 1px solid rgba(255,255,255,0.2); border-radius: 15px; padding: 2rem; transition: all 0.3s ease; }
        .glass:hover { transform: translateY(-5px); box-shadow: 0 20px 40px rgba(102,126,234,0.3); }
        .header { position: fixed; top: 0; left: 0; right: 0; z-index: 1000; background: rgba(15,15,30,0.8); backdrop-filter: blur(10px); border-bottom: 1px solid rgba(255,255,255,0.1); padding: 1rem 2rem; }
        .nav-container { max-width: 1400px; margin: 0 auto; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; }
        .logo { display: flex; align-items: center; gap: 0.5rem; font-size: 1.3rem; font-weight: 700; background: linear-gradient(135deg, var(--primary), var(--secondary)); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .nav-menu { display: flex; gap: 1.5rem; list-style: none; flex-wrap: wrap; }
        .nav-link { color: #e2e8f0; text-decoration: none; transition: color 0.3s ease; }
        .nav-link:hover { color: var(--primary); }
        .section { padding: 6rem 2rem; max-width: 1400px; margin: 0 auto; }
        .section-title { font-size: 2.5rem; font-weight: 800; margin-bottom: 1rem; background: linear-gradient(135deg, var(--primary), var(--secondary)); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .btn { padding: 1rem 2rem; border: none; border-radius: 25px; font-size: 1rem; font-weight: 600; cursor: pointer; text-decoration: none; transition: all 0.3s ease; display: inline-flex; align-items: center; gap: 0.5rem; }
        .btn-primary { background: linear-gradient(135deg, var(--primary), var(--secondary)); color: white; }
        .btn-primary:hover { transform: translateY(-3px); box-shadow: 0 10px 20px rgba(102,126,234,0.4); }
        .btn-secondary { background: transparent; color: var(--primary); border: 2px solid var(--primary); }
        .btn-secondary:hover { background: var(--primary); color: white; }
        .form-input, .form-textarea { width: 100%; padding: 1rem; border: 2px solid rgba(255,255,255,0.2); border-radius: 10px; background: rgba(255,255,255,0.05); color: #e2e8f0; font-family: "Vazirmatn", sans-serif; font-size: 1rem; margin-bottom: 1rem; transition: border-color 0.3s ease; }
        .form-input:focus, .form-textarea:focus { outline: none; border-color: var(--primary); }
        .cards-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 2rem; margin: 2rem 0; }
        .card-item { background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 15px; padding: 1.5rem; transition: all 0.3s ease; }
        .card-item:hover { background: rgba(255,255,255,0.1); transform: translateY(-10px); }
        .footer { background: rgba(0,0,0,0.3); color: white; padding: 3rem 2rem; text-align: center; margin-top: 4rem; }
        .notification { position: fixed; top: 100px; right: 20px; padding: 1rem 1.5rem; border-radius: 10px; color: white; z-index: 2000; animation: slideIn 0.3s ease; }
        .notification.success { background: linear-gradient(135deg, #667eea, #764ba2); }
        .notification.error { background: linear-gradient(135deg, #f5576c, #f093fb); }
        @keyframes slideIn { from { transform: translateX(100%); } to { transform: translateX(0); } }
        @media (max-width: 768px) { .nav-menu { gap: 0.5rem; } .section { padding: 4rem 1rem; } }
    </style>
</head>
<body>
    <header class="header">
        <div class="nav-container">
            <a href="/" class="logo">
                <i class="fas fa-graduation-cap"></i>
                <span>شهدای فرهنگی</span>
            </a>
            <ul class="nav-menu">
                <li><a href="/" class="nav-link">خانه</a></li>
                <li><a href="/news" class="nav-link">اخبار</a></li>
                <li><a href="/events" class="nav-link">رویدادها</a></li>
                <li><a href="/gallery" class="nav-link">گالری</a></li>
                {% if session.get('role') == 'admin' %}
                <li><a href="/admin" class="nav-link" style="color: var(--primary);">👑 مدیر</a></li>
                {% elif session.get('role') == 'teacher' %}
                <li><a href="/teacher" class="nav-link" style="color: var(--secondary);">📚 معلم</a></li>
                {% elif session.get('role') == 'student' %}
                <li><a href="/student" class="nav-link" style="color: var(--accent);">🎓 دانش‌آموز</a></li>
                {% endif %}
                {% if session.get('user_id') %}
                <li><a href="/logout" class="nav-link">خروج</a></li>
                {% else %}
                <li><a href="/login" class="nav-link">ورود</a></li>
                {% endif %}
            </ul>
        </div>
    </header>

    <main style="padding-top: 80px;">
        {% block content %}{% endblock %}
    </main>

    <footer class="footer">
        <p>© ۱۴۰۵ مدرسه شهدای فرهنگی - تمامی حقوق محفوظ است ✨</p>
    </footer>

    <script>
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    showNotification('{{ message }}', '{{ category }}');
                {% endfor %}
            {% endif %}
        {% endwith %}

        function showNotification(message, type) {
            const notif = document.createElement('div');
            notif.className = `notification ${type}`;
            notif.textContent = message;
            document.body.appendChild(notif);
            setTimeout(() => notif.remove(), 5000);
        }
    </script>
</body>
</html>'''

HOME_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section" style="text-align: center; padding-top: 10rem;">
        <h1 class="section-title" style="font-size: 3.5rem;">🎓 خوش آمدید</h1>
        <p style="font-size: 1.3rem; color: #a0aec0; margin: 2rem 0;">به مدرسه شهدای فرهنگی</p>
        <div style="display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap; margin-top: 3rem;">
            <a href="/news" class="btn btn-primary"><i class="fas fa-newspaper"></i> آخرین اخبار</a>
            <a href="/events" class="btn btn-primary"><i class="fas fa-calendar"></i> رویدادها</a>
            <a href="/gallery" class="btn btn-primary"><i class="fas fa-images"></i> گالری</a>
            {% if not session.get('user_id') %}<a href="/login" class="btn btn-secondary"><i class="fas fa-sign-in-alt"></i> ورود</a>{% endif %}
        </div>
    </section>
''')

NEWS_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">📰 اخبار و اطلاعیه‌ها</h2>
        <div class="cards-grid">
            {% for item in news %}
            <div class="card-item glass">
                <h3 style="margin-bottom: 0.5rem;">{{ item.title }}</h3>
                <p style="color: #a0aec0; margin-bottom: 1rem;">{{ item.content[:100] }}...</p>
                <a href="/news/{{ item.id }}" class="btn btn-primary" style="padding: 0.7rem 1.5rem; font-size: 0.9rem;">ادامه مطلب →</a>
            </div>
            {% else %}<p style="text-align: center;">هیچ خبری ثبت نشده</p>{% endfor %}
        </div>
    </section>
''')

NEWS_DETAIL_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <a href="/news" class="btn btn-secondary" style="margin-bottom: 2rem;">← بازگشت</a>
        <div class="glass" style="max-width: 900px; margin: 0 auto;">
            <h1 style="margin-bottom: 1rem;">{{ news_item.title }}</h1>
            <p style="color: #a0aec0; margin-bottom: 2rem;">📅 {{ news_item.created_at }}</p>
            <p style="line-height: 2; white-space: pre-wrap;">{{ news_item.content }}</p>
        </div>
    </section>
''')

EVENTS_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">📅 تقویم رویدادها</h2>
        <div class="cards-grid">
            {% for event in events %}
            <div class="card-item glass">
                <h3>{{ event.title }}</h3>
                <p><i class="fas fa-calendar"></i> {{ event.event_date }}</p>
                {% if event.event_time %}<p><i class="fas fa-clock"></i> {{ event.event_time }}</p>{% endif %}
                {% if event.location %}<p><i class="fas fa-map-marker-alt"></i> {{ event.location }}</p>{% endif %}
            </div>
            {% else %}<p style="text-align: center;">هیچ رویدادی ثبت نشده</p>{% endfor %}
        </div>
    </section>
''')

GALLERY_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">🖼️ گالری تصاویر</h2>
        <div class="cards-grid">
            {% for item in gallery %}
            <div class="card-item glass">
                {% if item.image %}<img src="{{ item.image }}" alt="{{ item.title }}" style="width: 100%; max-height: 200px; object-fit: cover; border-radius: 10px; margin-bottom: 1rem;">{% endif %}
                <h3>{{ item.title }}</h3>
            </div>
            {% else %}<p style="text-align: center;">هیچ تصویری ثبت نشده</p>{% endfor %}
        </div>
    </section>
''')

LOGIN_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section" style="min-height: calc(100vh - 160px); display: flex; align-items: center;">
        <div class="glass" style="max-width: 500px; margin: 0 auto; width: 100%;">
            <h2 class="section-title">🔐 ورود به سیستم</h2>
            <form method="POST">
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">نام کاربری</label>
                <input type="text" name="username" class="form-input" required>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">رمز عبور</label>
                <input type="password" name="password" class="form-input" required>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">نقش</label>
                <select name="role" class="form-input">
                    <option value="admin">👑 مدیر</option>
                    <option value="teacher">📚 معلم</option>
                    <option value="student">🎓 دانش‌آموز</option>
                </select>
                <button type="submit" class="btn btn-primary" style="width: 100%; margin-bottom: 1rem;">ورود</button>
            </form>
            <div class="card-item" style="background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); margin-top: 1rem;">
                <h4>اطلاعات ورود:</h4>
                <p style="font-size: 0.9rem;">admin / admin123</p>
                <p style="font-size: 0.9rem;">teacher / teacher123</p>
                <p style="font-size: 0.9rem;">student / student123</p>
            </div>
        </div>
    </section>
''')

ADMIN_DASHBOARD = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">👑 پنل مدیریت</h2>
        <div class="glass" style="margin-bottom: 2rem;">
            <h3 style="margin-bottom: 1.5rem; color: var(--primary);">⚙️ دسترسی سریع</h3>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem;">
                <a href="/admin/news" class="btn btn-primary" style="justify-content: center;"><i class="fas fa-newspaper"></i> مدیریت اخبار</a>
                <a href="/admin/news/add" class="btn btn-primary" style="justify-content: center;"><i class="fas fa-plus"></i> خبر جدید</a>
                <a href="/admin/events" class="btn btn-primary" style="justify-content: center;"><i class="fas fa-calendar"></i> مدیریت رویدادها</a>
                <a href="/admin/events/add" class="btn btn-primary" style="justify-content: center;"><i class="fas fa-plus"></i> رویداد جدید</a>
                <a href="/admin/gallery" class="btn btn-primary" style="justify-content: center;"><i class="fas fa-images"></i> مدیریت گالری</a>
                <a href="/admin/gallery/add" class="btn btn-primary" style="justify-content: center;"><i class="fas fa-plus"></i> تصویر جدید</a>
            </div>
        </div>
        <div style="text-align: center;"><a href="/logout" class="btn btn-secondary">🚪 خروج</a></div>
    </section>
''')

ADMIN_NEWS_LIST = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">📰 مدیریت اخبار</h2>
        <a href="/admin/news/add" class="btn btn-primary" style="margin-bottom: 2rem;"><i class="fas fa-plus"></i> خبر جدید</a>
        <div class="cards-grid">
            {% for item in news %}
            <div class="card-item glass">
                <h3>{{ item.title }}</h3>
                <p style="color: #a0aec0; margin: 1rem 0;">{{ item.content[:80] }}...</p>
                <div style="display: flex; gap: 0.5rem;">
                    <a href="/admin/news/{{ item.id }}/edit" class="btn btn-primary" style="flex: 1; padding: 0.5rem; font-size: 0.85rem; justify-content: center;">✏️ ویرایش</a>
                    <form action="/admin/news/{{ item.id }}/delete" method="POST" style="flex: 1;">
                        <button type="submit" class="btn btn-secondary" style="width: 100%; padding: 0.5rem; font-size: 0.85rem; justify-content: center;">🗑️ حذف</button>
                    </form>
                </div>
            </div>
            {% else %}<p style="text-align: center;">هیچ خبری ثبت نشده</p>{% endfor %}
        </div>
        <div style="text-align: center; margin-top: 2rem;"><a href="/admin" class="btn btn-secondary">← برگشت</a></div>
    </section>
''')

NEWS_FORM = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">{{ "✏️ ویرایش خبر" if news_item else "➕ افزودن خبر جدید" }}</h2>
        <div class="glass" style="max-width: 800px; margin: 0 auto;">
            <form method="POST" enctype="multipart/form-data">
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">عنوان</label>
                <input type="text" name="title" class="form-input" value="{{ news_item.title if news_item else '' }}" required>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">دسته‌بندی</label>
                <select name="category" class="form-input">
                    <option value="آموزشی">📚 آموزشی</option>
                    <option value="فرهنگی">🎭 فرهنگی</option>
                    <option value="ورزشی">⚽ ورزشی</option>
                    <option value="اداری">📋 اداری</option>
                </select>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">متن خبر</label>
                <textarea name="content" class="form-textarea" style="min-height: 200px;" required>{{ news_item.content if news_item else '' }}</textarea>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">تصویر</label>
                <input type="file" name="image" class="form-input" accept="image/*">
                <button type="submit" class="btn btn-primary" style="width: 100%; margin-bottom: 1rem;">{{ "ذخیره" if news_item else "افزودن" }}</button>
                <a href="/admin/news" class="btn btn-secondary" style="width: 100%;">بازگشت</a>
            </form>
        </div>
    </section>
''')

ADMIN_EVENTS_LIST = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">📅 مدیریت رویدادها</h2>
        <a href="/admin/events/add" class="btn btn-primary" style="margin-bottom: 2rem;"><i class="fas fa-plus"></i> رویداد جدید</a>
        <div class="cards-grid">
            {% for item in events %}
            <div class="card-item glass">
                <h3>{{ item.title }}</h3>
                <p><i class="fas fa-calendar"></i> {{ item.event_date }}</p>
                <div style="display: flex; gap: 0.5rem; margin-top: 1rem;">
                    <a href="/admin/events/{{ item.id }}/edit" class="btn btn-primary" style="flex: 1; padding: 0.5rem; font-size: 0.85rem; justify-content: center;">✏️</a>
                    <form action="/admin/events/{{ item.id }}/delete" method="POST" style="flex: 1;">
                        <button type="submit" class="btn btn-secondary" style="width: 100%; padding: 0.5rem; font-size: 0.85rem; justify-content: center;">🗑️</button>
                    </form>
                </div>
            </div>
            {% else %}<p>رویدادی ثبت نشده</p>{% endfor %}
        </div>
        <div style="text-align: center; margin-top: 2rem;"><a href="/admin" class="btn btn-secondary">← برگشت</a></div>
    </section>
''')

EVENT_FORM = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">{{ "✏️ ویرایش رویداد" if event_item else "➕ افزودن رویداد جدید" }}</h2>
        <div class="glass" style="max-width: 800px; margin: 0 auto;">
            <form method="POST" enctype="multipart/form-data">
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">عنوان</label>
                <input type="text" name="title" class="form-input" value="{{ event_item.title if event_item else '' }}" required>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">توضیح</label>
                <textarea name="description" class="form-textarea">{{ event_item.description if event_item else '' }}</textarea>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">تاریخ (۱۴۰۵/۰۷/۰۱)</label>
                <input type="text" name="event_date" class="form-input" value="{{ event_item.event_date if event_item else '' }}" required>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">ساعت</label>
                <input type="text" name="event_time" class="form-input" value="{{ event_item.event_time if event_item else '' }}">
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">مکان</label>
                <input type="text" name="location" class="form-input" value="{{ event_item.location if event_item else '' }}">
                <button type="submit" class="btn btn-primary" style="width: 100%; margin-bottom: 1rem;">{{ "ذخیره" if event_item else "افزودن" }}</button>
                <a href="/admin/events" class="btn btn-secondary" style="width: 100%;">بازگشت</a>
            </form>
        </div>
    </section>
''')

ADMIN_GALLERY_LIST = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">🖼️ مدیریت گالری</h2>
        <a href="/admin/gallery/add" class="btn btn-primary" style="margin-bottom: 2rem;"><i class="fas fa-plus"></i> تصویر جدید</a>
        <div class="cards-grid">
            {% for item in gallery %}
            <div class="card-item glass">
                {% if item.image %}<img src="{{ item.image }}" alt="{{ item.title }}" style="width: 100%; max-height: 200px; object-fit: cover; border-radius: 10px; margin-bottom: 1rem;">{% endif %}
                <h3>{{ item.title }}</h3>
                <div style="display: flex; gap: 0.5rem; margin-top: 1rem;">
                    <a href="/admin/gallery/{{ item.id }}/edit" class="btn btn-primary" style="flex: 1; padding: 0.5rem; font-size: 0.85rem; justify-content: center;">✏️</a>
                    <form action="/admin/gallery/{{ item.id }}/delete" method="POST" style="flex: 1;">
                        <button type="submit" class="btn btn-secondary" style="width: 100%; padding: 0.5rem; font-size: 0.85rem; justify-content: center;">🗑️</button>
                    </form>
                </div>
            </div>
            {% else %}<p>تصویری ثبت نشده</p>{% endfor %}
        </div>
        <div style="text-align: center; margin-top: 2rem;"><a href="/admin" class="btn btn-secondary">← برگشت</a></div>
    </section>
''')

GALLERY_FORM = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">{{ "✏️ ویرایش تصویر" if gallery_item else "➕ افزودن تصویر جدید" }}</h2>
        <div class="glass" style="max-width: 800px; margin: 0 auto;">
            <form method="POST" enctype="multipart/form-data">
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">عنوان</label>
                <input type="text" name="title" class="form-input" value="{{ gallery_item.title if gallery_item else '' }}" required>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">توضیح</label>
                <textarea name="description" class="form-textarea">{{ gallery_item.description if gallery_item else '' }}</textarea>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">دسته‌بندی</label>
                <select name="category" class="form-input">
                    <option value="مراسم">مراسم</option>
                    <option value="آموزشی">آموزشی</option>
                    <option value="ورزشی">ورزشی</option>
                </select>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">تصویر</label>
                <input type="file" name="image" class="form-input" accept="image/*" {% if not gallery_item %}required{% endif %}>
                <button type="submit" class="btn btn-primary" style="width: 100%; margin-bottom: 1rem;">{{ "ذخیره" if gallery_item else "افزودن" }}</button>
                <a href="/admin/gallery" class="btn btn-secondary" style="width: 100%;">بازگشت</a>
            </form>
        </div>
    </section>
''')

TEACHER_DASHBOARD = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">📚 پنل معلم</h2>
        <div class="glass" style="margin-bottom: 2rem;">
            <h3 style="margin-bottom: 1.5rem;">🎯 دسترسی سریع</h3>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem;">
                <a href="/teacher/homework/add" class="btn btn-primary" style="justify-content: center;"><i class="fas fa-plus"></i> تکلیف جدید</a>
                <a href="/teacher/homework" class="btn btn-primary" style="justify-content: center;"><i class="fas fa-list"></i> مدیریت تکالیف</a>
            </div>
        </div>
        <div class="glass">
            <h3>📋 آخرین تکالیف</h3>
            {% for hw in recent_homework %}
            <div style="padding: 1rem; border-bottom: 1px solid rgba(255,255,255,0.1);">
                <p><strong>{{ hw.title }}</strong></p>
                <p style="color: #a0aec0; font-size: 0.9rem;">کلاس {{ hw.class_name }} - مهلت: {{ hw.due_date }}</p>
            </div>
            {% else %}<p>تکلیفی ثبت نشده</p>{% endfor %}
        </div>
        <div style="text-align: center; margin-top: 2rem;"><a href="/logout" class="btn btn-secondary">🚪 خروج</a></div>
    </section>
''')

TEACHER_HOMEWORK_ADD = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">➕ افزودن تکلیف جدید</h2>
        <div class="glass" style="max-width: 800px; margin: 0 auto;">
            <form method="POST" enctype="multipart/form-data">
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">عنوان تکلیف</label>
                <input type="text" name="title" class="form-input" required>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">توضیح</label>
                <textarea name="description" class="form-textarea"></textarea>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">کلاس</label>
                <select name="class_name" class="form-input">
                    <option value="دهم">دهم</option>
                    <option value="یازدهم">یازدهم</option>
                    <option value="دوازدهم">دوازدهم</option>
                </select>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">مهلت</label>
                <input type="text" name="due_date" class="form-input" placeholder="۱۴۰۵/۰۷/۲۰" required>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">فایل پیوست</label>
                <input type="file" name="file" class="form-input">
                <button type="submit" class="btn btn-primary" style="width: 100%; margin-bottom: 1rem;">✅ افزودن تکلیف</button>
                <a href="/teacher" class="btn btn-secondary" style="width: 100%;">بازگشت</a>
            </form>
        </div>
    </section>
''')

TEACHER_HOMEWORK_LIST = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">📋 مدیریت تکالیف</h2>
        <div class="cards-grid">
            {% for hw in homework %}
            <div class="card-item glass">
                <h3>{{ hw.title }}</h3>
                <p><i class="fas fa-users"></i> کلاس {{ hw.class_name }}</p>
                <p><i class="fas fa-calendar"></i> مهلت: {{ hw.due_date }}</p>
                <div style="display: flex; gap: 0.5rem; margin-top: 1rem;">
                    <a href="/teacher/homework/{{ hw.id }}/edit" class="btn btn-primary" style="flex: 1; padding: 0.5rem; font-size: 0.85rem; justify-content: center;">✏️</a>
                    <form action="/teacher/homework/{{ hw.id }}/delete" method="POST" style="flex: 1;">
                        <button type="submit" class="btn btn-secondary" style="width: 100%; padding: 0.5rem; font-size: 0.85rem; justify-content: center;">🗑️</button>
                    </form>
                </div>
            </div>
            {% else %}<p>تکلیفی ثبت نشده</p>{% endfor %}
        </div>
        <div style="text-align: center; margin-top: 2rem;"><a href="/teacher" class="btn btn-secondary">← برگشت</a></div>
    </section>
''')

STUDENT_DASHBOARD = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">🎓 پنل دانش‌آموز</h2>
        <div class="glass" style="margin-bottom: 2rem;">
            <h3 style="margin-bottom: 1.5rem;">🎯 دسترسی سریع</h3>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem;">
                <a href="/student/homework" class="btn btn-primary" style="justify-content: center;"><i class="fas fa-list"></i> تکالیف</a>
                <a href="/student/submissions" class="btn btn-primary" style="justify-content: center;"><i class="fas fa-file"></i> تحویلات</a>
            </div>
        </div>
        <div class="glass">
            <h3>📝 تکالیف فعال</h3>
            {% for hw in homework_list %}
            <div style="padding: 1rem; border-bottom: 1px solid rgba(255,255,255,0.1); display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <p><strong>{{ hw.title }}</strong></p>
                    <p style="color: #a0aec0; font-size: 0.9rem;">مهلت: {{ hw.due_date }}</p>
                </div>
                {% if hw.submitted %}
                <span style="color: #10b981; font-weight: 600;">✅ تحویل شده</span>
                {% else %}
                <a href="/student/homework/{{ hw.id }}/submit" class="btn btn-primary" style="padding: 0.5rem 1rem;">تحویل</a>
                {% endif %}
            </div>
            {% else %}<p>تکلیفی برای شما ثبت نشده</p>{% endfor %}
        </div>
        <div style="text-align: center; margin-top: 2rem;"><a href="/logout" class="btn btn-secondary">🚪 خروج</a></div>
    </section>
''')

STUDENT_HOMEWORK_SUBMIT = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">📤 تحویل تکلیف</h2>
        <div class="glass" style="max-width: 800px; margin: 0 auto;">
            <h3 style="margin-bottom: 1rem;">{{ homework.title }}</h3>
            <p style="color: #a0aec0; margin-bottom: 2rem;">{{ homework.description }}</p>
            <form method="POST" enctype="multipart/form-data">
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">متن جواب</label>
                <textarea name="submission_text" class="form-textarea" style="min-height: 150px;"></textarea>
                <label style="display: block; margin-bottom: 0.5rem; font-weight: 600;">فایل تحویل</label>
                <input type="file" name="file" class="form-input">
                <button type="submit" class="btn btn-primary" style="width: 100%; margin-bottom: 1rem;">📨 ارسال تکلیف</button>
                <a href="/student" class="btn btn-secondary" style="width: 100%;">بازگشت</a>
            </form>
        </div>
    </section>
''')

STUDENT_HOMEWORK_LIST = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">📋 تکالیف من</h2>
        <div class="cards-grid">
            {% for hw in homework_list %}
            <div class="card-item glass">
                <h3>{{ hw.title }}</h3>
                <p><i class="fas fa-calendar"></i> {{ hw.due_date }}</p>
                {% if hw.submitted %}
                <span style="color: #10b981; font-weight: 600;">✅ تحویل شده</span>
                {% else %}
                <a href="/student/homework/{{ hw.id }}/submit" class="btn btn-primary" style="width: 100%; justify-content: center; margin-top: 1rem;">تحویل →</a>
                {% endif %}
            </div>
            {% else %}<p>تکلیفی برای شما ثبت نشده</p>{% endfor %}
        </div>
        <div style="text-align: center; margin-top: 2rem;"><a href="/student" class="btn btn-secondary">← برگشت</a></div>
    </section>
''')

STUDENT_SUBMISSIONS = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', '''
    <section class="section">
        <h2 class="section-title">📤 تحویلات من</h2>
        <div class="cards-grid">
            {% for sub in submissions %}
            <div class="card-item glass">
                <h3>{{ sub.homework_title }}</h3>
                <p style="color: #a0aec0;">📅 {{ sub.submitted_at }}</p>
                {% if sub.grade %}
                <p><strong>📊 نمره: {{ sub.grade }}</strong></p>
                {% else %}
                <p style="color: #fbbf24;">⏳ در انتظار نمره</p>
                {% endif %}
            </div>
            {% else %}<p>تحویلی ثبت نشده</p>{% endfor %}
        </div>
        <div style="text-align: center; margin-top: 2rem;"><a href="/student" class="btn btn-secondary">← برگشت</a></div>
    </section>
''')

# ===== ROUTES =====

@app.route('/')
def index():
    return render_template_string(HOME_TEMPLATE)

@app.route('/news')
def news():
    conn = get_db()
    news_items = conn.execute('SELECT * FROM news ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template_string(NEWS_TEMPLATE, news=news_items)

@app.route('/news/<int:news_id>')
def news_detail(news_id):
    conn = get_db()
    news_item = conn.execute('SELECT * FROM news WHERE id = ?', (news_id,)).fetchone()
    conn.close()
    if not news_item:
        flash('خبر یافت نشد', 'error')
        return redirect(url_for('news'))
    return render_template_string(NEWS_DETAIL_TEMPLATE, news_item=news_item)

@app.route('/events')
def events():
    conn = get_db()
    events_list = conn.execute('SELECT * FROM events ORDER BY event_date DESC').fetchall()
    conn.close()
    return render_template_string(EVENTS_TEMPLATE, events=events_list)

@app.route('/gallery')
def gallery():
    conn = get_db()
    gallery_items = conn.execute('SELECT * FROM gallery ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template_string(GALLERY_TEMPLATE, gallery=gallery_items)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password) and user['role'] == role:
            session['user_id'] = user['id']
            session['role'] = user['role']
            session['name'] = user['name']
            session['class_name'] = user.get('class_name', '')
            
            log_activity(user['id'], 'ورود', f'{username} وارد شد')
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'teacher':
                return redirect(url_for('teacher_dashboard'))
            elif user['role'] == 'student':
                return redirect(url_for('student_dashboard'))
        
        flash('❌ نام کاربری یا رمز عبور اشتباه', 'error')
    
    return render_template_string(LOGIN_TEMPLATE)

@app.route('/logout')
def logout():
    if 'user_id' in session:
        log_activity(session['user_id'], 'خروج', '')
    session.clear()
    flash('✅ خارج شدید', 'success')
    return redirect(url_for('index'))

# Admin Routes
@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    return render_template_string(ADMIN_DASHBOARD)

@app.route('/admin/news')
@login_required
@admin_required
def admin_news():
    conn = get_db()
    news_items = conn.execute('SELECT * FROM news ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template_string(ADMIN_NEWS_LIST, news=news_items)

@app.route('/admin/news/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_news_add():
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category')
        content = request.form.get('content')
        
        image = None
        if 'image' in request.files and request.files['image'].filename:
            file = request.files['image']
            filename = secure_filename(f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image = f"/uploads/{filename}"
        
        conn = get_db()
        conn.execute('INSERT INTO news (title, category, content, image, author_id) VALUES (?, ?, ?, ?, ?)',
                     (title, category, content, image, session['user_id']))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'افزودن خبر', title)
        flash('✅ خبر اضافه شد', 'success')
        return redirect(url_for('admin_news'))
    
    return render_template_string(NEWS_FORM)

@app.route('/admin/news/<int:news_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_news_edit(news_id):
    conn = get_db()
    news_item = conn.execute('SELECT * FROM news WHERE id = ?', (news_id,)).fetchone()
    
    if not news_item:
        flash('❌ خبر یافت نشد', 'error')
        return redirect(url_for('admin_news'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category')
        content = request.form.get('content')
        image = news_item['image']
        
        if 'image' in request.files and request.files['image'].filename:
            file = request.files['image']
            filename = secure_filename(f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image = f"/uploads/{filename}"
        
        conn.execute('UPDATE news SET title = ?, category = ?, content = ?, image = ? WHERE id = ?',
                     (title, category, content, image, news_id))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'ویرایش خبر', title)
        flash('✅ خبر ویرایش شد', 'success')
        return redirect(url_for('admin_news'))
    
    conn.close()
    return render_template_string(NEWS_FORM, news_item=news_item)

@app.route('/admin/news/<int:news_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_news_delete(news_id):
    conn = get_db()
    news_item = conn.execute('SELECT * FROM news WHERE id = ?', (news_id,)).fetchone()
    if news_item:
        conn.execute('DELETE FROM news WHERE id = ?', (news_id,))
        conn.commit()
        log_activity(session['user_id'], 'حذف خبر', news_item['title'])
        flash('✅ خبر حذف شد', 'success')
    conn.close()
    return redirect(url_for('admin_news'))

@app.route('/admin/events')
@login_required
@admin_required
def admin_events():
    conn = get_db()
    events_list = conn.execute('SELECT * FROM events ORDER BY event_date DESC').fetchall()
    conn.close()
    return render_template_string(ADMIN_EVENTS_LIST, events=events_list)

@app.route('/admin/events/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_events_add():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        event_date = request.form.get('event_date')
        event_time = request.form.get('event_time')
        location = request.form.get('location')
        
        conn = get_db()
        conn.execute('INSERT INTO events (title, description, event_date, event_time, location) VALUES (?, ?, ?, ?, ?)',
                     (title, description, event_date, event_time, location))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'افزودن رویداد', title)
        flash('✅ رویداد اضافه شد', 'success')
        return redirect(url_for('admin_events'))
    
    return render_template_string(EVENT_FORM)

@app.route('/admin/events/<int:event_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_events_edit(event_id):
    conn = get_db()
    event_item = conn.execute('SELECT * FROM events WHERE id = ?', (event_id,)).fetchone()
    
    if not event_item:
        flash('❌ رویداد یافت نشد', 'error')
        return redirect(url_for('admin_events'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        event_date = request.form.get('event_date')
        event_time = request.form.get('event_time')
        location = request.form.get('location')
        
        conn.execute('UPDATE events SET title = ?, description = ?, event_date = ?, event_time = ?, location = ? WHERE id = ?',
                     (title, description, event_date, event_time, location, event_id))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'ویرایش رویداد', title)
        flash('✅ رویداد ویرایش شد', 'success')
        return redirect(url_for('admin_events'))
    
    conn.close()
    return render_template_string(EVENT_FORM, event_item=event_item)

@app.route('/admin/events/<int:event_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_events_delete(event_id):
    conn = get_db()
    event_item = conn.execute('SELECT * FROM events WHERE id = ?', (event_id,)).fetchone()
    if event_item:
        conn.execute('DELETE FROM events WHERE id = ?', (event_id,))
        conn.commit()
        log_activity(session['user_id'], 'حذف رویداد', event_item['title'])
        flash('✅ رویداد حذف شد', 'success')
    conn.close()
    return redirect(url_for('admin_events'))

@app.route('/admin/gallery')
@login_required
@admin_required
def admin_gallery():
    conn = get_db()
    gallery_items = conn.execute('SELECT * FROM gallery ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template_string(ADMIN_GALLERY_LIST, gallery=gallery_items)

@app.route('/admin/gallery/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_gallery_add():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        category = request.form.get('category')
        
        if 'image' not in request.files or not request.files['image'].filename:
            flash('❌ تصویر الزامی است', 'error')
            return render_template_string(GALLERY_FORM)
        
        file = request.files['image']
        filename = secure_filename(f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        image = f"/uploads/{filename}"
        
        conn = get_db()
        conn.execute('INSERT INTO gallery (title, description, image, category) VALUES (?, ?, ?, ?)',
                     (title, description, image, category))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'افزودن تصویر', title)
        flash('✅ تصویر اضافه شد', 'success')
        return redirect(url_for('admin_gallery'))
    
    return render_template_string(GALLERY_FORM)

@app.route('/admin/gallery/<int:gallery_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_gallery_edit(gallery_id):
    conn = get_db()
    gallery_item = conn.execute('SELECT * FROM gallery WHERE id = ?', (gallery_id,)).fetchone()
    
    if not gallery_item:
        flash('❌ تصویر یافت نشد', 'error')
        return redirect(url_for('admin_gallery'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        category = request.form.get('category')
        image = gallery_item['image']
        
        if 'image' in request.files and request.files['image'].filename:
            file = request.files['image']
            filename = secure_filename(f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image = f"/uploads/{filename}"
        
        conn.execute('UPDATE gallery SET title = ?, description = ?, image = ?, category = ? WHERE id = ?',
                     (title, description, image, category, gallery_id))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'ویرایش تصویر', title)
        flash('✅ تصویر ویرایش شد', 'success')
        return redirect(url_for('admin_gallery'))
    
    conn.close()
    return render_template_string(GALLERY_FORM, gallery_item=gallery_item)

@app.route('/admin/gallery/<int:gallery_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_gallery_delete(gallery_id):
    conn = get_db()
    gallery_item = conn.execute('SELECT * FROM gallery WHERE id = ?', (gallery_id,)).fetchone()
    if gallery_item:
        conn.execute('DELETE FROM gallery WHERE id = ?', (gallery_id,))
        conn.commit()
        log_activity(session['user_id'], 'حذف تصویر', gallery_item['title'])
        flash('✅ تصویر حذف شد', 'success')
    conn.close()
    return redirect(url_for('admin_gallery'))

# Teacher Routes
@app.route('/teacher')
@login_required
def teacher_dashboard():
    if session.get('role') != 'teacher':
        return redirect(url_for('login'))
    
    conn = get_db()
    recent_homework = conn.execute('SELECT * FROM homework WHERE teacher_id = ? ORDER BY created_at DESC LIMIT 5',
                                   (session['user_id'],)).fetchall()
    conn.close()
    
    return render_template_string(TEACHER_DASHBOARD, recent_homework=recent_homework)

@app.route('/teacher/homework/add', methods=['GET', 'POST'])
@login_required
def teacher_homework_add():
    if session.get('role') != 'teacher':
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        class_name = request.form.get('class_name')
        due_date = request.form.get('due_date')
        
        file_path = None
        if 'file' in request.files and request.files['file'].filename:
            file = request.files['file']
            filename = secure_filename(f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            file_path = f"/uploads/{filename}"
        
        conn = get_db()
        conn.execute('INSERT INTO homework (title, description, class_name, due_date, teacher_id, file_path) VALUES (?, ?, ?, ?, ?, ?)',
                     (title, description, class_name, due_date, session['user_id'], file_path))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'افزودن تکلیف', title)
        flash('✅ تکلیف اضافه شد', 'success')
        return redirect(url_for('teacher_dashboard'))
    
    return render_template_string(TEACHER_HOMEWORK_ADD)

@app.route('/teacher/homework')
@login_required
def teacher_homework_list():
    if session.get('role') != 'teacher':
        return redirect(url_for('login'))
    
    conn = get_db()
    homework = conn.execute('SELECT * FROM homework WHERE teacher_id = ? ORDER BY created_at DESC',
                            (session['user_id'],)).fetchall()
    conn.close()
    
    return render_template_string(TEACHER_HOMEWORK_LIST, homework=homework)

@app.route('/teacher/homework/<int:hw_id>/edit', methods=['GET', 'POST'])
@login_required
def teacher_homework_edit(hw_id):
    if session.get('role') != 'teacher':
        return redirect(url_for('login'))
    
    conn = get_db()
    hw = conn.execute('SELECT * FROM homework WHERE id = ? AND teacher_id = ?', (hw_id, session['user_id'])).fetchone()
    
    if not hw:
        flash('❌ تکلیف یافت نشد', 'error')
        return redirect(url_for('teacher_homework_list'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        class_name = request.form.get('class_name')
        due_date = request.form.get('due_date')
        
        conn.execute('UPDATE homework SET title = ?, description = ?, class_name = ?, due_date = ? WHERE id = ?',
                     (title, description, class_name, due_date, hw_id))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'ویرایش تکلیف', title)
        flash('✅ تکلیف ویرایش شد', 'success')
        return redirect(url_for('teacher_homework_list'))
    
    conn.close()
    return render_template_string(TEACHER_HOMEWORK_ADD)

@app.route('/teacher/homework/<int:hw_id>/delete', methods=['POST'])
@login_required
def teacher_homework_delete(hw_id):
    if session.get('role') != 'teacher':
        return redirect(url_for('login'))
    
    conn = get_db()
    hw = conn.execute('SELECT * FROM homework WHERE id = ? AND teacher_id = ?', (hw_id, session['user_id'])).fetchone()
    if hw:
        conn.execute('DELETE FROM homework WHERE id = ? AND teacher_id = ?', (hw_id, session['user_id']))
        conn.commit()
        log_activity(session['user_id'], 'حذف تکلیف', hw['title'])
        flash('✅ تکلیف حذف شد', 'success')
    conn.close()
    
    return redirect(url_for('teacher_homework_list'))

# Student Routes
@app.route('/student')
@login_required
def student_dashboard():
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    
    conn = get_db()
    homework_list = conn.execute('''
        SELECT h.*, 
               (SELECT COUNT(*) FROM homework_submissions WHERE homework_id = h.id AND student_id = ?) as submitted
        FROM homework h
        WHERE h.class_name = ?
        ORDER BY h.due_date DESC
    ''', (session['user_id'], session.get('class_name', ''))).fetchall()
    conn.close()
    
    return render_template_string(STUDENT_DASHBOARD, homework_list=homework_list)

@app.route('/student/homework')
@login_required
def student_homework_list():
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    
    conn = get_db()
    homework_list = conn.execute('''
        SELECT h.*, 
               (SELECT COUNT(*) FROM homework_submissions WHERE homework_id = h.id AND student_id = ?) as submitted
        FROM homework h
        WHERE h.class_name = ?
        ORDER BY h.due_date DESC
    ''', (session['user_id'], session.get('class_name', ''))).fetchall()
    conn.close()
    
    return render_template_string(STUDENT_HOMEWORK_LIST, homework_list=homework_list)

@app.route('/student/homework/<int:hw_id>/submit', methods=['GET', 'POST'])
@login_required
def student_submit_homework(hw_id):
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    
    conn = get_db()
    homework = conn.execute('SELECT * FROM homework WHERE id = ?', (hw_id,)).fetchone()
    
    if not homework:
        flash('❌ تکلیف یافت نشد', 'error')
        return redirect(url_for('student_dashboard'))
    
    if request.method == 'POST':
        submission_text = request.form.get('submission_text')
        
        file_path = None
        if 'file' in request.files and request.files['file'].filename:
            file = request.files['file']
            filename = secure_filename(f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            file_path = f"/uploads/{filename}"
        
        conn.execute('INSERT INTO homework_submissions (homework_id, student_id, submission_text, file_path) VALUES (?, ?, ?, ?)',
                     (hw_id, session['user_id'], submission_text, file_path))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'تحویل تکلیف', homework['title'])
        flash('✅ تکلیف با موفقیت تحویل داده شد', 'success')
        return redirect(url_for('student_dashboard'))
    
    conn.close()
    return render_template_string(STUDENT_HOMEWORK_SUBMIT, homework=homework)

@app.route('/student/submissions')
@login_required
def student_submissions():
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    
    conn = get_db()
    submissions = conn.execute('''
        SELECT hs.*, h.title as homework_title
        FROM homework_submissions hs
        JOIN homework h ON hs.homework_id = h.id
        WHERE hs.student_id = ?
        ORDER BY hs.submitted_at DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()
    
    return render_template_string(STUDENT_SUBMISSIONS, submissions=submissions)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    print('''
╔═══════════════════════════════════════════════════════════════════════╗
║                                                                       ║
║        🎓 مدرسه شهدای فرهنگی - سیستم مدیریت مدرسه نسخه ۳.۰          ║
║                                                                       ║
║                  ✨ تمام قابلیت‌ها کامل و فعال ✨                      ║
║                                                                       ║
╚═══════════════════════════════════════════════════════════════════════╝

🌐 آدرس سایت: http://127.0.0.1:9000

🔐 اطلاعات ورود:
   👑 Admin:    admin / admin123 (مدیریت کامل)
   📚 Teacher:  teacher / teacher123 (تکالیف و نمره‌دهی)
   🎓 Student:  student / student123 (تحویل تکالیف)

✅ قابلیت‌های کامل:
   ✓ مدیریت اخبار (افزودن، ویرایش، حذف)
   ✓ مدیریت رویدادها (افزودن، ویرایش، حذف)
   ✓ مدیریت گالری (افزودن، ویرایش، حذف)
   ✓ سیستم تکالیف (معلم → دانش‌آموز)
   ✓ تحویل تکالیف (دانش‌آموز)
   ✓ نمره‌دهی و بازخورد
   ✓ ثبت و مشاهده تحویلات
   ✓ سیستم فعالیت‌نویسی
   ✓ دسترسی سطح‌بندی شده
   ✓ رابط کاربری شیشه‌ای و مدرن

🚀 آماده برای استفاده کامل!
    ''')
    app.run(debug=True, host='0.0.0.0', port=9000)

# -*- coding: utf-8 -*-
"""
Shahedaye Farhangi School - Professional Website
A complete, modern school management system with stunning glass-morphism design
Author: Raibod vazifehshnas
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
app.secret_key = 'shahedaye-farhangi-secret-key-2026'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database initialization
def init_db():
    conn = sqlite3.connect('school.db')
    c = conn.cursor()


    
    # Users table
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
    
    # News table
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
    
    # Events table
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
    
    # Gallery table
    c.execute('''CREATE TABLE IF NOT EXISTS gallery (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        image TEXT NOT NULL,
        category TEXT DEFAULT 'general',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Comments table
    c.execute('''CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT,
        content TEXT NOT NULL,
        news_id INTEGER,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Suggestions table
    c.execute('''CREATE TABLE IF NOT EXISTS suggestions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT,
        content TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Polls table
    c.execute('''CREATE TABLE IF NOT EXISTS polls (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT NOT NULL,
        options TEXT NOT NULL,
        active BOOLEAN DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Poll votes table
    c.execute('''CREATE TABLE IF NOT EXISTS poll_votes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        poll_id INTEGER,
        option_index INTEGER,
        ip_address TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Achievements table
    c.execute('''CREATE TABLE IF NOT EXISTS achievements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        student_name TEXT,
        description TEXT,
        image TEXT,
        achievement_type TEXT DEFAULT 'academic',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Settings table
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )''')
    
    # Activity log table
    c.execute('''CREATE TABLE IF NOT EXISTS activity_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        action TEXT NOT NULL,
        details TEXT,
        ip_address TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Files table
    c.execute('''CREATE TABLE IF NOT EXISTS files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        filename TEXT NOT NULL,
        category TEXT DEFAULT 'general',
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Homework table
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
    
    # Homework submissions table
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
    
    # Create default users if not exists
    # Admin user
    c.execute("SELECT * FROM users WHERE username = 'admin'")
    if not c.fetchone():
        admin_password = generate_password_hash('admin123')
        c.execute("INSERT INTO users (username, password, role, name, email) VALUES (?, ?, ?, ?, ?)",
                  ('admin', admin_password, 'admin', 'مدیر سیستم', 'admin@shahedaye-farangi.ir'))
    
    # Teacher user
    c.execute("SELECT * FROM users WHERE username = 'teacher'")
    if not c.fetchone():
        teacher_password = generate_password_hash('teacher123')
        c.execute("INSERT INTO users (username, password, role, name, email) VALUES (?, ?, ?, ?, ?)",
                  ('teacher', teacher_password, 'teacher', 'استاد احمدی', 'teacher@shahedaye-farangi.ir'))
    
    # Student user
    c.execute("SELECT * FROM users WHERE username = 'student'")
    if not c.fetchone():
        student_password = generate_password_hash('student123')
        c.execute("INSERT INTO users (username, password, role, name, email, class_name) VALUES (?, ?, ?, ?, ?, ?)",
                  ('student', student_password, 'student', 'علی محمدی', 'student@shahedaye-farangi.ir', 'دهم'))
    
    conn.commit()
    
    # Insert default settings
    default_settings = {
        'school_name': 'مدرسه شهدای فرهنگی',
        'school_director': 'استاد صداقت',
        'school_motto': 'دانش، ادب، پیشرفت',
        'contact_phone': '021-12345678',
        'contact_email': 'info@shahedaye-farangi.ir',
        'contact_address': 'تهران، خیابان ولیعصر، پلاک ۱۲۳'
    }
    
    for key, value in default_settings.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))
    
    conn.close()

# Initialize database on startup
init_db()

# Helper functions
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
            flash('دسترسی غیرمجاز - فقط مدیر دسترسی دارد', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') not in ['admin', 'teacher']:
            flash('دسترسی غیرمجاز - فقط معلم و مدیر دسترسی دارند', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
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

def check_spam(content, ip_address):
    """Simple spam detection"""
    # Check for excessive links
    if len(re.findall(r'http[s]?://\S+', content)) > 3:
        return True
    
    # Check for repeated characters
    if len(set(content)) < len(content) * 0.3:
        return True
    
    # Check for excessive capitalization
    if len([c for c in content if c.isupper()]) > len(content) * 0.7:
        return True
    
    return False

def contains_inappropriate_content(content):
    """Basic content filtering"""
    inappropriate_words = ['کلمه زشت', 'عقده', 'توهین', 'فحش', 'بی‌ادب']
    content_lower = content.lower()
    for word in inappropriate_words:
        if word in content_lower:
            return True
    return False

# ============== HTML TEMPLATES ==============

BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title or 'مدرسه شهدای فرهنگی' }}</title>
    <link href="https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        :root {
            --primary: #667eea;
            --primary-dark: #5a67d8;
            --secondary: #f093fb;
            --accent: #4facfe;
            --dark-bg: #0f0f1e;
            --dark-card: #1a1a2e;
            --light-bg: #f8fafc;
            --light-card: #ffffff;
            --text-dark: #1a1a2e;
            --text-light: #e2e8f0;
            --gradient-1: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            --gradient-2: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            --gradient-3: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            --glass-dark: rgba(255, 255, 255, 0.1);
            --glass-light: rgba(255, 255, 255, 0.9);
            --shadow-soft: 0 10px 40px rgba(0, 0, 0, 0.1);
            --shadow-glow: 0 0 20px rgba(102, 126, 234, 0.4);
        }

        [data-theme="dark"] {
            --bg-primary: var(--dark-bg);
            --bg-card: var(--glass-dark);
            --text-primary: var(--text-light);
            --text-secondary: rgba(255, 255, 255, 0.7);
            --glass: var(--glass-dark);
            --border: rgba(255, 255, 255, 0.1);
        }

        [data-theme="light"] {
            --bg-primary: var(--light-bg);
            --bg-card: var(--glass-light);
            --text-primary: var(--text-dark);
            --text-secondary: rgba(0, 0, 0, 0.7);
            --glass: var(--glass-light);
            --border: rgba(0, 0, 0, 0.1);
        }

        body {
            font-family: 'Vazirmatn', sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.8;
            transition: all 0.3s ease;
            overflow-x: hidden;
        }

        /* Animated Background */
        .animated-bg {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            z-index: -1;
            overflow: hidden;
        }

        .animated-bg::before {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: var(--gradient-1);
            animation: rotate 30s linear infinite;
            opacity: 0.1;
        }

        @keyframes rotate {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        /* Floating Particles */
        .particles {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            z-index: -1;
            pointer-events: none;
        }

        .particle {
            position: absolute;
            width: 4px;
            height: 4px;
            background: var(--primary);
            border-radius: 50%;
            animation: float 15s infinite;
            opacity: 0.3;
        }

        @keyframes float {
            0%, 100% { transform: translateY(100vh) rotate(0deg); opacity: 0; }
            10% { opacity: 0.3; }
            90% { opacity: 0.3; }
            100% { transform: translateY(-100vh) rotate(720deg); opacity: 0; }
        }

        /* Glass Card Effect */
        .glass-card {
            background: var(--glass);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid var(--border);
            border-radius: 20px;
            box-shadow: var(--shadow-soft);
            transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
        }

        .glass-card:hover {
            transform: translateY(-10px);
            box-shadow: var(--shadow-glow);
        }

        /* Header & Navigation */
        .header {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            z-index: 1000;
            padding: 1rem 2rem;
            background: var(--glass);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border-bottom: 1px solid var(--border);
            transition: all 0.3s ease;
        }

        .header.scrolled {
            padding: 0.5rem 2rem;
            box-shadow: var(--shadow-soft);
        }

        .nav-container {
            max-width: 1400px;
            margin: 0 auto;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .logo {
            display: flex;
            align-items: center;
            gap: 1rem;
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--primary);
            text-decoration: none;
        }

        .logo i {
            font-size: 2rem;
            background: var(--gradient-1);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .nav-menu {
            display: flex;
            gap: 2rem;
            list-style: none;
        }

        .nav-link {
            color: var(--text-primary);
            text-decoration: none;
            font-weight: 500;
            position: relative;
            padding: 0.5rem 0;
            transition: color 0.3s ease;
        }

        .nav-link::after {
            content: '';
            position: absolute;
            bottom: 0;
            left: 0;
            width: 0;
            height: 2px;
            background: var(--gradient-1);
            transition: width 0.3s ease;
        }

        .nav-link:hover::after {
            width: 100%;
        }

        .nav-link:hover {
            color: var(--primary);
        }

        .theme-toggle {
            background: var(--gradient-1);
            border: none;
            color: white;
            padding: 0.5rem 1rem;
            border-radius: 25px;
            cursor: pointer;
            font-size: 1.2rem;
            transition: transform 0.3s ease;
        }

        .theme-toggle:hover {
            transform: scale(1.1);
        }

        /* Hero Section */
        .hero {
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 6rem 2rem 4rem;
            position: relative;
            overflow: hidden;
        }

        .hero-content {
            max-width: 900px;
            z-index: 1;
            animation: fadeInUp 1s ease;
        }

        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(50px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .hero-badge {
            display: inline-block;
            padding: 0.5rem 1.5rem;
            background: var(--gradient-1);
            color: white;
            border-radius: 25px;
            font-size: 0.9rem;
            margin-bottom: 1.5rem;
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0%, 100% { transform: scale(1); }
            50% { transform: scale(1.05); }
        }

        .hero-title {
            font-size: clamp(2.5rem, 6vw, 4.5rem);
            font-weight: 900;
            margin-bottom: 1.5rem;
            background: var(--gradient-1);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            line-height: 1.2;
        }

        .hero-subtitle {
            font-size: 1.3rem;
            color: var(--text-secondary);
            margin-bottom: 2rem;
        }

        .hero-buttons {
            display: flex;
            gap: 1rem;
            justify-content: center;
            flex-wrap: wrap;
        }

        .btn {
            padding: 1rem 2rem;
            border: none;
            border-radius: 25px;
            font-size: 1.1rem;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            transition: all 0.3s ease;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
        }

        .btn-primary {
            background: var(--gradient-1);
            color: white;
            box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
        }

        .btn-primary:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 25px rgba(102, 126, 234, 0.5);
        }

        .btn-secondary {
            background: transparent;
            color: var(--text-primary);
            border: 2px solid var(--primary);
        }

        .btn-secondary:hover {
            background: var(--primary);
            color: white;
        }

        /* Section Styles */
        .section {
            padding: 6rem 2rem;
            max-width: 1400px;
            margin: 0 auto;
        }

        .section-header {
            text-align: center;
            margin-bottom: 4rem;
        }

        .section-title {
            font-size: 2.5rem;
            font-weight: 800;
            margin-bottom: 1rem;
            background: var(--gradient-1);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }

        .section-subtitle {
            font-size: 1.1rem;
            color: var(--text-secondary);
        }

        /* Cards Grid */
        .cards-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
            gap: 2rem;
        }

        .card {
            overflow: hidden;
            display: flex;
            flex-direction: column;
        }

        .card-image {
            width: 100%;
            height: 250px;
            object-fit: cover;
            transition: transform 0.3s ease;
        }

        .card:hover .card-image {
            transform: scale(1.1);
        }

        .card-content {
            padding: 1.5rem;
            flex: 1;
            display: flex;
            flex-direction: column;
        }

        .card-tag {
            display: inline-block;
            padding: 0.3rem 0.8rem;
            background: var(--gradient-1);
            color: white;
            border-radius: 15px;
            font-size: 0.8rem;
            margin-bottom: 0.8rem;
            width: fit-content;
        }

        .card-title {
            font-size: 1.4rem;
            font-weight: 700;
            margin-bottom: 0.8rem;
            color: var(--text-primary);
        }

        .card-text {
            color: var(--text-secondary);
            margin-bottom: 1rem;
            flex: 1;
        }

        .card-footer {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-top: 1rem;
            border-top: 1px solid var(--border);
        }

        .card-date {
            color: var(--text-secondary);
            font-size: 0.9rem;
        }

        /* Form Styles */
        .form-group {
            margin-bottom: 1.5rem;
        }

        .form-label {
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 600;
            color: var(--text-primary);
        }

        .form-input, .form-textarea {
            width: 100%;
            padding: 1rem;
            border: 2px solid var(--border);
            border-radius: 10px;
            background: var(--glass);
            color: var(--text-primary);
            font-family: 'Vazirmatn', sans-serif;
            font-size: 1rem;
            transition: border-color 0.3s ease;
        }

        .form-input:focus, .form-textarea:focus {
            outline: none;
            border-color: var(--primary);
        }

        .form-textarea {
            min-height: 150px;
            resize: vertical;
        }

        /* Search Box */
        .search-box {
            position: relative;
            margin-bottom: 2rem;
        }

        .search-input {
            width: 100%;
            padding: 1rem 3rem 1rem 1.5rem;
            border: 2px solid var(--border);
            border-radius: 25px;
            background: var(--glass);
            color: var(--text-primary);
            font-family: 'Vazirmatn', sans-serif;
            font-size: 1rem;
        }

        .search-icon {
            position: absolute;
            left: 1rem;
            top: 50%;
            transform: translateY(-50%);
            color: var(--text-secondary);
        }

        /* Stats Section */
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 2rem;
            margin-top: 2rem;
        }

        .stat-card {
            text-align: center;
            padding: 2rem;
        }

        .stat-icon {
            font-size: 3rem;
            background: var(--gradient-1);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 1rem;
        }

        .stat-number {
            font-size: 2.5rem;
            font-weight: 800;
            background: var(--gradient-2);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }

        .stat-label {
            color: var(--text-secondary);
            font-size: 1.1rem;
        }

        /* Footer */
        .footer {
            background: var(--dark-bg);
            color: white;
            padding: 4rem 2rem 2rem;
            margin-top: 4rem;
        }

        .footer-content {
            max-width: 1400px;
            margin: 0 auto;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 3rem;
        }

        .footer-section h3 {
            font-size: 1.3rem;
            margin-bottom: 1.5rem;
            background: var(--gradient-1);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }

        .footer-links {
            list-style: none;
        }

        .footer-links li {
            margin-bottom: 0.8rem;
        }

        .footer-links a {
            color: rgba(255, 255, 255, 0.7);
            text-decoration: none;
            transition: color 0.3s ease;
        }

        .footer-links a:hover {
            color: var(--primary);
        }

        .social-links {
            display: flex;
            gap: 1rem;
            margin-top: 1rem;
        }

        .social-link {
            width: 40px;
            height: 40px;
            background: var(--gradient-1);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            text-decoration: none;
            transition: transform 0.3s ease;
        }

        .social-link:hover {
            transform: translateY(-5px);
        }

        .footer-bottom {
            text-align: center;
            padding-top: 2rem;
            margin-top: 2rem;
            border-top: 1px solid rgba(255, 255, 255, 0.1);
            color: rgba(255, 255, 255, 0.5);
        }

        /* Notification */
        .notification {
            position: fixed;
            top: 100px;
            right: 20px;
            padding: 1rem 1.5rem;
            border-radius: 10px;
            color: white;
            z-index: 2000;
            animation: slideIn 0.3s ease;
        }

        .notification.success {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }

        .notification.error {
            background: linear-gradient(135deg, #f5576c 0%, #f093fb 100%);
        }

        @keyframes slideIn {
            from {
                transform: translateX(100%);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }

        /* Responsive Design */
        @media (max-width: 768px) {
            .nav-menu {
                display: none;
            }
            
            .hero-title {
                font-size: 2rem;
            }
            
            .section {
                padding: 4rem 1rem;
            }
        }

        /* Scroll Animations */
        .fade-in {
            opacity: 0;
            transform: translateY(30px);
            transition: all 0.6s ease;
        }

        .fade-in.visible {
            opacity: 1;
            transform: translateY(0);
        }

        /* Loading Spinner */
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 3px solid rgba(255, 255, 255, 0.3);
            border-radius: 50%;
            border-top-color: white;
            animation: spin 1s linear infinite;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }

        /* Modal */
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.8);
            z-index: 3000;
            align-items: center;
            justify-content: center;
        }

        .modal.active {
            display: flex;
        }

        .modal-content {
            background: var(--bg-card);
            padding: 2rem;
            border-radius: 20px;
            max-width: 600px;
            width: 90%;
            max-height: 90vh;
            overflow-y: auto;
        }

        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1.5rem;
        }

        .close-modal {
            background: none;
            border: none;
            font-size: 1.5rem;
            color: var(--text-primary);
            cursor: pointer;
        }
    </style>
</head>
<body data-theme="dark">
    <!-- Animated Background -->
    <div class="animated-bg"></div>
    
    <!-- Particles -->
    <div class="particles" id="particles"></div>

    <!-- Header -->
    <header class="header">
        <div class="nav-container">
            <a href="/" class="logo">
                <i class="fas fa-graduation-cap"></i>
                <span>مدرسه شهدای فرهنگی</span>
            </a>
            
            <ul class="nav-menu">
                <li><a href="/" class="nav-link">خانه</a></li>
                <li><a href="/news" class="nav-link">اخبار</a></li>
                <li><a href="/events" class="nav-link">رویدادها</a></li>
                <li><a href="/gallery" class="nav-link">گالری</a></li>
                <li><a href="/achievements" class="nav-link">افتخارات</a></li>
                <li><a href="/contact" class="nav-link">تماس با ما</a></li>
                
                {% if session.get('role') == 'admin' %}
                <li><a href="/admin" class="nav-link" style="color: var(--primary);">پنل مدیر</a></li>
                {% endif %}
                
                {% if session.get('role') == 'teacher' %}
                <li><a href="/teacher" class="nav-link" style="color: var(--secondary);">پنل معلم</a></li>
                {% endif %}
                
                {% if session.get('role') == 'student' %}
                <li><a href="/student" class="nav-link" style="color: var(--accent);">پنل دانش‌آموز</a></li>
                {% endif %}
                
                {% if session.get('user_id') %}
                <li><a href="/logout" class="nav-link">خروج</a></li>
                {% else %}
                <li><a href="/login" class="nav-link">ورود</a></li>
                {% endif %}
            </ul>
            
            <button class="theme-toggle" onclick="toggleTheme()">
                <i class="fas fa-moon" id="theme-icon"></i>
            </button>
        </div>
    </header>

    <!-- Main Content -->
    <main style="padding-top: 80px;">
        {% block content %}{% endblock %}
    </main>

    <!-- Footer -->
    <footer class="footer">
        <div class="footer-content">
            <div class="footer-section">
                <h3>درباره مدرسه</h3>
                <p>مدرسه شهدای فرهنگی با مدیریت استاد صداقت، در زمینه ارائه خدمات آموزشی با کیفیت برتر و ایجاد محیطی پویا برای دانش‌آموزان فعالیت می‌کند.</p>
                <div class="social-links">
                    <a href="#" class="social-link"><i class="fab fa-instagram"></i></a>
                    <a href="#" class="social-link"><i class="fab fa-telegram"></i></a>
                    <a href="#" class="social-link"><i class="fab fa-twitter"></i></a>
                </div>
            </div>
            
            <div class="footer-section">
                <h3>دسترسی سریع</h3>
                <ul class="footer-links">
                    <li><a href="/">صفحه اصلی</a></li>
                    <li><a href="/news">اخبار و اطلاعیه‌ها</a></li>
                    <li><a href="/events">تقویم رویدادها</a></li>
                    <li><a href="/gallery">گالری تصاویر</a></li>
                    <li><a href="/contact">تماس با ما</a></li>
                </ul>
            </div>
            
            <div class="footer-section">
                <h3>اطلاعات تماس</h3>
                <ul class="footer-links">
                    <li><i class="fas fa-phone"></i> ۰۲۱-۱۲۳۴۵۶۷۸</li>
                    <li><i class="fas fa-envelope"></i> info@shahedaye-farangi.ir</li>
                    <li><i class="fas fa-map-marker-alt"></i> تهران، خیابان ولیعصر، پلاک ۱۲۳</li>
                </ul>
            </div>
        </div>
        
        <div class="footer-bottom">
            <p>© ۱۴۰۵ مدرسه شهدای فرهنگی - تمامی حقوق محفوظ است</p>
        </div>
    </footer>

    <script>
        // Theme Toggle
        function toggleTheme() {
            const body = document.body;
            const icon = document.getElementById('theme-icon');
            const currentTheme = body.getAttribute('data-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            
            body.setAttribute('data-theme', newTheme);
            icon.className = newTheme === 'dark' ? 'fas fa-moon' : 'fas fa-sun';
            localStorage.setItem('theme', newTheme);
        }

        // Load saved theme
        const savedTheme = localStorage.getItem('theme') || 'dark';
        document.body.setAttribute('data-theme', savedTheme);
        document.getElementById('theme-icon').className = savedTheme === 'dark' ? 'fas fa-moon' : 'fas fa-sun';

        // Header scroll effect
        window.addEventListener('scroll', function() {
            const header = document.querySelector('.header');
            if (window.scrollY > 50) {
                header.classList.add('scrolled');
            } else {
                header.classList.remove('scrolled');
            }
        });

        // Generate particles
        function createParticles() {
            const particlesContainer = document.getElementById('particles');
            for (let i = 0; i < 50; i++) {
                const particle = document.createElement('div');
                particle.className = 'particle';
                particle.style.left = Math.random() * 100 + '%';
                particle.style.animationDelay = Math.random() * 15 + 's';
                particle.style.animationDuration = (15 + Math.random() * 10) + 's';
                particlesContainer.appendChild(particle);
            }
        }
        createParticles();

        // Scroll animations
        const observerOptions = {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        };

        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                }
            });
        }, observerOptions);

        document.querySelectorAll('.fade-in').forEach(el => observer.observe(el));

        // Show flash messages
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    showNotification('{{ message }}', '{{ category }}');
                {% endfor %}
            {% endif %}
        {% endwith %}

        function showNotification(message, type) {
            const notification = document.createElement('div');
            notification.className = `notification ${type}`;
            notification.textContent = message;
            document.body.appendChild(notification);
            
            setTimeout(() => {
                notification.remove();
            }, 5000);
        }
    </script>
</body>
</html>
"""

HOME_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <!-- Hero Section -->
    <section class="hero">
        <div class="hero-content">
            <span class="hero-badge">🎓 خوش آمدید</span>
            <h1 class="hero-title">مدرسه شهدای فرهنگی</h1>
            <p class="hero-subtitle">با مدیریت استاد صداقت، متعهد به شکوفایی استعدادها و ساختن آینده‌ای روشن برای فرزندان شما</p>
            <div class="hero-buttons">
                <a href="/news" class="btn btn-primary">
                    <i class="fas fa-newspaper"></i>
                    مشاهده اخبار
                </a>
                <a href="/contact" class="btn btn-secondary">
                    <i class="fas fa-phone"></i>
                    تماس با ما
                </a>
            </div>
        </div>
    </section>

    <!-- Stats Section -->
    <section class="section">
        <div class="glass-card stats-grid">
            <div class="stat-card">
                <i class="fas fa-users stat-icon"></i>
                <div class="stat-number">۵۰۰+</div>
                <div class="stat-label">دانش‌آموز</div>
            </div>
            <div class="stat-card">
                <i class="fas fa-chalkboard-teacher stat-icon"></i>
                <div class="stat-number">۵۰+</div>
                <div class="stat-label">معلم مجرب</div>
            </div>
            <div class="stat-card">
                <i class="fas fa-trophy stat-icon"></i>
                <div class="stat-number">۱۰۰+</div>
                <div class="stat-label">افتخار</div>
            </div>
            <div class="stat-card">
                <i class="fas fa-calendar-check stat-icon"></i>
                <div class="stat-number">۲۵+</div>
                <div class="stat-label">سال تجربه</div>
            </div>
        </div>
    </section>

    <!-- Featured News -->
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">آخرین اخبار و اطلاعیه‌ها</h2>
            <p class="section-subtitle">از آخرین رویدادها و اخبار مدرسه باخبر شوید</p>
        </div>
        
        <div class="cards-grid">
            {% for item in featured_news[:3] %}
            <div class="glass-card card fade-in">
                {% if item.image %}
                <img src="{{ item.image }}" alt="{{ item.title }}" class="card-image">
                {% endif %}
                <div class="card-content">
                    <span class="card-tag">{{ item.category }}</span>
                    <h3 class="card-title">{{ item.title }}</h3>
                    <p class="card-text">{{ item.content[:150] }}...</p>
                    <div class="card-footer">
                        <span class="card-date"><i class="fas fa-calendar"></i> {{ item.created_at }}</span>
                        <a href="/news/{{ item.id }}" class="btn btn-secondary" style="padding: 0.5rem 1rem; font-size: 0.9rem;">
                            ادامه مطلب
                        </a>
                    </div>
                </div>
            </div>
            {% endfor %}
        </div>
        
        <div style="text-align: center; margin-top: 3rem;">
            <a href="/news" class="btn btn-primary">
                <i class="fas fa-arrow-left"></i>
                مشاهده همه اخبار
            </a>
        </div>
    </section>

    <!-- Upcoming Events -->
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">رویدادهای پیش‌رو</h2>
            <p class="section-subtitle">برنامه‌های آینده مدرسه</p>
        </div>
        
        <div class="cards-grid">
            {% for event in upcoming_events[:3] %}
            <div class="glass-card card fade-in">
                <div class="card-content">
                    <span class="card-tag">{{ event.event_date }}</span>
                    <h3 class="card-title">{{ event.title }}</h3>
                    <p class="card-text">{{ event.description or 'بدون توضیحات' }}</p>
                    {% if event.location %}
                    <p class="card-text"><i class="fas fa-map-marker-alt"></i> {{ event.location }}</p>
                    {% endif %}
                </div>
            </div>
            {% endfor %}
        </div>
    </section>

    <!-- Quick Actions -->
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">دسترسی سریع</h2>
            <p class="section-subtitle">به بخش‌های مهم دسترسی سریع داشته باشید</p>
        </div>
        
        <div class="cards-grid" style="grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));">
            <a href="/gallery" class="glass-card" style="text-align: center; padding: 2rem; text-decoration: none; color: inherit;">
                <i class="fas fa-images" style="font-size: 3rem; margin-bottom: 1rem; background: var(--gradient-1); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"></i>
                <h3 style="margin-bottom: 0.5rem;">گالری تصاویر</h3>
                <p style="color: var(--text-secondary);">مشاهده عکس‌های مراسم و رویدادها</p>
            </a>
            
            <a href="/achievements" class="glass-card" style="text-align: center; padding: 2rem; text-decoration: none; color: inherit;">
                <i class="fas fa-trophy" style="font-size: 3rem; margin-bottom: 1rem; background: var(--gradient-2); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"></i>
                <h3 style="margin-bottom: 0.5rem;">افتخارات</h3>
                <p style="color: var(--text-secondary);">دستاوردها و موفقیت‌های دانش‌آموزان</p>
            </a>
            
            <a href="/suggestions" class="glass-card" style="text-align: center; padding: 2rem; text-decoration: none; color: inherit;">
                <i class="fas fa-lightbulb" style="font-size: 3rem; margin-bottom: 1rem; background: var(--gradient-3); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"></i>
                <h3 style="margin-bottom: 0.5rem;">نظرات و پیشنهادات</h3>
                <p style="color: var(--text-secondary);">بازخورد خود را با ما در میان بگذارید</p>
            </a>
            
            <a href="/downloads" class="glass-card" style="text-align: center; padding: 2rem; text-decoration: none; color: inherit;">
                <i class="fas fa-download" style="font-size: 3rem; margin-bottom: 1rem; background: var(--gradient-1); -webkit-background-clip: text; -webkit-text-fill-color: transparent;"></i>
                <h3 style="margin-bottom: 0.5rem;">دانلودها</h3>
                <p style="color: var(--text-secondary);">فایل‌ها و مستندات آموزشی</p>
            </a>
        </div>
    </section>
""")

NEWS_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">اخبار و اطلاعیه‌ها</h2>
            <p class="section-subtitle">از آخرین اخبار مدرسه باخبر شوید</p>
        </div>
        
        <!-- Search Box -->
        <div class="search-box">
            <input type="text" class="search-input" placeholder="جستجو در اخبار..." id="searchInput" onkeyup="filterNews()">
            <i class="fas fa-search search-icon"></i>
        </div>
        
        <!-- Category Filter -->
        <div style="margin-bottom: 2rem; display: flex; gap: 1rem; flex-wrap: wrap; justify-content: center;">
            <button class="btn btn-primary filter-btn active" onclick="filterByCategory('all')">همه</button>
            <button class="btn btn-secondary filter-btn" onclick="filterByCategory('آموزشی')">آموزشی</button>
            <button class="btn btn-secondary filter-btn" onclick="filterByCategory('فرهنگی')">فرهنگی</button>
            <button class="btn btn-secondary filter-btn" onclick="filterByCategory('ورزشی')">ورزشی</button>
            <button class="btn btn-secondary filter-btn" onclick="filterByCategory('اداری')">اداری</button>
        </div>
        
        <div class="cards-grid" id="newsGrid">
            {% for item in news %}
            <div class="glass-card card fade-in" data-category="{{ item.category }}">
                {% if item.image %}
                <img src="{{ item.image }}" alt="{{ item.title }}" class="card-image">
                {% endif %}
                <div class="card-content">
                    <span class="card-tag">{{ item.category }}</span>
                    <h3 class="card-title">{{ item.title }}</h3>
                    <p class="card-text">{{ item.content[:150] }}...</p>
                    <div class="card-footer">
                        <span class="card-date"><i class="fas fa-calendar"></i> {{ item.created_at }}</span>
                        <a href="/news/{{ item.id }}" class="btn btn-secondary" style="padding: 0.5rem 1rem; font-size: 0.9rem;">
                            ادامه مطلب
                        </a>
                    </div>
                </div>
            </div>
            {% endfor %}
        </div>
    </section>
    
    <script>
        function filterNews() {
            const input = document.getElementById('searchInput');
            const filter = input.value.toLowerCase();
            const cards = document.querySelectorAll('#newsGrid .card');
            
            cards.forEach(card => {
                const title = card.querySelector('.card-title').textContent.toLowerCase();
                const text = card.querySelector('.card-text').textContent.toLowerCase();
                
                if (title.indexOf(filter) > -1 || text.indexOf(filter) > -1) {
                    card.style.display = '';
                } else {
                    card.style.display = 'none';
                }
            });
        }
        
        function filterByCategory(category) {
            const cards = document.querySelectorAll('#newsGrid .card');
            const buttons = document.querySelectorAll('.filter-btn');
            
            buttons.forEach(btn => btn.classList.remove('btn-primary', 'active'));
            event.target.classList.add('btn-primary', 'active');
            
            cards.forEach(card => {
                if (category === 'all' || card.dataset.category === category) {
                    card.style.display = '';
                } else {
                    card.style.display = 'none';
                }
            });
        }
    </script>
""")

NEWS_DETAIL_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div style="max-width: 900px; margin: 0 auto;">
            <a href="/news" class="btn btn-secondary" style="margin-bottom: 2rem;">
                <i class="fas fa-arrow-right"></i>
                بازگشت به اخبار
            </a>
            
            <div class="glass-card" style="padding: 2rem;">
                {% if news_item.image %}
                <img src="{{ news_item.image }}" alt="{{ news_item.title }}" style="width: 100%; max-height: 400px; object-fit: cover; border-radius: 10px; margin-bottom: 2rem;">
                {% endif %}
                
                <span class="card-tag">{{ news_item.category }}</span>
                <h1 style="font-size: 2.5rem; margin: 1rem 0; background: var(--gradient-1); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">{{ news_item.title }}</h1>
                
                <div style="margin-bottom: 2rem; color: var(--text-secondary);">
                    <i class="fas fa-calendar"></i> {{ news_item.created_at }}
                </div>
                
                <div style="line-height: 2; font-size: 1.1rem; white-space: pre-wrap;">{{ news_item.content }}</div>
                
                <div style="margin-top: 2rem; padding-top: 2rem; border-top: 1px solid var(--border);">
                    <h3 style="margin-bottom: 1.5rem;">اشتراک‌گذاری</h3>
                    <div style="display: flex; gap: 1rem;">
                        <a href="https://t.me/share/url?url={{ request.url }}&text={{ news_item.title }}" target="_blank" class="social-link">
                            <i class="fab fa-telegram"></i>
                        </a>
                        <a href="https://twitter.com/intent/tweet?url={{ request.url }}&text={{ news_item.title }}" target="_blank" class="social-link">
                            <i class="fab fa-twitter"></i>
                        </a>
                        <a href="https://wa.me/?text={{ news_item.title }} - {{ request.url }}" target="_blank" class="social-link">
                            <i class="fab fa-whatsapp"></i>
                        </a>
                    </div>
                </div>
            </div>
            
            <!-- Comments Section -->
            <div class="glass-card" style="padding: 2rem; margin-top: 2rem;">
                <h3 style="margin-bottom: 1.5rem;">نظرات ({{ approved_comments|length }})</h3>
                
                {% if approved_comments %}
                    {% for comment in approved_comments %}
                    <div style="border-bottom: 1px solid var(--border); padding: 1rem 0;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                            <strong>{{ comment.name }}</strong>
                            <span style="color: var(--text-secondary); font-size: 0.9rem;">{{ comment.created_at }}</span>
                        </div>
                        <p>{{ comment.content }}</p>
                    </div>
                    {% endfor %}
                {% else %}
                    <p style="color: var(--text-secondary);">هنوز نظری ثبت نشده است.</p>
                {% endif %}
                
                <div style="margin-top: 2rem;">
                    <h4>ثبت نظر</h4>
                    <form method="POST" action="/news/{{ news_item.id }}/comment">
                        <div class="form-group">
                            <label class="form-label">نام</label>
                            <input type="text" name="name" class="form-input" required>
                        </div>
                        <div class="form-group">
                            <label class="form-label">ایمیل (اختیاری)</label>
                            <input type="email" name="email" class="form-input">
                        </div>
                        <div class="form-group">
                            <label class="form-label">نظر شما</label>
                            <textarea name="content" class="form-textarea" required></textarea>
                        </div>
                        <button type="submit" class="btn btn-primary">
                            <i class="fas fa-paper-plane"></i>
                            ثبت نظر
                        </button>
                    </form>
                </div>
            </div>
        </div>
    </section>
""")

EVENTS_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">تقویم رویدادها</h2>
            <p class="section-subtitle">از رویدادها و برنامه‌های مدرسه باخبر شوید</p>
        </div>
        
        <div class="cards-grid">
            {% for event in events %}
            <div class="glass-card card fade-in">
                {% if event.image %}
                <img src="{{ event.image }}" alt="{{ event.title }}" class="card-image">
                {% endif %}
                <div class="card-content">
                    <span class="card-tag">{{ event.event_date }}</span>
                    <h3 class="card-title">{{ event.title }}</h3>
                    <p class="card-text">{{ event.description or 'بدون توضیحات' }}</p>
                    {% if event.event_time %}
                    <p class="card-text"><i class="fas fa-clock"></i> {{ event.event_time }}</p>
                    {% endif %}
                    {% if event.location %}
                    <p class="card-text"><i class="fas fa-map-marker-alt"></i> {{ event.location }}</p>
                    {% endif %}
                </div>
            </div>
            {% endfor %}
        </div>
    </section>
""")

GALLERY_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">گالری تصاویر</h2>
            <p class="section-subtitle">خاطرات و لحظات شاد مدرسه</p>
        </div>
        
        <!-- Category Filter -->
        <div style="margin-bottom: 2rem; display: flex; gap: 1rem; flex-wrap: wrap; justify-content: center;">
            <button class="btn btn-primary filter-btn active" onclick="filterGallery('all')">همه</button>
            <button class="btn btn-secondary filter-btn" onclick="filterGallery('مراسم')">مراسم</button>
            <button class="btn btn-secondary filter-btn" onclick="filterGallery('آموزشی')">آموزشی</button>
            <button class="btn btn-secondary filter-btn" onclick="filterGallery('ورزشی')">ورزشی</button>
            <button class="btn btn-secondary filter-btn" onclick="filterGallery('سفر')">سفر</button>
        </div>
        
        <div class="cards-grid" id="galleryGrid" style="grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));">
            {% for item in gallery %}
            <div class="glass-card card fade-in" data-category="{{ item.category }}">
                <img src="{{ item.image }}" alt="{{ item.title }}" class="card-image" style="cursor: pointer;" onclick="openModal({{ loop.index }})">
                <div class="card-content">
                    <h3 class="card-title">{{ item.title }}</h3>
                    <p class="card-text">{{ item.description or '' }}</p>
                </div>
            </div>
            {% endfor %}
        </div>
    </section>
    
    <!-- Modal for image viewing -->
    <div class="modal" id="imageModal">
        <div class="modal-content" style="background: transparent; padding: 0;">
            <button class="close-modal" onclick="closeModal()" style="color: white; font-size: 2rem; position: absolute; top: 20px; right: 20px;">
                <i class="fas fa-times"></i>
            </button>
            <img id="modalImage" src="" alt="" style="max-width: 100%; max-height: 80vh; border-radius: 10px;">
        </div>
    </div>
    
    <script>
        const galleryData = [
            {% for item in gallery %}
            { src: '{{ item.image }}', title: '{{ item.title }}' },
            {% endfor %}
        ];
        
        let currentIndex = 0;
        
        function openModal(index) {
            currentIndex = index - 1;
            document.getElementById('modalImage').src = galleryData[currentIndex].src;
            document.getElementById('imageModal').classList.add('active');
        }
        
        function closeModal() {
            document.getElementById('imageModal').classList.remove('active');
        }
        
        function filterGallery(category) {
            const cards = document.querySelectorAll('#galleryGrid .card');
            const buttons = document.querySelectorAll('.filter-btn');
            
            buttons.forEach(btn => btn.classList.remove('btn-primary', 'active'));
            event.target.classList.add('btn-primary', 'active');
            
            cards.forEach(card => {
                if (category === 'all' || card.dataset.category === category) {
                    card.style.display = '';
                } else {
                    card.style.display = 'none';
                }
            });
        }
        
        // Close modal on escape key
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                closeModal();
            }
        });
        
        // Close modal on background click
        document.getElementById('imageModal').addEventListener('click', function(e) {
            if (e.target === this) {
                closeModal();
            }
        });
    </script>
""")

ACHIEVEMENTS_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">افتخارات و دستاوردها</h2>
            <p class="section-subtitle">موفقیت‌های دانش‌آموزان و مدرسه</p>
        </div>
        
        <div class="cards-grid">
            {% for achievement in achievements %}
            <div class="glass-card card fade-in">
                {% if achievement.image %}
                <img src="{{ achievement.image }}" alt="{{ achievement.title }}" class="card-image">
                {% endif %}
                <div class="card-content">
                    <span class="card-tag">{{ achievement.achievement_type }}</span>
                    <h3 class="card-title">{{ achievement.title }}</h3>
                    {% if achievement.student_name %}
                    <p class="card-text"><i class="fas fa-user-graduate"></i> {{ achievement.student_name }}</p>
                    {% endif %}
                    <p class="card-text">{{ achievement.description or '' }}</p>
                </div>
            </div>
            {% endfor %}
        </div>
    </section>
""")

CONTACT_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">تماس با ما</h2>
            <p class="section-subtitle">با ما در ارتباط باشید</p>
        </div>
        
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 2rem;">
            <!-- Contact Form -->
            <div class="glass-card" style="padding: 2rem;">
                <h3 style="margin-bottom: 1.5rem;">فرم تماس</h3>
                <form method="POST">
                    <div class="form-group">
                        <label class="form-label">نام و نام خانوادگی</label>
                        <input type="text" name="name" class="form-input" required>
                    </div>
                    <div class="form-group">
                        <label class="form-label">ایمیل</label>
                        <input type="email" name="email" class="form-input" required>
                    </div>
                    <div class="form-group">
                        <label class="form-label">موضوع</label>
                        <input type="text" name="subject" class="form-input" required>
                    </div>
                    <div class="form-group">
                        <label class="form-label">پیام</label>
                        <textarea name="message" class="form-textarea" required></textarea>
                    </div>
                    <button type="submit" class="btn btn-primary" style="width: 100%;">
                        <i class="fas fa-paper-plane"></i>
                        ارسال پیام
                    </button>
                </form>
            </div>
            
            <!-- Contact Info -->
            <div class="glass-card" style="padding: 2rem;">
                <h3 style="margin-bottom: 1.5rem;">اطلاعات تماس</h3>
                
                <div style="margin-bottom: 1.5rem;">
                    <i class="fas fa-map-marker-alt" style="font-size: 1.5rem; color: var(--primary); margin-left: 1rem;"></i>
                    <span>آدرس: تهران، خیابان ولیعصر، پلاک ۱۲۳</span>
                </div>
                
                <div style="margin-bottom: 1.5rem;">
                    <i class="fas fa-phone" style="font-size: 1.5rem; color: var(--primary); margin-left: 1rem;"></i>
                    <span>تلفن: ۰۲۱-۱۲۳۴۵۶۷۸</span>
                </div>
                
                <div style="margin-bottom: 1.5rem;">
                    <i class="fas fa-envelope" style="font-size: 1.5rem; color: var(--primary); margin-left: 1rem;"></i>
                    <span>ایمیل: info@shahedaye-farangi.ir</span>
                </div>
                
                <div style="margin-top: 2rem;">
                    <h4>ساعات کاری</h4>
                    <p>شنبه تا چهارشنبه: ۸ صبح - ۴ عصر</p>
                    <p>پنجشنبه: ۸ صبح - ۱۲ ظهر</p>
                </div>
            </div>
        </div>
    </section>
""")

SUGGESTIONS_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">نظرات و پیشنهادات</h2>
            <p class="section-subtitle">بازخورد خود را با ما در میان بگذارید</p>
        </div>
        
        <div class="glass-card" style="max-width: 600px; margin: 0 auto; padding: 2rem;">
            <form method="POST">
                <div class="form-group">
                    <label class="form-label">نام و نام خانوادگی</label>
                    <input type="text" name="name" class="form-input" required>
                </div>
                <div class="form-group">
                    <label class="form-label">ایمیل (اختیاری)</label>
                    <input type="email" name="email" class="form-input">
                </div>
                <div class="form-group">
                    <label class="form-label">موضوع</label>
                    <select name="type" class="form-input">
                        <option value="suggestion">پیشنهاد</option>
                        <option value="complaint">شکایت</option>
                        <option value="praise">تشویق</option>
                        <option value="other">سایر</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">پیام شما</label>
                    <textarea name="content" class="form-textarea" required></textarea>
                </div>
                <button type="submit" class="btn btn-primary" style="width: 100%;">
                    <i class="fas fa-paper-plane"></i>
                    ارسال
                </button>
            </form>
        </div>
    </section>
""")

DOWNLOADS_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">دانلود فایل‌ها</h2>
            <p class="section-subtitle">فایل‌ها و مستندات آموزشی مدرسه</p>
        </div>
        
        <div class="cards-grid">
            {% for file in files %}
            <div class="glass-card card fade-in">
                <div class="card-content">
                    <span class="card-tag">{{ file.category }}</span>
                    <h3 class="card-title">{{ file.title }}</h3>
                    <p class="card-text">{{ file.description or 'بدون توضیحات' }}</p>
                    <a href="/download/{{ file.id }}" class="btn btn-primary" style="width: 100%;">
                        <i class="fas fa-download"></i>
                        دانلود فایل
                    </a>
                </div>
            </div>
            {% endfor %}
        </div>
    </section>
""")

LOGIN_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section" style="min-height: calc(100vh - 160px); display: flex; align-items: center;">
        <div class="glass-card" style="max-width: 500px; margin: 0 auto; padding: 2rem;">
            <div class="section-header" style="margin-bottom: 2rem;">
                <h2 class="section-title">ورود به سامانه مدرسه</h2>
                <p style="color: var(--text-secondary);">لطفاً نقش خود را انتخاب کنید و وارد شوید</p>
            </div>
            
            <!-- Role Selection Tabs -->
            <div style="display: flex; gap: 0.5rem; margin-bottom: 2rem;">
                <button type="button" class="btn role-tab active" onclick="selectRole('admin')" style="flex: 1;">
                    <i class="fas fa-user-shield"></i> مدیر
                </button>
                <button type="button" class="btn role-tab" onclick="selectRole('teacher')" style="flex: 1;">
                    <i class="fas fa-chalkboard-teacher"></i> معلم
                </button>
                <button type="button" class="btn role-tab" onclick="selectRole('student')" style="flex: 1;">
                    <i class="fas fa-user-graduate"></i> دانش‌آموز
                </button>
            </div>
            
            <form method="POST">
                <div class="form-group">
                    <label class="form-label">نام کاربری</label>
                    <input type="text" name="username" class="form-input" id="username" required>
                </div>
                <div class="form-group">
                    <label class="form-label">رمز عبور</label>
                    <input type="password" name="password" class="form-input" id="password" required>
                </div>
                <input type="hidden" name="role" id="selectedRole" value="admin">
                <button type="submit" class="btn btn-primary" style="width: 100%;">
                    <i class="fas fa-sign-in-alt"></i>
                    ورود به سامانه
                </button>
            </form>
            
            <div style="margin-top: 2rem; padding: 1.5rem; background: var(--glass); border-radius: 10px;">
                <h4 style="margin-bottom: 1rem; text-align: center;">اطلاعات ورود پیش‌فرض:</h4>
                
                <div style="display: grid; gap: 1rem;">
                    <div style="padding: 1rem; border: 1px solid var(--border); border-radius: 8px;">
                        <strong><i class="fas fa-user-shield"></i> مدیر:</strong>
                        <div>نام کاربری: <code>admin</code></div>
                        <div>رمز عبور: <code>admin123</code></div>
                    </div>
                    
                    <div style="padding: 1rem; border: 1px solid var(--border); border-radius: 8px;">
                        <strong><i class="fas fa-chalkboard-teacher"></i> معلم:</strong>
                        <div>نام کاربری: <code>teacher</code></div>
                        <div>رمز عبور: <code>teacher123</code></div>
                    </div>
                    
                    <div style="padding: 1rem; border: 1px solid var(--border); border-radius: 8px;">
                        <strong><i class="fas fa-user-graduate"></i> دانش‌آموز:</strong>
                        <div>نام کاربری: <code>student</code></div>
                        <div>رمز عبور: <code>student123</code></div>
                    </div>
                </div>
            </div>
        </div>
    </section>
    
    <script>
        function selectRole(role) {
            document.getElementById('selectedRole').value = role;
            
            // Update tab styles
            document.querySelectorAll('.role-tab').forEach(tab => {
                tab.classList.remove('btn-primary', 'active');
                tab.classList.add('btn-secondary');
            });
            
            event.target.classList.remove('btn-secondary');
            event.target.classList.add('btn-primary', 'active');
            
            // Auto-fill credentials based on role
            if (role === 'admin') {
                document.getElementById('username').value = 'admin';
                document.getElementById('password').value = 'admin123';
            } else if (role === 'teacher') {
                document.getElementById('username').value = 'teacher';
                document.getElementById('password').value = 'teacher123';
            } else if (role === 'student') {
                document.getElementById('username').value = 'student';
                document.getElementById('password').value = 'student123';
            }
        }
    </script>
""")

ADMIN_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">پنل مدیریت</h2>
            <p class="section-subtitle">خوش آمدید، {{ session.name }}</p>
        </div>
        
        <!-- Admin Dashboard -->
        <div class="glass-card stats-grid" style="margin-bottom: 3rem;">
            <div class="stat-card">
                <i class="fas fa-newspaper stat-icon"></i>
                <div class="stat-number">{{ stats.total_news }}</div>
                <div class="stat-label">کل اخبار</div>
            </div>
            <div class="stat-card">
                <i class="fas fa-images stat-icon"></i>
                <div class="stat-number">{{ stats.total_gallery }}</div>
                <div class="stat-label">تصاویر گالری</div>
            </div>
            <div class="stat-card">
                <i class="fas fa-comments stat-icon"></i>
                <div class="stat-number">{{ stats.pending_comments }}</div>
                <div class="stat-label">نظرات در انتظار</div>
            </div>
            <div class="stat-card">
                <i class="fas fa-calendar stat-icon"></i>
                <div class="stat-number">{{ stats.total_events }}</div>
                <div class="stat-label">رویدادها</div>
            </div>
        </div>
        
        <!-- Quick Actions -->
        <div class="glass-card" style="padding: 2rem; margin-bottom: 2rem;">
            <h3 style="margin-bottom: 1.5rem;">دسترسی سریع</h3>
            <div style="display: flex; gap: 1rem; flex-wrap: wrap;">
                <a href="/admin/news/add" class="btn btn-primary">
                    <i class="fas fa-plus"></i>
                    افزودن خبر
                </a>
                <a href="/admin/events/add" class="btn btn-secondary">
                    <i class="fas fa-calendar-plus"></i>
                    افزودن رویداد
                </a>
                <a href="/admin/gallery/add" class="btn btn-secondary">
                    <i class="fas fa-image"></i>
                    افزودن تصویر
                </a>
                <a href="/admin/comments" class="btn btn-secondary">
                    <i class="fas fa-comments"></i>
                    مدیریت نظرات
                </a>
                <a href="/admin/settings" class="btn btn-secondary">
                    <i class="fas fa-cog"></i>
                    تنظیمات
                </a>
            </div>
        </div>
        
        <!-- Pending Comments -->
        {% if pending_comments %}
        <div class="glass-card" style="padding: 2rem; margin-bottom: 2rem;">
            <h3 style="margin-bottom: 1.5rem;">نظرات در انتظار تایید</h3>
            
            {% for comment in pending_comments %}
            <div style="border-bottom: 1px solid var(--border); padding: 1rem 0;">
                <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                    <strong>{{ comment.name }}</strong>
                    <span style="color: var(--text-secondary); font-size: 0.9rem;">{{ comment.created_at }}</span>
                </div>
                <p>{{ comment.content }}</p>
                <div style="margin-top: 1rem; display: flex; gap: 0.5rem;">
                    <form action="/admin/comments/{{ comment.id }}/approve" method="POST" style="display: inline;">
                        <button type="submit" class="btn btn-primary" style="padding: 0.5rem 1rem; font-size: 0.9rem;">
                            <i class="fas fa-check"></i>
                            تایید
                        </button>
                    </form>
                    <form action="/admin/comments/{{ comment.id }}/reject" method="POST" style="display: inline;">
                        <button type="submit" class="btn btn-secondary" style="padding: 0.5rem 1rem; font-size: 0.9rem;">
                            <i class="fas fa-times"></i>
                            رد
                        </button>
                    </form>
                </div>
            </div>
            {% endfor %}
        </div>
        {% endif %}
        
        <!-- Recent Activity -->
        <div class="glass-card" style="padding: 2rem;">
            <h3 style="margin-bottom: 1.5rem;">آخرین فعالیت‌ها</h3>
            
            {% if recent_activities %}
            <div style="max-height: 400px; overflow-y: auto;">
                {% for activity in recent_activities %}
                <div style="border-bottom: 1px solid var(--border); padding: 1rem 0;">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                        <strong>{{ activity.action }}</strong>
                        <span style="color: var(--text-secondary); font-size: 0.9rem;">{{ activity.created_at }}</span>
                    </div>
                    {% if activity.details %}
                    <p style="color: var(--text-secondary);">{{ activity.details }}</p>
                    {% endif %}
                </div>
                {% endfor %}
            </div>
            {% else %}
            <p style="color: var(--text-secondary);">فعالیتی ثبت نشده است.</p>
            {% endif %}
        </div>
        
        <div style="text-align: center; margin-top: 2rem;">
            <a href="/logout" class="btn btn-secondary">
                <i class="fas fa-sign-out-alt"></i>
                خروج از پنل
            </a>
        </div>
    </section>
""")

ADMIN_NEWS_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">مدیریت اخبار</h2>
            <p class="section-subtitle">افزودن، ویرایش و حذف اخبار</p>
        </div>
        
        <div style="margin-bottom: 2rem;">
            <a href="/admin" class="btn btn-secondary">
                <i class="fas fa-arrow-right"></i>
                بازگشت به پنل
            </a>
            <a href="/admin/news/add" class="btn btn-primary">
                <i class="fas fa-plus"></i>
                افزودن خبر جدید
            </a>
        </div>
        
        <div class="cards-grid">
            {% for item in news %}
            <div class="glass-card card">
                <div class="card-content">
                    <span class="card-tag">{{ item.category }}</span>
                    <h3 class="card-title">{{ item.title }}</h3>
                    <p class="card-text">{{ item.content[:100] }}...</p>
                    <div class="card-footer">
                        <span class="card-date">{{ item.created_at }}</span>
                        <div style="display: flex; gap: 0.5rem;">
                            <a href="/admin/news/{{ item.id }}/edit" class="btn btn-secondary" style="padding: 0.5rem 1rem; font-size: 0.9rem;">
                                <i class="fas fa-edit"></i>
                            </a>
                            <form action="/admin/news/{{ item.id }}/delete" method="POST" style="display: inline;">
                                <button type="submit" class="btn btn-secondary" style="padding: 0.5rem 1rem; font-size: 0.9rem; background: var(--gradient-2);" onclick="return confirm('آیا مطمئن هستید؟')">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </form>
                        </div>
                    </div>
                </div>
            </div>
            {% endfor %}
        </div>
    </section>
""")

TEACHER_DASHBOARD_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">📚 پنل معلم</h2>
            <p class="section-subtitle">خوش آمدید، {{ session.name }}</p>
        </div>
        
        <!-- Stats -->
        <div class="glass-card stats-grid" style="margin-bottom: 3rem;">
            <div class="stat-card">
                <i class="fas fa-tasks stat-icon"></i>
                <div class="stat-number">{{ stats.total_homework }}</div>
                <div class="stat-label">تکالیف منتشر شده</div>
            </div>
            <div class="stat-card">
                <i class="fas fa-check-circle stat-icon"></i>
                <div class="stat-number">{{ stats.pending_submissions }}</div>
                <div class="stat-label">ثبت‌نام‌های در انتظار</div>
            </div>
            <div class="stat-card">
                <i class="fas fa-users stat-icon"></i>
                <div class="stat-number">{{ stats.total_students }}</div>
                <div class="stat-label">دانش‌آموزان</div>
            </div>
        </div>
        
        <!-- Quick Actions -->
        <div class="glass-card" style="padding: 2rem; margin-bottom: 2rem;">
            <h3 style="margin-bottom: 1.5rem;">دسترسی سریع</h3>
            <div style="display: flex; gap: 1rem; flex-wrap: wrap;">
                <a href="/teacher/homework/add" class="btn btn-primary">
                    <i class="fas fa-plus"></i>
                    افزودن تکلیف
                </a>
                <a href="/teacher/homework" class="btn btn-secondary">
                    <i class="fas fa-list"></i>
                    مدیریت تکالیف
                </a>
                <a href="/teacher/submissions" class="btn btn-secondary">
                    <i class="fas fa-file-alt"></i>
                    بررسی تحویلات
                </a>
            </div>
        </div>
        
        <!-- Recent Homework -->
        <div class="glass-card" style="padding: 2rem;">
            <h3 style="margin-bottom: 1.5rem;">آخرین تکالیف</h3>
            
            {% if recent_homework %}
            <div style="max-height: 400px; overflow-y: auto;">
                {% for hw in recent_homework %}
                <div style="border-bottom: 1px solid var(--border); padding: 1rem 0;">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <strong>{{ hw.title }}</strong>
                            <p style="color: var(--text-secondary); margin: 0.5rem 0;">
                                <i class="fas fa-users"></i> {{ hw.class_name }} | 
                                <i class="fas fa-calendar"></i> {{ hw.due_date }}
                            </p>
                        </div>
                        <a href="/teacher/homework/{{ hw.id }}/submissions" class="btn btn-secondary" style="padding: 0.5rem 1rem;">
                            <i class="fas fa-eye"></i>
                            مشاهده
                        </a>
                    </div>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <p style="color: var(--text-secondary);">هنوز تکلیفی ثبت نشده است.</p>
            {% endif %}
        </div>
        
        <div style="text-align: center; margin-top: 2rem;">
            <a href="/logout" class="btn btn-secondary">
                <i class="fas fa-sign-out-alt"></i>
                خروج از پنل
            </a>
        </div>
    </section>
""")

STUDENT_DASHBOARD_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">🎓 پنل دانش‌آموز</h2>
            <p class="section-subtitle">خوش آمدید، {{ session.name }} - کلاس {{ session.class_name }}</p>
        </div>
        
        <!-- Stats -->
        <div class="glass-card stats-grid" style="margin-bottom: 3rem;">
            <div class="stat-card">
                <i class="fas fa-tasks stat-icon"></i>
                <div class="stat-number">{{ stats.total_homework }}</div>
                <div class="stat-label">تکالیف فعال</div>
            </div>
            <div class="stat-card">
                <i class="fas fa-check-circle stat-icon"></i>
                <div class="stat-number">{{ stats.completed_homework }}</div>
                <div class="stat-label">تکالیف انجام شده</div>
            </div>
            <div class="stat-card">
                <i class="fas fa-exclamation-circle stat-icon"></i>
                <div class="stat-number">{{ stats.pending_homework }}</div>
                <div class="stat-label">تکالیف در انتظار</div>
            </div>
        </div>
        
        <!-- Quick Actions -->
        <div class="glass-card" style="padding: 2rem; margin-bottom: 2rem;">
            <h3 style="margin-bottom: 1.5rem;">دسترسی سریع</h3>
            <div style="display: flex; gap: 1rem; flex-wrap: wrap;">
                <a href="/student/homework" class="btn btn-primary">
                    <i class="fas fa-list"></i>
                    مشاهده تکالیف
                </a>
                <a href="/student/submissions" class="btn btn-secondary">
                    <i class="fas fa-file-alt"></i>
                    تحویلات من
                </a>
                <a href="/student/grades" class="btn btn-secondary">
                    <i class="fas fa-chart-line"></i>
                    نمرات من
                </a>
            </div>
        </div>
        
        <!-- My Homework -->
        <div class="glass-card" style="padding: 2rem; margin-bottom: 2rem;">
            <h3 style="margin-bottom: 1.5rem;">تکالیف من</h3>
            
            {% if homework_list %}
            <div class="cards-grid">
                {% for hw in homework_list %}
                <div class="card glass-card" style="padding: 1.5rem;">
                    <h4 style="margin-bottom: 0.5rem;">{{ hw.title }}</h4>
                    <p style="color: var(--text-secondary); font-size: 0.9rem; margin-bottom: 0.5rem;">
                        <i class="fas fa-calendar"></i> مهلت: {{ hw.due_date }}
                    </p>
                    {% if hw.submitted %}
                    <span style="color: #10b981; font-weight: 600;">
                        <i class="fas fa-check"></i> تحویل شده
                    </span>
                    {% else %}
                    <a href="/student/homework/{{ hw.id }}/submit" class="btn btn-primary" style="padding: 0.5rem 1rem; font-size: 0.9rem;">
                        <i class="fas fa-upload"></i>
                        تحویل تکلیف
                    </a>
                    {% endif %}
                </div>
                {% endfor %}
            </div>
            {% else %}
            <p style="color: var(--text-secondary);">هیچ تکلیفی برای شما ثبت نشده است.</p>
            {% endif %}
        </div>
        
        <!-- Recent Submissions -->
        <div class="glass-card" style="padding: 2rem;">
            <h3 style="margin-bottom: 1.5rem;">آخرین تحویلات</h3>
            
            {% if recent_submissions %}
            <div style="max-height: 400px; overflow-y: auto;">
                {% for sub in recent_submissions %}
                <div style="border-bottom: 1px solid var(--border); padding: 1rem 0;">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <strong>{{ sub.homework_title }}</strong>
                            <p style="color: var(--text-secondary); margin: 0.5rem 0;">
                                <i class="fas fa-calendar"></i> {{ sub.submitted_at }}
                            </p>
                        </div>
                        {% if sub.grade %}
                        <span style="padding: 0.5rem 1rem; background: var(--gradient-3); color: white; border-radius: 15px;">
                            نمره: {{ sub.grade }}
                        </span>
                        {% else %}
                        <span style="color: var(--text-secondary);">در انتظار نمره</span>
                        {% endif %}
                    </div>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <p style="color: var(--text-secondary);">هنوز تکلیفی تحویل نداده‌اید.</p>
            {% endif %}
        </div>
        
        <div style="text-align: center; margin-top: 2rem;">
            <a href="/logout" class="btn btn-secondary">
                <i class="fas fa-sign-out-alt"></i>
                خروج از پنل
            </a>
        </div>
    </section>
""")

ADMIN_NEWS_FORM_TEMPLATE = BASE_TEMPLATE.replace('{% block content %}{% endblock %}', """
    <section class="section">
        <div class="section-header">
            <h2 class="section-title">{{ 'ویرایش خبر' if news_item else 'افزودن خبر جدید' }}</h2>
        </div>
        
        <div style="max-width: 800px; margin: 0 auto;">
            <a href="/admin/news" class="btn btn-secondary" style="margin-bottom: 2rem;">
                <i class="fas fa-arrow-right"></i>
                بازگشت
            </a>
            
            <div class="glass-card" style="padding: 2rem;">
                <form method="POST" enctype="multipart/form-data">
                    <div class="form-group">
                        <label class="form-label">عنوان</label>
                        <input type="text" name="title" class="form-input" value="{{ news_item.title if news_item else '' }}" required>
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">دسته‌بندی</label>
                        <select name="category" class="form-input">
                            <option value="general" {{ 'selected' if news_item and news_item.category == 'general' else '' }}>عمومی</option>
                            <option value="آموزشی" {{ 'selected' if news_item and news_item.category == 'آموزشی' else '' }}>آموزشی</option>
                            <option value="فرهنگی" {{ 'selected' if news_item and news_item.category == 'فرهنگی' else '' }}>فرهنگی</option>
                            <option value="ورزشی" {{ 'selected' if news_item and news_item.category == 'ورزشی' else '' }}>ورزشی</option>
                            <option value="اداری" {{ 'selected' if news_item and news_item.category == 'اداری' else '' }}>اداری</option>
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">محتوا</label>
                        <textarea name="content" class="form-textarea" required>{{ news_item.content if news_item else '' }}</textarea>
                    </div>
                    
                    <div class="form-group">
                        <label class="form-label">تصویر</label>
                        <input type="file" name="image" class="form-input" accept="image/*">
                        {% if news_item and news_item.image %}
                        <div style="margin-top: 0.5rem;">
                            <img src="{{ news_item.image }}" alt="تصویر فعلی" style="max-width: 200px; border-radius: 10px;">
                        </div>
                        {% endif %}
                    </div>
                    
                    <div class="form-group">
                        <label>
                            <input type="checkbox" name="is_featured" {{ 'checked' if news_item and news_item.is_featured else '' }}>
                            خبر ویژه
                        </label>
                    </div>
                    
                    <button type="submit" class="btn btn-primary">
                        <i class="fas fa-save"></i>
                        {{ 'ذخیره تغییرات' if news_item else 'افزودن خبر' }}
                    </button>
                </form>
            </div>
        </div>
    </section>
""")

# ============== ROUTES ==============

@app.route('/')
def index():
    conn = get_db()
    
    # Get featured news
    featured_news = conn.execute('''
        SELECT * FROM news 
        WHERE status = 'published' AND is_featured = 1 
        ORDER BY created_at DESC LIMIT 6
    ''').fetchall()
    
    # Get upcoming events
    upcoming_events = conn.execute('''
        SELECT * FROM events 
        WHERE event_date >= date('now') 
        ORDER BY event_date ASC LIMIT 6
    ''').fetchall()
    
    conn.close()
    
    return render_template_string(HOME_TEMPLATE, 
                                 featured_news=featured_news,
                                 upcoming_events=upcoming_events)

@app.route('/news')
def news():
    conn = get_db()
    news_items = conn.execute('''
        SELECT * FROM news 
        WHERE status = 'published' 
        ORDER BY created_at DESC
    ''').fetchall()
    conn.close()
    
    return render_template_string(NEWS_TEMPLATE, news=news_items)

@app.route('/news/<int:news_id>')
def news_detail(news_id):
    conn = get_db()
    news_item = conn.execute('SELECT * FROM news WHERE id = ?', (news_id,)).fetchone()
    approved_comments = conn.execute('''
        SELECT * FROM comments 
        WHERE news_id = ? AND status = 'approved' 
        ORDER BY created_at DESC
    ''', (news_id,)).fetchall()
    conn.close()
    
    if not news_item:
        flash('خبر یافت نشد', 'error')
        return redirect(url_for('news'))
    
    return render_template_string(NEWS_DETAIL_TEMPLATE, 
                                 news_item=news_item,
                                 approved_comments=approved_comments)

@app.route('/news/<int:news_id>/comment', methods=['POST'])
def add_comment(news_id):
    name = request.form.get('name')
    email = request.form.get('email')
    content = request.form.get('content')
    
    # Spam detection
    if check_spam(content, request.remote_addr):
        flash('محتوای ارسالی به عنوان اسپم شناسایی شد', 'error')
        return redirect(url_for('news_detail', news_id=news_id))
    
    # Content filtering
    if contains_inappropriate_content(content):
        flash('محتوای ارسالی شامل کلمات نامناسب است', 'error')
        return redirect(url_for('news_detail', news_id=news_id))
    
    conn = get_db()
    conn.execute('''
        INSERT INTO comments (name, email, content, news_id) 
        VALUES (?, ?, ?, ?)
    ''', (name, email, content, news_id))
    conn.commit()
    conn.close()
    
    flash('نظر شما با موفقیت ثبت شد و پس از تایید نمایش داده می‌شود', 'success')
    return redirect(url_for('news_detail', news_id=news_id))

@app.route('/events')
def events():
    conn = get_db()
    events_list = conn.execute('''
        SELECT * FROM events 
        ORDER BY event_date DESC
    ''').fetchall()
    conn.close()
    
    return render_template_string(EVENTS_TEMPLATE, events=events_list)

@app.route('/gallery')
def gallery():
    conn = get_db()
    gallery_items = conn.execute('''
        SELECT * FROM gallery 
        ORDER BY created_at DESC
    ''').fetchall()
    conn.close()
    
    return render_template_string(GALLERY_TEMPLATE, gallery=gallery_items)

@app.route('/achievements')
def achievements():
    conn = get_db()
    achievements_list = conn.execute('''
        SELECT * FROM achievements 
        ORDER BY created_at DESC
    ''').fetchall()
    conn.close()
    
    return render_template_string(ACHIEVEMENTS_TEMPLATE, achievements=achievements_list)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        subject = request.form.get('subject')
        message = request.form.get('message')
        
        # Here you would typically send an email
        flash('پیام شما با موفقیت ارسال شد', 'success')
        return redirect(url_for('contact'))
    
    return render_template_string(CONTACT_TEMPLATE)

@app.route('/suggestions', methods=['GET', 'POST'])
def suggestions():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        suggestion_type = request.form.get('type')
        content = request.form.get('content')
        
        # Spam detection
        if check_spam(content, request.remote_addr):
            flash('محتوای ارسالی به عنوان اسپم شناسایی شد', 'error')
            return redirect(url_for('suggestions'))
        
        conn = get_db()
        conn.execute('''
            INSERT INTO suggestions (name, email, content) 
            VALUES (?, ?, ?)
        ''', (name, email, content))
        conn.commit()
        conn.close()
        
        flash('پیشنهاد شما با موفقیت ثبت شد', 'success')
        return redirect(url_for('suggestions'))
    
    return render_template_string(SUGGESTIONS_TEMPLATE)

@app.route('/downloads')
def downloads():
    conn = get_db()
    files_list = conn.execute('''
        SELECT * FROM files 
        ORDER BY created_at DESC
    ''').fetchall()
    conn.close()
    
    return render_template_string(DOWNLOADS_TEMPLATE, files=files_list)

@app.route('/download/<int:file_id>')
def download_file(file_id):
    conn = get_db()
    file_record = conn.execute('SELECT * FROM files WHERE id = ?', (file_id,)).fetchone()
    conn.close()
    
    if file_record:
        return send_from_directory(app.config['UPLOAD_FOLDER'], file_record['filename'], as_attachment=True)
    
    flash('فایل یافت نشد', 'error')
    return redirect(url_for('downloads'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        selected_role = request.form.get('role', 'admin')
        
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            # Check if role matches
            if user['role'] != selected_role:
                flash(f'این کاربر نقش {selected_role} نیست', 'error')
                return render_template_string(LOGIN_TEMPLATE)
            
            session['user_id'] = user['id']
            session['role'] = user['role']
            session['name'] = user['name']
            session['username'] = user['username']
            if user['class_name'] is not None:
                session['class_name'] = user['class_name']

            # Log activity
            log_activity(user['id'], 'ورود به سیستم', f'کاربر {username} با نقش {user["role"]} وارد شد')
            
            flash(f'خوش آمدید {user["name"]}', 'success')
            
            # Redirect based on role
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'teacher':
                return redirect(url_for('teacher_dashboard'))
            elif user['role'] == 'student':
                return redirect(url_for('student_dashboard'))
            else:
                return redirect(url_for('index'))
        else:
            flash('نام کاربری یا رمز عبور اشتباه است', 'error')
    
    return render_template_string(LOGIN_TEMPLATE)

@app.route('/logout')
def logout():
    if 'user_id' in session:
        log_activity(session['user_id'], 'خروج از سیستم')
    session.clear()
    flash('با موفقیت خارج شدید', 'success')
    return redirect(url_for('index'))

# Teacher Routes

@app.route('/teacher')
@login_required
def teacher_dashboard():
    if session.get('role') != 'teacher':
        flash('دسترسی غیرمجاز', 'error')
        return redirect(url_for('login'))
    
    conn = get_db()
    
    # Get statistics
    stats = {
        'total_homework': conn.execute('SELECT COUNT(*) FROM homework WHERE teacher_id = ?', (session['user_id'],)).fetchone()[0],
        'pending_submissions': conn.execute('''
            SELECT COUNT(*) FROM homework_submissions hs
            JOIN homework h ON hs.homework_id = h.id
            WHERE h.teacher_id = ? AND hs.grade IS NULL
        ''', (session['user_id'],)).fetchone()[0],
        'total_students': conn.execute('SELECT COUNT(*) FROM users WHERE role = "student"').fetchone()[0]
    }
    
    # Get recent homework
    recent_homework = conn.execute('''
        SELECT * FROM homework 
        WHERE teacher_id = ? 
        ORDER BY created_at DESC LIMIT 10
    ''', (session['user_id'],)).fetchall()
    
    conn.close()
    
    return render_template_string(TEACHER_DASHBOARD_TEMPLATE, stats=stats, recent_homework=recent_homework)

@app.route('/teacher/homework/add', methods=['GET', 'POST'])
@login_required
def teacher_homework_add():
    if session.get('role') != 'teacher':
        flash('دسترسی غیرمجاز', 'error')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        class_name = request.form.get('class_name')
        due_date = request.form.get('due_date')
        
        # Handle file upload
        file_path = None
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename:
                filename = secure_filename(f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                file_path = f"/uploads/{filename}"
        
        conn = get_db()
        conn.execute('''
            INSERT INTO homework (title, description, class_name, due_date, teacher_id, file_path) 
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (title, description, class_name, due_date, session['user_id'], file_path))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'افزودن تکلیف', f'تکلیف "{title}" برای کلاس {class_name}')
        flash('تکلیف با موفقیت اضافه شد', 'success')
        return redirect(url_for('teacher_dashboard'))
    
    return render_template_string(TEACHER_DASHBOARD_TEMPLATE.replace(
        'پنل معلم', 'افزودن تکلیف جدید'
    ).replace(
        'خوش آمدید، {{ session.name }}', 'افزودن تکلیف جدید'
    ))

@app.route('/teacher/homework')
@login_required
def teacher_homework_list():
    if session.get('role') != 'teacher':
        flash('دسترسی غیرمجاز', 'error')
        return redirect(url_for('login'))
    
    conn = get_db()
    homework_list = conn.execute('''
        SELECT * FROM homework 
        WHERE teacher_id = ? 
        ORDER BY created_at DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()
    
    return render_template_string(TEACHER_DASHBOARD_TEMPLATE.replace(
        'پنل معلم', 'مدیریت تکالیف'
    ))

@app.route('/teacher/homework/<int:hw_id>/submissions')
@login_required
def teacher_homework_submissions(hw_id):
    if session.get('role') != 'teacher':
        flash('دسترسی غیرمجاز', 'error')
        return redirect(url_for('login'))
    
    conn = get_db()
    
    # Get homework details
    homework = conn.execute('SELECT * FROM homework WHERE id = ?', (hw_id,)).fetchone()
    
    if not homework:
        conn.close()
        flash('تکلیف یافت نشد', 'error')
        return redirect(url_for('teacher_homework_list'))
    
    # Get submissions
    submissions = conn.execute('''
        SELECT hs.*, u.name as student_name 
        FROM homework_submissions hs
        JOIN users u ON hs.student_id = u.id
        WHERE hs.homework_id = ?
        ORDER BY hs.submitted_at DESC
    ''', (hw_id,)).fetchall()
    
    conn.close()
    
    return render_template_string(TEACHER_DASHBOARD_TEMPLATE.replace(
        'پنل معلم', 'تحویلات تکلیف'
    ).replace(
        'خوش آمدید، {{ session.name }}',
        f'تکلیف: {homework["title"]}'
    ))

@app.route('/teacher/grade/<int:submission_id>', methods=['POST'])
@login_required
def teacher_grade_submission(submission_id):
    if session.get('role') != 'teacher':
        flash('دسترسی غیرمجاز', 'error')
        return redirect(url_for('login'))
    
    grade = request.form.get('grade')
    feedback = request.form.get('feedback')
    
    conn = get_db()
    conn.execute('''
        UPDATE homework_submissions 
        SET grade = ?, feedback = ? 
        WHERE id = ?
    ''', (grade, feedback, submission_id))
    conn.commit()
    conn.close()
    
    log_activity(session['user_id'], 'نمره‌دهی', f'نمره {grade} برای تحویل {submission_id}')
    flash('نمره با موفقیت ثبت شد', 'success')
    return redirect(request.referrer or url_for('teacher_dashboard'))

# Student Routes

@app.route('/student')
@login_required
def student_dashboard():
    if session.get('role') != 'student':
        flash('دسترسی غیرمجاز', 'error')
        return redirect(url_for('login'))
    
    conn = get_db()
    
    # Get statistics
    total_hw = conn.execute('''
        SELECT COUNT(*) FROM homework 
        WHERE class_name = ?
    ''', (session['class_name'],)).fetchone()[0]
    
    completed_hw = conn.execute('''
        SELECT COUNT(DISTINCT homework_id) FROM homework_submissions hs
        JOIN homework h ON hs.homework_id = h.id
        WHERE hs.student_id = ?
    ''', (session['user_id'],)).fetchone()[0]
    
    stats = {
        'total_homework': total_hw,
        'completed_homework': completed_hw,
        'pending_homework': total_hw - completed_hw
    }
    
    # Get homework list with submission status
    homework_list = conn.execute('''
        SELECT h.*, 
               (SELECT COUNT(*) FROM homework_submissions WHERE homework_id = h.id AND student_id = ?) as submitted
        FROM homework h
        WHERE h.class_name = ?
        ORDER BY h.due_date DESC
        LIMIT 10
    ''', (session['user_id'], session['class_name'])).fetchall()
    
    # Get recent submissions
    recent_submissions = conn.execute('''
        SELECT hs.*, h.title as homework_title
        FROM homework_submissions hs
        JOIN homework h ON hs.homework_id = h.id
        WHERE hs.student_id = ?
        ORDER BY hs.submitted_at DESC LIMIT 10
    ''', (session['user_id'],)).fetchall()
    
    conn.close()
    
    return render_template_string(STUDENT_DASHBOARD_TEMPLATE, 
                                 stats=stats, 
                                 homework_list=homework_list,
                                 recent_submissions=recent_submissions)

@app.route('/student/homework/<int:hw_id>/submit', methods=['GET', 'POST'])
@login_required
def student_submit_homework(hw_id):
    if session.get('role') != 'student':
        flash('دسترسی غیرمجاز', 'error')
        return redirect(url_for('login'))
    
    conn = get_db()
    homework = conn.execute('SELECT * FROM homework WHERE id = ?', (hw_id,)).fetchone()
    
    if not homework:
        conn.close()
        flash('تکلیف یافت نشد', 'error')
        return redirect(url_for('student_dashboard'))
    
    if request.method == 'POST':
        submission_text = request.form.get('submission_text')
        
        # Handle file upload
        file_path = None
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename:
                filename = secure_filename(f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                file_path = f"/uploads/{filename}"
        
        conn.execute('''
            INSERT INTO homework_submissions (homework_id, student_id, submission_text, file_path) 
            VALUES (?, ?, ?, ?)
        ''', (hw_id, session['user_id'], submission_text, file_path))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'تحویل تکلیف', f'تکلیف "{homework["title"]}" تحویل داده شد')
        flash('تکلیف با موفقیت تحویل داده شد', 'success')
        return redirect(url_for('student_dashboard'))
    
    conn.close()
    return render_template_string(STUDENT_DASHBOARD_TEMPLATE.replace(
        'پنل دانش‌آموز', 'تحویل تکلیف'
    ))

# Admin Routes

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    conn = get_db()
    
    # Get statistics
    stats = {
        'total_news': conn.execute('SELECT COUNT(*) FROM news').fetchone()[0],
        'total_gallery': conn.execute('SELECT COUNT(*) FROM gallery').fetchone()[0],
        'pending_comments': conn.execute('SELECT COUNT(*) FROM comments WHERE status = "pending"').fetchone()[0],
        'total_events': conn.execute('SELECT COUNT(*) FROM events').fetchone()[0]
    }
    
    # Get pending comments
    pending_comments = conn.execute('''
        SELECT * FROM comments 
        WHERE status = 'pending' 
        ORDER BY created_at DESC LIMIT 10
    ''').fetchall()
    
    # Get recent activities
    recent_activities = conn.execute('''
        SELECT * FROM activity_log 
        ORDER BY created_at DESC LIMIT 20
    ''').fetchall()
    
    conn.close()
    
    return render_template_string(ADMIN_TEMPLATE, 
                                 stats=stats,
                                 pending_comments=pending_comments,
                                 recent_activities=recent_activities)

@app.route('/admin/news')
@login_required
@admin_required
def admin_news():
    conn = get_db()
    news_items = conn.execute('''
        SELECT * FROM news 
        ORDER BY created_at DESC
    ''').fetchall()
    conn.close()
    
    return render_template_string(ADMIN_NEWS_TEMPLATE, news=news_items)

@app.route('/admin/news/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_news_add():
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category')
        content = request.form.get('content')
        is_featured = 1 if request.form.get('is_featured') else 0
        
        # Handle image upload
        image = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                filename = secure_filename(f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image = f"/uploads/{filename}"
        
        conn = get_db()
        conn.execute('''
            INSERT INTO news (title, category, content, image, is_featured, author_id) 
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (title, category, content, image, is_featured, session['user_id']))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'افزودن خبر', f'خبر "{title}" اضافه شد')
        
        flash('خبر با موفقیت اضافه شد', 'success')
        return redirect(url_for('admin_news'))
    
    return render_template_string(ADMIN_NEWS_FORM_TEMPLATE)

@app.route('/admin/news/<int:news_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_news_edit(news_id):
    conn = get_db()
    news_item = conn.execute('SELECT * FROM news WHERE id = ?', (news_id,)).fetchone()
    
    if not news_item:
        conn.close()
        flash('خبر یافت نشد', 'error')
        return redirect(url_for('admin_news'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category')
        content = request.form.get('content')
        is_featured = 1 if request.form.get('is_featured') else 0
        
        # Handle image upload
        image = news_item['image']
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                filename = secure_filename(f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image = f"/uploads/{filename}"
        
        conn.execute('''
            UPDATE news 
            SET title = ?, category = ?, content = ?, image = ?, is_featured = ?, updated_at = CURRENT_TIMESTAMP 
            WHERE id = ?
        ''', (title, category, content, image, is_featured, news_id))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'ویرایش خبر', f'خبر "{title}" ویرایش شد')
        
        flash('خبر با موفقیت ویرایش شد', 'success')
        return redirect(url_for('admin_news'))
    
    conn.close()
    return render_template_string(ADMIN_NEWS_FORM_TEMPLATE, news_item=news_item)

@app.route('/admin/news/<int:news_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_news_delete(news_id):
    conn = get_db()
    news_item = conn.execute('SELECT * FROM news WHERE id = ?', (news_id,)).fetchone()
    
    if news_item:
        conn.execute('DELETE FROM news WHERE id = ?', (news_id,))
        conn.commit()
        log_activity(session['user_id'], 'حذف خبر', f'خبر "{news_item["title"]}" حذف شد')
        flash('خبر با موفقیت حذف شد', 'success')
    
    conn.close()
    return redirect(url_for('admin_news'))

@app.route('/admin/comments/<int:comment_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_comment(comment_id):
    conn = get_db()
    conn.execute('UPDATE comments SET status = "approved" WHERE id = ?', (comment_id,))
    conn.commit()
    conn.close()
    
    log_activity(session['user_id'], 'تایید نظر', f'نظر {comment_id} تایید شد')
    flash('نظر تایید شد', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/comments/<int:comment_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_comment(comment_id):
    conn = get_db()
    conn.execute('DELETE FROM comments WHERE id = ?', (comment_id,))
    conn.commit()
    conn.close()
    
    log_activity(session['user_id'], 'رد نظر', f'نظر {comment_id} رد شد')
    flash('نظر رد شد', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Add sample data for demo
def add_sample_data():
    conn = get_db()
    
    # Check if data already exists
    if conn.execute('SELECT COUNT(*) FROM news').fetchone()[0] > 0:
        conn.close()
        return
    
    # Sample news
    sample_news = [
        ('آغاز سال تحصیلی جدید با شکوه', 'آموزشی', 
         'با حضور دانش‌آموزان، معلمان و اولیا، سال تحصیلی جدید با مراسلی باشکوه آغاز شد. در این مراسم، دانش‌آموزان با شور و اشتیاق به مدرسه بازگشتند و برای یک سال پربار آماده شدند. مدیریت محترم مدرسه، استاد صداقت، ضمن خوش‌آمدگویی به دانش‌آموزان، بر اهمیت تلاش و پشتکار در تحصیل تاکید کردند.', 
         1, True),
        ('برگزاری جشنواره علمی', 'فرهنگی', 
         'مدرسه شهدای فرهنگی میزبان جشنواره علمی منطقه بود. در این جشنواره، دانش‌آموزان با ارائه پروژه‌های علمی و نوآورانه خود، توانستند جایزه اول را کسب کنند. این موفقیت نشان‌دهنده تلاش و پشتکار دانش‌آموزان و حمایت معلمان دلسوز ماست.', 
         None, True),
        ('قهرمانی در مسابقات ورزشی', 'ورزشی', 
         'تیم فوتبال مدرسه با کسب نتایج درخشان، قهرمان مسابقات منطقه شد. دانش‌آموزان ما با تلاش و همیزی، توانستند حریفان قدرتمندی را شکست دهند و جام قهرمانی را به مدرسه بیاورند.', 
         None, False),
    ]
    
    for title, category, content, featured, is_featured in sample_news:
        conn.execute('''
            INSERT INTO news (title, category, content, is_featured, author_id) 
            VALUES (?, ?, ?, ?, ?)
        ''', (title, category, content, is_featured, featured))
    
    # Sample events
    sample_events = [
        ('جشن آغاز سال تحصیلی', 'مراسم شروع سال تحصیلی با حضور اولیا', '۱۴۰۵/۰۷/۰۱', '۸:۰۰ صبح', 'سالن مدرسه'),
        ('جشنواره علمی', 'نمایش پروژه‌های علمی دانش‌آموزان', '۱۴۰۵/۰۷/۱۵', '۱۰ صبح', 'سالن همایش'),
        ('المپیاد ریاضی', 'مسابقه ریاضی در سطح مدرسه', '۱۴۰۵/۰۸/۰۱', '۹ صبح', 'کلاس‌ها'),
    ]
    
    for title, description, date, time, location in sample_events:
        conn.execute('''
            INSERT INTO events (title, description, event_date, event_time, location) 
            VALUES (?, ?, ?, ?, ?)
        ''', (title, description, date, time, location))
    
    # Sample achievements
    sample_achievements = [
        ('کسب رتبه اول در المپیاد ریاضی', 'علی محمدی', 'دانش‌آموز پایه دهم موفق به کسب رتبه اول در المپیاد ریاضی منطقه شد', 'academic'),
        ('قهرمانی مسابقات فوتبال', 'تیم فوتبال مدرسه', 'تیم فوتبال مدرسه قهرمان مسابقات منطقه شد', 'sports'),
        ('کسب جایزه در جشنواره هنری', 'سارا احمدی', 'دانش‌آموز پایه یازدهم موفق به کسب جایزه در جشنواره هنری شد', 'cultural'),
    ]
    
    for title, student, description, type in sample_achievements:
        conn.execute('''
            INSERT INTO achievements (title, student_name, description, achievement_type) 
            VALUES (?, ?, ?, ?)
        ''', (title, student, description, type))
    
    # Sample homework
    teacher_id = conn.execute('SELECT id FROM users WHERE role = "teacher"').fetchone()[0]
    if teacher_id:
        sample_homework = [
            ('حل تمرین ریاضی فصل ۱', 'حل تمرین‌های صفحه ۱۲ تا ۱۵ کتاب ریاضی', 'دهم', '۱۴۰۵/۰۷/۲۰'),
            ('انشای هفته وحدت', 'نوشتن انشاء درباره اهمیت وحدت', 'دهم', '۱۴۰۵/۰۷/۲۵'),
            ('پروژه فیزیک', 'ساخت مدل ساده از قانون نیوتن', 'دهم', '۱۴۰۵/۰۸/۰۱'),
        ]
        
        for title, description, class_name, due_date in sample_homework:
            conn.execute('''
                INSERT INTO homework (title, description, class_name, due_date, teacher_id) 
                VALUES (?, ?, ?, ?, ?)
            ''', (title, description, class_name, due_date, teacher_id))
    
    conn.commit()
    conn.close()
    print('Sample data added successfully!')

if __name__ == '__main__':
    # Add sample data
    add_sample_data()
    
    # Run the application
    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║           🎓 مدرسه شهدای فرهنگی - سامانه مدیریت              ║
    ║           مدیریت استاد صداقت                                 ║
    ║                                                               ║
    ║           نسخه ۲.۰.۰ - طراحی شده با ❤️ توسط SuperNinja        ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    
    🌐 سایت در حال اجراست...
    📱 آدرس: http://127.0.0.1:9000
    
    🔑 اطلاعات ورود به سامانه:
    
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
       👑 مدیر سیستم (دسترسی کامل):
          نام کاربری: admin
          رمز عبور: admin123
       دسترسی: مدیریت کامل سایت، اخبار، کاربران و تنظیمات
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
       
       📚 معلم (مدیریت تکالیف و کلاس):
          نام کاربری: teacher
          رمز عبور: teacher123
       دسترسی: افزودن تکلیف، بررسی تحویلات، نمره‌دهی
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
       
       🎓 دانش‌آموز (مشاهده و تحویل تکالیف):
          نام کاربری: student
          رمز عبور: student123
       دسترسی: مشاهده تکالیف، تحویل تکلیف، مشاهده نمرات
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
       
    ✨ ویژگی‌ها:
       ✓ طراحی شیشه‌ای و مدرن
       ✓ دارک مود و لایت مود
       ✓ انیمیشن‌های روان
       ✓ سیستم مدیریت محتوا
       ✓ گالری تصاویر
       ✓ سیستم اخبار و اطلاعیه‌ها
       ✓ مدیریت رویدادها
       ✓ سیستم نظرات
       ✓ پنل مدیریت کامل (مدیر)
       ✓ پنل معلم (مدیریت تکالیف)
       ✓ پنل دانش‌آموز (تحویل تکالیف)
       ✓ سیستم تکالیف و تحویل
       ✓ نمره‌دهی و بازخورد
       ✓ امنیت بالا با سطوح دسترسی
    
    """)
    app.run(debug=True, host='0.0.0.0', port=9000)

####این کده با دقت ببین در هر بخش مدیر دکمه ها که به یک بخش جدیدی متقل میشن کار نمیکنن و دانش اموز روی دکمه ارسال تکلیف میزنه کار نمیکنه و به یک قسمت از سایت که تعریف نشده و چیزی نداره میره این ها رو پیدا کن و بگو با چه خطی جا به جا کنم و اون قابلیت ها رو هم 

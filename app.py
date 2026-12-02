
from flask import Flask, request, redirect, url_for, session, flash, render_template_string, get_flashed_messages
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
from markupsafe import Markup

app = Flask(__name__)
app.secret_key = "smart_appointment_secret_2026"

DATABASE = "database.db"


# DATABASE SETUP
def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def initialize_database():
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            service TEXT NOT NULL,
            appointment_date TEXT NOT NULL,
            appointment_time TEXT NOT NULL,
            purpose TEXT,
            status TEXT DEFAULT 'Booked',
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    db.commit()
    db.close()


# COMMON WEBSITE DESIGN
BASE = """
<!DOCTYPE html>
<html>
<head>
<title>{{ title }} | Smart Appointment System</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f1f5ff;
    color: #26324a;
}
nav {
    background: #263c91;
    padding: 18px 7%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
}
nav h2 { color: white; margin: 0; }
nav a {
    color: white;
    text-decoration: none;
    margin: 0 9px;
    font-weight: bold;
}
.container {
    max-width: 950px;
    margin: 45px auto;
    padding: 25px;
}
.card {
    background: white;
    padding: 30px;
    border-radius: 15px;
    box-shadow: 0 5px 20px #dce2f2;
    margin-bottom: 22px;
}
h1, h2 { color: #263c91; }
p { line-height: 1.6; }
input, select, textarea {
    width: 100%;
    padding: 12px;
    margin: 9px 0 18px;
    border: 1px solid #ccd3e3;
    border-radius: 7px;
    font-size: 15px;
}
button, .btn {
    display: inline-block;
    background: #354eb4;
    color: white;
    padding: 12px 22px;
    border: none;
    border-radius: 7px;
    text-decoration: none;
    cursor: pointer;
    font-size: 15px;
}
.btn-secondary { background: #64748b; }
.btn-danger { background: #dc3545; }
.hero { text-align: center; padding: 55px 20px; }
.hero h1 { font-size: 38px; }
.hero p { font-size: 18px; color: #64748b; }
table { width: 100%; border-collapse: collapse; }
th, td {
    padding: 13px;
    border-bottom: 1px solid #ddd;
    text-align: left;
}
th { background: #e8edff; }
.message {
    background: #e0f2e9;
    padding: 12px;
    border-radius: 7px;
    margin-bottom: 15px;
}
footer {
    text-align: center;
    padding: 20px;
    color: #64748b;
}
@media(max-width:600px) {
    .hero h1 { font-size: 29px; }
    .container { margin: 20px auto; padding: 12px; }
    nav { padding: 15px; }
    table { font-size: 12px; }
}
</style>
</head>
<body>
<nav>
<h2>Smart Appointment</h2>
<div>
<a href="/">Home</a>
{% if session.get('user_id') %}
<a href="/dashboard">Dashboard</a>
<a href="/book">Book</a>
<a href="/logout">Logout</a>
{% else %}
<a href="/register">Register</a>
<a href="/login">Login</a>
{% endif %}
</div>
</nav>
<div class="container">
{% for message in messages %}
<div class="message">{{ message }}</div>
{% endfor %}
{{ content }}
</div>
<footer>Smart Appointment Booking & Reminder System | Python Flask & SQLite</footer>
</body>
</html>
"""


def show_page(title, content, **kwargs):
    messages = get_flashed_messages()
    return render_template_string(
        BASE,
        title=title,
        content=Markup(content),
        messages=messages,
        **kwargs
    )


# HOME PAGE
@app.route("/")
def home():
    content = """
    <div class="card hero">
        <h1>Smart Appointment Booking System</h1>
        <p>Welcome to your smart and easy appointment management platform.</p>
        <p>Book appointments, manage schedules and stay updated.</p>
        <br>
        <a class="btn" href="/book">Book Appointment</a>
        <a class="btn btn-secondary" href="/dashboard">My Dashboard</a>
        <h3>Your Time, Our Priority!</h3>
    </div>
    """
    return show_page("Home", content)


# REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not name or not email or len(password) < 6:
            flash("Enter valid details. Password must be at least 6 characters.")
            return redirect(url_for("register"))

        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (name,email,password) VALUES (?,?,?)",
                (name, email, generate_password_hash(password))
            )
            db.commit()
            flash("Registration successful! Please login.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("This email is already registered.")
        finally:
            db.close()

    content = """
    <div class="card">
    <h2>Create Your Account</h2>
    <form method="POST">
        <label>Full Name</label>
        <input name="name" required placeholder="Enter your name">
        <label>Email Address</label>
        <input type="email" name="email" required placeholder="Enter email">
        <label>Password</label>
        <input type="password" name="password" minlength="6" required placeholder="Minimum 6 characters">
        <button type="submit">Register</button>
    </form>
    <p>Already registered? <a href="/login">Login here</a></p>
    </div>
    """
    return show_page("Register", content)


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE email=?", (email,)
        ).fetchone()
        db.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            flash("Welcome back!")
            return redirect(url_for("dashboard"))

        flash("Incorrect email or password.")

    content = """
    <div class="card">
    <h2>User Login</h2>
    <form method="POST">
        <label>Email</label>
        <input type="email" name="email" required>
        <label>Password</label>
        <input type="password" name="password" required>
        <button type="submit">Login</button>
    </form>
    <p>New user? <a href="/register">Create an account</a></p>
    </div>
    """
    return show_page("Login", content)


# APPOINTMENT BOOKING
@app.route("/book", methods=["GET", "POST"])
def book():
    if not session.get("user_id"):
        flash("Please login before booking an appointment.")
        return redirect(url_for("login"))

    if request.method == "POST":
        service = request.form["service"]
        appointment_date = request.form["appointment_date"]
        appointment_time = request.form["appointment_time"]
        purpose = request.form["purpose"].strip()

        try:
            selected = datetime.strptime(
                appointment_date + " " + appointment_time,
                "%Y-%m-%d %H:%M"
            )
            if selected <= datetime.now():
                flash("Please select a future appointment date and time.")
                return redirect(url_for("book"))
        except ValueError:
            flash("Please enter a valid date and time.")
            return redirect(url_for("book"))

        db = get_db()
        db.execute("""
            INSERT INTO appointments
            (user_id,service,appointment_date,appointment_time,purpose)
            VALUES (?,?,?,?,?)
        """, (
            session["user_id"], service,
            appointment_date, appointment_time, purpose
        ))
        db.commit()
        db.close()

        flash("Your appointment has been booked successfully!")
        return redirect(url_for("dashboard"))

    content = """
    <div class="card">
    <h2>Book Your Appointment</h2>
    <form method="POST">
        <label>Select Service</label>
        <select name="service" required>
            <option value="">Choose a service</option>
            <option>Doctor Consultation</option>
            <option>Salon Appointment</option>
            <option>Academic Counselling</option>
            <option>Business Meeting</option>
            <option>Other</option>
        </select>
        <label>Appointment Date</label>
        <input type="date" name="appointment_date" min="{{ today }}" required>
        <label>Appointment Time</label>
        <input type="time" name="appointment_time" required>
        <label>Purpose / Description</label>
        <textarea name="purpose" rows="3" placeholder="Enter appointment details"></textarea>
        <button type="submit">Confirm Booking</button>
    </form>
    </div>
    """
    content = render_template_string(content, today=date.today().isoformat())
    return show_page("Book Appointment", content)


# USER DASHBOARD
@app.route("/dashboard")
def dashboard():
    if not session.get("user_id"):
        flash("Please login first.")
        return redirect(url_for("login"))

    db = get_db()
    appointments = db.execute("""
        SELECT * FROM appointments
        WHERE user_id=?
        ORDER BY appointment_date, appointment_time
    """, (session["user_id"],)).fetchall()
    db.close()

    rows = ""
    upcoming = 0

    for item in appointments:
        appointment_dt = datetime.strptime(
            item["appointment_date"] + " " + item["appointment_time"],
            "%Y-%m-%d %H:%M"
        )

        reminder = ""
        if item["status"] == "Booked" and appointment_dt > datetime.now():
            upcoming += 1
            reminder = "<b style='color:green'>Upcoming</b>"

        cancel = ""
        if item["status"] == "Booked":
            cancel = f"""
            <form method="POST" action="/cancel/{item['id']}">
            <button class="btn-danger" type="submit">Cancel</button>
            </form>
            """

        rows += f"""
        <tr>
            <td>{item['service']}</td>
            <td>{item['appointment_date']}</td>
            <td>{item['appointment_time']}</td>
            <td>{item['status']}</td>
            <td>{reminder}</td>
            <td>{cancel}</td>
        </tr>
        """

    if not rows:
        rows = "<tr><td colspan='6'>No appointments booked yet.</td></tr>"

    content = f"""
    <div class="card">
        <h2>Welcome, {session['name']}!</h2>
        <p>Your personal appointment dashboard.</p>
        <h3>Upcoming Appointments: {upcoming}</h3>
        <a href="/book" class="btn">+ Book New Appointment</a>
    </div>
    <div class="card">
        <h2>My Appointments</h2>
        <p>Check your appointment status and upcoming reminders here.</p>
        <table>
        <tr>
            <th>Service</th><th>Date</th><th>Time</th>
            <th>Status</th><th>Reminder</th><th>Action</th>
        </tr>
        {rows}
        </table>
    </div>
    """
    return show_page("Dashboard", content)


# CANCEL APPOINTMENT
@app.route("/cancel/<int:appointment_id>", methods=["POST"])
def cancel(appointment_id):
    if not session.get("user_id"):
        return redirect(url_for("login"))

    db = get_db()
    db.execute("""
        UPDATE appointments SET status='Cancelled'
        WHERE id=? AND user_id=? AND status='Booked'
    """, (appointment_id, session["user_id"]))
    db.commit()
    db.close()

    flash("Appointment cancellation request processed.")
    return redirect(url_for("dashboard"))


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("home"))


# START APPLICATION
if __name__ == "__main__":
    initialize_database()
    app.run(debug=True)

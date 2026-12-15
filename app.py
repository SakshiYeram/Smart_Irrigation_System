import re
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash, jsonify, Response
)
from functools import wraps
from datetime import datetime
import csv
import io

from database import initialize_database, get_connection, verify_user, create_user

app = Flask(__name__)
app.secret_key = "smart_irrigation_demo_secret_key"

initialize_database()

MIN_MOISTURE = 40
MAX_MOISTURE = 60
SIMULATION_INTERVAL = 10


# ---------------- LOGIN PROTECTION ----------------

def login_required(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("login"))

        return func(*args, **kwargs)

    return wrapper


# ---------------- LOGIN ----------------

@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = verify_user(username, password)

        if user:

            session.clear()
            session["user_id"] = user[0]
            session["username"] = user[1]

            return redirect(url_for("dashboard"))

        flash("Invalid username or password!", "error")

    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([full_name, username, email, password, confirm_password]):
            flash("All fields are required.", "error")
            return render_template("signup.html")

        if len(full_name) > 100:
            flash("Full name must not exceed 100 characters.", "error")
            return render_template("signup.html")

        if len(username) < 3 or len(username) > 30:
            flash("Username must contain 3 to 30 characters.", "error")
            return render_template("signup.html")

        if not username.replace("_", "").isalnum():
            flash("Username can contain only letters, numbers and underscores.", "error")
            return render_template("signup.html")

        if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Please enter a valid email address.", "error")
            return render_template("signup.html")

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return render_template("signup.html")

        if len(password) > 128:
            flash("Password must not exceed 128 characters.", "error")
            return render_template("signup.html")

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("signup.html")

        if create_user(full_name, username, email, password):
            flash("Account created successfully. Please login.", "success")
            return redirect(url_for("login"))

        flash("Username or email is already registered.", "error")

    return render_template("signup.html")
# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
@login_required
def dashboard():

    return render_template(
        "dashboard.html",
        username=session.get("username")
    )


# ---------------- OTHER PAGES ----------------

@app.route("/monitoring")
@login_required
def monitoring():
    return render_template("monitoring.html")


@app.route("/irrigation")
@login_required
def irrigation():
    return render_template("irrigation.html")


@app.route("/history")
@login_required
def history():

    conn = get_connection()

    readings = conn.execute("""
        SELECT * FROM readings
        ORDER BY id DESC LIMIT 100
    """).fetchall()

    logs = conn.execute("""
        SELECT * FROM irrigation_logs
        ORDER BY id DESC LIMIT 100
    """).fetchall()

    conn.close()

    return render_template(
        "history.html",
        readings=readings,
        logs=logs
    )


# ---------------- MOISTURE SIMULATION ----------------

def update_system():

    conn = get_connection()

    state = conn.execute("""
        SELECT * FROM system_state WHERE id = 1
    """).fetchone()

    moisture = float(state["moisture"])
    pump_on = state["pump_on"]
    auto_mode = state["auto_mode"]

    now_dt = datetime.now()
    now = now_dt.strftime("%Y-%m-%d %H:%M:%S")

    last_time = state["last_simulated_at"]

    if last_time:

        last_dt = datetime.strptime(
            last_time, "%Y-%m-%d %H:%M:%S"
        )

    else:
        last_dt = now_dt

    elapsed = (now_dt - last_dt).total_seconds()

    # Update simulation only once per 10 seconds
    if elapsed >= SIMULATION_INTERVAL:

        old_pump = pump_on

        # Automatic irrigation control
        if auto_mode:

            if moisture < MIN_MOISTURE:
                pump_on = 1

            elif moisture >= MAX_MOISTURE:
                pump_on = 0

        # Simulate moisture changes
        if pump_on:
            moisture += 2
        else:
            moisture -= 1

        moisture = max(0, min(100, moisture))

        # Stop pump when target moisture is reached
        if auto_mode and moisture >= MAX_MOISTURE:
            pump_on = 0

        # Update database state
        conn.execute("""
            UPDATE system_state
            SET moisture = ?,
                pump_on = ?,
                updated_at = ?,
                last_simulated_at = ?
            WHERE id = 1
        """, (moisture, pump_on, now, now))

        # Save moisture reading
        conn.execute("""
            INSERT INTO readings (moisture, recorded_at)
            VALUES (?, ?)
        """, (moisture, now))

        # Save pump status changes
        if old_pump != pump_on:

            conn.execute("""
                INSERT INTO irrigation_logs
                (status, mode, recorded_at)
                VALUES (?, ?, ?)
            """, (
                "ON" if pump_on else "OFF",
                "Automatic" if auto_mode else "Manual",
                now
            ))

        conn.commit()

    # Fetch latest saved state
    state = conn.execute("""
        SELECT * FROM system_state WHERE id = 1
    """).fetchone()

    result = {
        "moisture": round(float(state["moisture"]), 1),
        "pump_on": bool(state["pump_on"]),
        "auto_mode": bool(state["auto_mode"]),
        "minimum": MIN_MOISTURE,
        "maximum": MAX_MOISTURE,
        "updated_at": state["updated_at"]
    }

    conn.close()

    return result


# ---------------- CURRENT STATUS API ----------------

@app.route("/api/status")
@login_required
def api_status():

    return jsonify(update_system())


# ---------------- IRRIGATION CONTROL API ----------------

@app.route("/api/control", methods=["POST"])
@login_required
def api_control():

    data = request.get_json(silent=True) or {}

    conn = get_connection()

    state = conn.execute("""
        SELECT * FROM system_state WHERE id = 1
    """).fetchone()

    old_pump = state["pump_on"]
    pump_on = old_pump
    auto_mode = state["auto_mode"]

    action = data.get("action")

    if action == "auto":

        auto_mode = 1

        if state["moisture"] < MIN_MOISTURE:
            pump_on = 1

        elif state["moisture"] >= MAX_MOISTURE:
            pump_on = 0

    elif action == "manual":

        auto_mode = 0

    elif action == "on":

        if auto_mode:
            conn.close()

            return jsonify({
                "success": False,
                "message": "Switch to Manual mode first."
            }), 400

        pump_on = 1

    elif action == "off":

        if auto_mode:
            conn.close()

            return jsonify({
                "success": False,
                "message": "Switch to Manual mode first."
            }), 400

        pump_on = 0

    else:

        conn.close()

        return jsonify({
            "success": False,
            "message": "Invalid control action."
        }), 400

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn.execute("""
        UPDATE system_state
        SET pump_on = ?,
            auto_mode = ?,
            updated_at = ?
        WHERE id = 1
    """, (pump_on, auto_mode, now))

    if old_pump != pump_on:

        conn.execute("""
            INSERT INTO irrigation_logs
            (status, mode, recorded_at)
            VALUES (?, ?, ?)
        """, (
            "ON" if pump_on else "OFF",
            "Automatic" if auto_mode else "Manual",
            now
        ))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": "Irrigation settings updated."
    })


# ---------------- HISTORY FILTER API ----------------

@app.route("/api/history")
@login_required
def api_history():

    start = request.args.get("start", "")
    end = request.args.get("end", "")

    conn = get_connection()

    query = "SELECT * FROM readings WHERE 1=1"
    params = []

    if start:
        query += " AND date(recorded_at) >= date(?)"
        params.append(start)

    if end:
        query += " AND date(recorded_at) <= date(?)"
        params.append(end)

    query += " ORDER BY id ASC LIMIT 500"

    rows = conn.execute(query, params).fetchall()

    conn.close()

    return jsonify([
        {
            "moisture": row["moisture"],
            "time": row["recorded_at"]
        }
        for row in rows
    ])


# ---------------- CSV REPORT HELPER ----------------

def create_csv_response(headers, rows, filename):

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(headers)

    for row in rows:
        writer.writerow(row)

    # UTF-8 BOM helps Excel display the CSV correctly
    csv_content = "\ufeff" + output.getvalue()

    return Response(
        csv_content,
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )


def get_date_filters():

    start = request.args.get("start", "").strip()
    end = request.args.get("end", "").strip()

    return start, end


# ---------------- DOWNLOAD MOISTURE REPORT ----------------

@app.route("/export/moisture.csv")
@login_required
def export_moisture():

    start, end = get_date_filters()

    query = """
        SELECT moisture, recorded_at
        FROM readings
        WHERE 1=1
    """

    params = []

    if start:
        query += " AND date(recorded_at) >= date(?)"
        params.append(start)

    if end:
        query += " AND date(recorded_at) <= date(?)"
        params.append(end)

    query += " ORDER BY id ASC"

    conn = get_connection()
    rows = conn.execute(query, params).fetchall()
    conn.close()

    report_rows = [
        [row["moisture"], row["recorded_at"]]
        for row in rows
    ]

    return create_csv_response(
        ["Moisture Level (%)", "Date & Time"],
        report_rows,
        "moisture_report.csv"
    )


# ---------------- DOWNLOAD IRRIGATION REPORT ----------------

@app.route("/export/irrigation.csv")
@login_required
def export_irrigation():

    start, end = get_date_filters()

    query = """
        SELECT status, mode, recorded_at
        FROM irrigation_logs
        WHERE 1=1
    """

    params = []

    if start:
        query += " AND date(recorded_at) >= date(?)"
        params.append(start)

    if end:
        query += " AND date(recorded_at) <= date(?)"
        params.append(end)

    query += " ORDER BY id ASC"

    conn = get_connection()
    rows = conn.execute(query, params).fetchall()
    conn.close()

    report_rows = [
        [row["status"], row["mode"], row["recorded_at"]]
        for row in rows
    ]

    return create_csv_response(
        ["Pump Status", "Control Mode", "Date & Time"],
        report_rows,
        "irrigation_report.csv"
    )


# ---------------- LOGOUT ----------------

@app.route("/logout")
@login_required
def logout():

    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)

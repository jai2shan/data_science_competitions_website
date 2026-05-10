"""
app.py — Main Flask application.

Runs the web server and defines all URL routes.
Start the app with:  python app.py
Then open:           http://localhost:5000
"""

import os
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

import database as db
import evaluate

# ── App setup ───────────────────────────────────────────────────────────────

app = Flask(__name__)
app.secret_key = "change-this-to-a-random-string-before-going-live"

UPLOAD_FOLDER      = "uploads"        # Where participant submissions are stored
GROUND_TRUTH_FOLDER = "ground_truth"  # Where admin-uploaded answer keys are stored

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(GROUND_TRUTH_FOLDER, exist_ok=True)

# Metrics that are available when creating a competition
METRICS = {
    "accuracy": {"label": "Accuracy",  "higher_is_better": True},
    "rmse":     {"label": "RMSE",      "higher_is_better": False},
    "logloss":  {"label": "Log Loss",  "higher_is_better": False},
}


# ── Helper ──────────────────────────────────────────────────────────────────

def login_required(func):
    """Simple decorator: redirect to login page if user is not logged in."""
    from functools import wraps
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


def admin_required(func):
    """Simple decorator: redirect to home if user is not an admin."""
    from functools import wraps
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Admin access required.", "danger")
            return redirect(url_for("index"))
        return func(*args, **kwargs)
    return wrapper


# ── Public routes ────────────────────────────────────────────────────────────

@app.route("/")
def index():
    competitions = db.get_all_competitions()
    return render_template("index.html", competitions=competitions)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email    = request.form["email"].strip()
        password = request.form["password"]

        if not username or not email or not password:
            flash("All fields are required.", "danger")
            return redirect(url_for("register"))

        if db.get_user_by_username(username):
            flash("Username already taken.", "danger")
            return redirect(url_for("register"))

        db.create_user(username, email, generate_password_hash(password))
        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = db.get_user_by_username(username)

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"]  = user["id"]
            session["username"] = user["username"]
            session["is_admin"] = bool(user["is_admin"])
            flash(f"Welcome back, {username}!", "success")
            return redirect(url_for("index"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ── Competition routes ────────────────────────────────────────────────────────

@app.route("/competition/<int:comp_id>")
def competition(comp_id):
    comp = db.get_competition(comp_id)
    if not comp:
        flash("Competition not found.", "danger")
        return redirect(url_for("index"))

    leaderboard = db.get_leaderboard(comp_id)
    user_submissions  = []
    submissions_today = 0

    if "user_id" in session:
        user_submissions  = db.get_user_submissions(session["user_id"], comp_id)
        submissions_today = db.get_submissions_today(session["user_id"], comp_id)

    return render_template(
        "competition.html",
        comp=comp,
        leaderboard=leaderboard,
        user_submissions=user_submissions,
        submissions_today=submissions_today,
        metrics=METRICS,
    )


@app.route("/competition/<int:comp_id>/submit", methods=["POST"])
@login_required
def submit(comp_id):
    comp = db.get_competition(comp_id)
    if not comp:
        flash("Competition not found.", "danger")
        return redirect(url_for("index"))

    if not comp["is_active"]:
        flash("This competition is not accepting submissions.", "warning")
        return redirect(url_for("competition", comp_id=comp_id))

    # ── Check daily submission limit ──────────────────────────────────────
    submissions_today = db.get_submissions_today(session["user_id"], comp_id)
    if submissions_today >= comp["max_submissions_per_day"]:
        flash(
            f"You have reached the daily limit of {comp['max_submissions_per_day']} submissions. "
            "Try again tomorrow.",
            "danger",
        )
        return redirect(url_for("competition", comp_id=comp_id))

    # ── Validate uploaded file ────────────────────────────────────────────
    if "file" not in request.files or request.files["file"].filename == "":
        flash("Please select a CSV file to upload.", "danger")
        return redirect(url_for("competition", comp_id=comp_id))

    file = request.files["file"]
    if not file.filename.lower().endswith(".csv"):
        flash("Only .csv files are accepted.", "danger")
        return redirect(url_for("competition", comp_id=comp_id))

    # ── Save the file ─────────────────────────────────────────────────────
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = f"user{session['user_id']}_comp{comp_id}_{timestamp}.csv"
    filepath  = os.path.join(UPLOAD_FOLDER, safe_name)
    file.save(filepath)

    # ── Score the submission ──────────────────────────────────────────────
    ground_truth_path = os.path.join(GROUND_TRUTH_FOLDER, f"comp_{comp_id}_truth.csv")
    score, error = evaluate.score_submission(filepath, ground_truth_path, comp["metric"])

    if error:
        os.remove(filepath)  # Don't keep files that failed scoring
        flash(f"Scoring error: {error}", "danger")
        return redirect(url_for("competition", comp_id=comp_id))

    db.save_submission(session["user_id"], comp_id, safe_name, score)
    flash(f"Submission accepted! Your score: {score}", "success")
    return redirect(url_for("competition", comp_id=comp_id))


# ── Admin routes ─────────────────────────────────────────────────────────────

@app.route("/admin")
@login_required
@admin_required
def admin():
    competitions = db.get_all_competitions()
    return render_template("admin.html", competitions=competitions)


@app.route("/admin/create", methods=["GET", "POST"])
@login_required
@admin_required
def create_competition():
    if request.method == "POST":
        title       = request.form["title"].strip()
        description = request.form["description"].strip()
        start_date  = request.form["start_date"]
        end_date    = request.form["end_date"]
        metric      = request.form["metric"]
        max_subs    = int(request.form["max_submissions_per_day"])

        if metric not in METRICS:
            flash("Invalid metric selected.", "danger")
            return redirect(url_for("create_competition"))

        higher_is_better = 1 if METRICS[metric]["higher_is_better"] else 0

        comp_id = db.create_competition(
            title, description, start_date, end_date,
            metric, higher_is_better, max_subs
        )

        # Save the ground truth file if provided
        if "ground_truth" in request.files and request.files["ground_truth"].filename:
            gt_file = request.files["ground_truth"]
            gt_path = os.path.join(GROUND_TRUTH_FOLDER, f"comp_{comp_id}_truth.csv")
            gt_file.save(gt_path)

        flash(f'Competition "{title}" created successfully!', "success")
        return redirect(url_for("admin"))

    return render_template("create_competition.html", metrics=METRICS)


@app.route("/admin/toggle/<int:comp_id>")
@login_required
@admin_required
def toggle_competition(comp_id):
    db.toggle_competition_active(comp_id)
    flash("Competition status updated.", "info")
    return redirect(url_for("admin"))


@app.route("/admin/upload_ground_truth/<int:comp_id>", methods=["POST"])
@login_required
@admin_required
def upload_ground_truth(comp_id):
    comp = db.get_competition(comp_id)
    if not comp:
        flash("Competition not found.", "danger")
        return redirect(url_for("admin"))

    if "ground_truth" not in request.files or request.files["ground_truth"].filename == "":
        flash("No file selected.", "danger")
        return redirect(url_for("admin"))

    gt_file = request.files["ground_truth"]
    gt_path = os.path.join(GROUND_TRUTH_FOLDER, f"comp_{comp_id}_truth.csv")
    gt_file.save(gt_path)
    flash(f"Ground truth uploaded for '{comp['title']}'.", "success")
    return redirect(url_for("admin"))


# ── Start the server ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    db.init_db()
    print("Database initialised.")
    print("Open http://localhost:5000 in your browser.")
    app.run(debug=True)

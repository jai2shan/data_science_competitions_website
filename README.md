# DataComp — Internal Data Science Competition Platform

A simple Kaggle-like platform for hosting data science competitions inside your company.
Built with Python (Flask) and SQLite — no complex setup required.

---

## Features

- User registration and login
- Create competitions with custom metrics (Accuracy, RMSE, Log Loss)
- Participants upload CSV prediction files
- Automatic scoring against a ground truth file
- Live leaderboard showing best score per user
- Daily submission limits per user per competition
- Admin panel to manage competitions

---

## Project Structure

```
data-competition-platform/
│
├── app.py              ← Main web server. All URL routes are defined here.
├── database.py         ← All SQL queries (read/write to platform.db)
├── evaluate.py         ← Scoring logic (accuracy, RMSE, log loss)
├── init_admin.py       ← Run once to create your admin account
├── requirements.txt    ← Python packages needed
│
├── templates/          ← HTML pages
│   ├── base.html           ← Shared layout (navbar, footer)
│   ├── index.html          ← Homepage: list of competitions
│   ├── login.html          ← Login page
│   ├── register.html       ← Registration page
│   ├── competition.html    ← Competition detail + leaderboard + submit form
│   ├── admin.html          ← Admin dashboard
│   └── create_competition.html ← Form to create a new competition
│
├── sample_data/        ← Example CSV files for testing
│   ├── ground_truth.csv
│   ├── perfect_submission.csv
│   └── imperfect_submission.csv
│
├── uploads/            ← Auto-created. Stores participant submission files.
├── ground_truth/       ← Auto-created. Stores admin-uploaded answer key files.
└── platform.db         ← Auto-created. The SQLite database file.
```

---

## Setup & Run (Step by Step)

### Step 1 — Install Python packages

```bash
cd data-competition-platform
pip install -r requirements.txt
```

### Step 2 — Create your admin account

```bash
python init_admin.py
```

You will be prompted for a username, email, and password.
This only needs to be run once.

### Step 3 — Start the web server

```bash
python app.py
```

### Step 4 — Open in your browser

```
http://localhost:5000
```

---

## How to Use

### As Admin

1. Log in with the admin account you created.
2. Click **Admin Panel** in the top navigation bar.
3. Click **Create New Competition** and fill in:
   - Title and description
   - Start and end dates
   - Evaluation metric (Accuracy, RMSE, or Log Loss)
   - Max submissions per day (e.g. 3)
   - Upload your **ground truth CSV** (the correct answers)
4. The competition will appear on the homepage and accept submissions.

### As a Participant

1. Register at `/register`
2. Browse competitions on the homepage
3. Click a competition to see the leaderboard and submit form
4. Upload your predictions as a CSV file

---

## Submission File Format

Every submission must be a CSV with exactly two columns:

```csv
id,target
1,0.8
2,0.3
3,0.95
```

- `id` — must match the IDs in the ground truth file exactly
- `target` — your predicted value

The platform will score the file automatically and update the leaderboard.

---

## Supported Metrics

| Metric   | Description                              | Best possible score |
|----------|------------------------------------------|---------------------|
| accuracy | Fraction of correct labels               | 1.0 (higher = better) |
| rmse     | Root Mean Squared Error                  | 0.0 (lower = better)  |
| logloss  | Binary cross-entropy (probabilities 0–1) | 0.0 (lower = better)  |

---

## Testing with Sample Files

1. Create a competition and upload `sample_data/ground_truth.csv` as the answer key.
2. Choose **Accuracy** as the metric.
3. Submit `sample_data/perfect_submission.csv` — you should get score **1.0**
4. Submit `sample_data/imperfect_submission.csv` — you should get score **0.6**

---

## Database

The database is a single file: `platform.db` (SQLite).
You can inspect it directly with any SQLite viewer, or use the command line:

```bash
sqlite3 platform.db
.tables              # show all tables
SELECT * FROM users; # see all users
SELECT * FROM submissions; # see all submissions
.quit
```

**Tables:**
- `users` — user accounts (id, username, email, password_hash, is_admin)
- `competitions` — competition details (id, title, metric, limits, dates)
- `submissions` — every submission ever made (user, competition, score, timestamp)

---

## Changing the Secret Key

Before deploying to a real server, open `app.py` and change this line:

```python
app.secret_key = "change-this-to-a-random-string-before-going-live"
```

Replace it with a long random string. You can generate one with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## Making Someone an Admin

You can promote any user to admin directly in the database:

```bash
sqlite3 platform.db "UPDATE users SET is_admin = 1 WHERE username = 'their_username';"
```

---

## Stopping the Server

Press `Ctrl + C` in the terminal where the server is running.

from flask import Flask, render_template, request, redirect
from database import init_db, get_connection
from config import UPLOAD_FOLDER
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    conn = get_connection()
    mountains = conn.execute("SELECT * FROM mountains").fetchall()
    conn.close()
    return render_template("index.html", mountains=mountains)


@app.route("/add", methods=["POST"])
def add_mountain():
    name = request.form.get("name")
    if name:
        conn = get_connection()
        conn.execute("INSERT INTO mountains (name) VALUES (?)", (name,))
        conn.commit()
        conn.close()
    return redirect("/")


@app.route("/toggle/<int:mountain_id>", methods=["POST"])
def toggle_summit(mountain_id):
    data = request.get_json()
    is_summit = data.get("is_summit", 0)

    conn = get_connection()
    conn.execute(
        "UPDATE mountains SET is_summit = ? WHERE id = ?",
        (is_summit, mountain_id)
    )
    conn.commit()
    conn.close()

    return {"status": "ok"}


@app.route("/upload/<int:mountain_id>", methods=["POST"])
def upload_photo(mountain_id):
    file = request.files.get("photo")
    if not file or file.filename == "":
        return redirect("/")

    if not allowed_file(file.filename):
        return redirect("/")

    filename = secure_filename(file.filename)
    file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

    conn = get_connection()
    conn.execute(
        "UPDATE mountains SET photo = ? WHERE id = ?",
        (filename, mountain_id)
    )
    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/filter/<status>")
def filter_mountains(status):
    conn = get_connection()

    if status == "done":
        rows = conn.execute("SELECT * FROM mountains WHERE is_summit = 1").fetchall()
    elif status == "todo":
        rows = conn.execute("SELECT * FROM mountains WHERE is_summit = 0").fetchall()
    else:
        rows = conn.execute("SELECT * FROM mountains").fetchall()

    conn.close()

    return {
        "data": [
            {
                "id": r["id"],
                "name": r["name"],
                "is_summit": r["is_summit"],
                "photo": r["photo"]
            } for r in rows
        ]
    }


@app.route("/dashboard")
def dashboard():
    conn = get_connection()
    total = conn.execute("SELECT COUNT(*) FROM mountains").fetchone()[0]
    summit = conn.execute("SELECT COUNT(*) FROM mountains WHERE is_summit = 1").fetchone()[0]
    notyet = total - summit
    conn.close()

    progress = int((summit / total) * 100) if total else 0

    return render_template(
        "dashboard.html",
        total=total,
        summit=summit,
        notyet=notyet,
        progress=progress
    )


@app.route("/dashboard/data")
def dashboard_data():
    conn = get_connection()
    data = conn.execute("""
        SELECT is_summit, COUNT(*) 
        FROM mountains 
        GROUP BY is_summit
    """).fetchall()
    conn.close()

    summit = 0
    notyet = 0
    for r in data:
        if r[0] == 1:
            summit = r[1]
        else:
            notyet = r[1]

    return {"summit": summit, "notyet": notyet}


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)



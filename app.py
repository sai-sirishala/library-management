from flask import Flask, render_template, request, redirect
import pandas as pd
import os
from zipfile import BadZipFile
import time

app = Flask(__name__)

FILE = "books.xlsx"

# ---------------- Excel Helpers ----------------

def recreate_excel():
    df = pd.DataFrame({
        "BookID": pd.Series(dtype="int"),
        "Title": pd.Series(dtype="str"),
        "Author": pd.Series(dtype="str"),
        "Status": pd.Series(dtype="str"),
        "IssuedTo": pd.Series(dtype="str")
    })
    df.to_excel(FILE, index=False, engine="openpyxl")

def read_books():
    if not os.path.exists(FILE):
        recreate_excel()

    try:
        df = pd.read_excel(FILE, engine="openpyxl")
    except (BadZipFile, ValueError):
        recreate_excel()
        df = pd.read_excel(FILE, engine="openpyxl")

    if df.empty:
        return df

    df["BookID"] = df["BookID"].astype(int)
    df["Title"] = df["Title"].astype(str)
    df["Author"] = df["Author"].astype(str)
    df["Status"] = df["Status"].astype(str)
    df["IssuedTo"] = df["IssuedTo"].fillna("").astype(str)

    return df

def save_books(df):
    temp = "temp_books.xlsx"
    df.to_excel(temp, index=False, engine="openpyxl")
    time.sleep(0.3)

    if os.path.exists(FILE):
        os.remove(FILE)

    os.rename(temp, FILE)

# ---------------- Student ----------------

@app.route("/")
def student():
    return render_template("student.html")

@app.route("/search", methods=["POST"])
def search():
    key = request.form.get("key", "").strip()
    df = read_books()

    if key == "" or df.empty:
        return render_template("search.html", books=[])

    if key.isdigit():
        result = df[df["BookID"] == int(key)]
    else:
        key = key.lower()
        title_match = df[df["Title"].str.lower() == key]
        author_match = df[df["Author"].str.lower().str.contains(key)]
        result = title_match if not title_match.empty else author_match

    result = result.drop_duplicates("BookID")

    return render_template("search.html", books=result.to_dict(orient="records"))

@app.route("/available")
def available():
    df = read_books()
    return render_template(
        "search.html",
        books=df[df["Status"] == "Available"].to_dict(orient="records")
    )

# ---------------- Librarian ----------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if (
            request.form.get("username") == "admin"
            and request.form.get("password") == "library123"
        ):
            return redirect("/librarian")
    return render_template("login.html")

@app.route("/librarian")
def librarian():
    df = read_books()
    return render_template(
        "librarian.html",
        books=df.to_dict(orient="records")
    )

@app.route("/add", methods=["POST"])
def add():
    df = read_books()

    book_id = int(request.form["id"])
    title = request.form["title"].strip()
    author = request.form["author"].strip()

    if book_id in df["BookID"].values:
        return redirect("/librarian")

    if title.lower() in df["Title"].str.lower().values:
        return redirect("/librarian")

    df.loc[len(df)] = [book_id, title, author, "Available", ""]
    save_books(df)

    return redirect("/librarian")

@app.route("/edit", methods=["POST"])
def edit():
    df = read_books()

    book_id = int(request.form["id"])
    title = request.form["title"].strip()
    author = request.form["author"].strip()

    if title.lower() in df[df["BookID"] != book_id]["Title"].str.lower().values:
        return redirect("/librarian")

    df.loc[df["BookID"] == book_id, ["Title", "Author"]] = [title, author]
    save_books(df)

    return redirect("/librarian")

@app.route("/delete", methods=["POST"])
def delete():
    df = read_books()
    book_id = int(request.form["id"])

    df = df[df["BookID"] != book_id]
    save_books(df)

    return redirect("/librarian")

@app.route("/issue", methods=["POST"])
def issue():
    df = read_books()

    book_id = int(request.form["id"])
    student = request.form["student"].strip()

    if df.loc[df["BookID"] == book_id, "Status"].values[0] == "Issued":
        return redirect("/librarian")

    df.loc[df["BookID"] == book_id, ["Status", "IssuedTo"]] = ["Issued", student]
    save_books(df)

    return redirect("/librarian")

@app.route("/return", methods=["POST"])
def return_book():
    df = read_books()
    book_id = int(request.form["id"])

    df.loc[df["BookID"] == book_id, ["Status", "IssuedTo"]] = ["Available", ""]
    save_books(df)

    return redirect("/librarian")

@app.route("/issued")
def issued():
    df = read_books()
    return render_template(
        "search.html",
        books=df[df["Status"] == "Issued"].to_dict(orient="records")
    )

# ---------------- Run ----------------

if __name__ == "__main__":
    app.run(debug=True)

import os
import sqlite3
from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(24)

FOODS = {1: ("Pizza", 150), 2: ("Burger", 80), 3: ("Coffee", 60),
         4: ("Noodles", 100), 5: ("Sandwich", 70), 6: ("Cake", 120)}
PICS = {1: "🍕", 2: "🍔", 3: "☕", 4: "🍜", 5: "🥪", 6: "🍰"}


def query(sql, values=()):
    db = sqlite3.connect("food.db")
    db.row_factory = sqlite3.Row
    with db:                      # changes apne aap save
        rows = db.execute(sql, values).fetchall()
    db.close()
    return rows


query("""CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY,
         name TEXT, mobile TEXT UNIQUE, password TEXT)""")
query("""CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY,
         user_id INTEGER, total INTEGER, pay TEXT, address TEXT)""")


@app.route("/")
@app.route("/index.html")
def home():
    return render_template("index.html", foods=FOODS, pics=PICS)


@app.route("/menu.html")
def menu():
    return render_template("menu.html", foods=FOODS, pics=PICS)


@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = ""
    if request.method == "POST":
        try:
            query("INSERT INTO users (name, mobile, password) VALUES (?, ?, ?)",
                  (request.form["name"], request.form["mobile"],
                   generate_password_hash(request.form["password"])))
            return redirect("/signin.html")
        except sqlite3.IntegrityError:
            error = "This mobile number is already registered."
    return render_template("signin.html", signup=True, error=error)


@app.route("/signin.html", methods=["GET", "POST"])
def signin():
    error = ""
    if request.method == "POST":
        users = query("SELECT * FROM users WHERE mobile = ?", (request.form["mobile"],))
        if users and check_password_hash(users[0]["password"], request.form["password"]):
            session["user_id"] = users[0]["id"]
            session["name"] = users[0]["name"]   # header mein naam dikhane ke liye
            return redirect("/")
        error = "Wrong mobile number or password."
    return render_template("signin.html", signup=False, error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/add/<int:food_id>")
def add(food_id):
    if food_id in FOODS:
        session["cart"] = session.get("cart", []) + [food_id]
    return redirect("/cart.html")


@app.route("/cart.html")
def cart():
    items = [FOODS[i] for i in session.get("cart", [])]
    total = sum(price for name, price in items)
    return render_template("cart.html", items=items, total=total)


@app.route("/place", methods=["POST"])
def place():
    if "user_id" not in session:
        return redirect("/signin.html")
    total = sum(FOODS[i][1] for i in session.get("cart", []))
    if total:
        query("INSERT INTO orders (user_id, total, pay, address) VALUES (?, ?, ?, ?)",
              (session["user_id"], total, request.form["pay"], request.form["address"]))
        session.pop("cart")
    return redirect("/order.html")


@app.route("/order.html")
def order():
    if "user_id" not in session:
        return redirect("/signin.html")
    order_no = request.args.get("number", "").strip()
    if order_no.isdigit():
        orders = query(
            "SELECT * FROM orders WHERE user_id = ? AND id = ? ORDER BY id DESC",
            (session["user_id"], int(order_no)),
        )
    else:
        orders = query(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",
            (session["user_id"],),
        )
    return render_template("order.html", orders=orders, number=order_no)

if __name__ == "__main__":
    app.run(debug=True)
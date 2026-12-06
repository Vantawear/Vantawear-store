
import os
import sqlite3
import secrets
import json
import re
from pathlib import Path
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash


BASE = Path(__file__).resolve().parent
DB = BASE / "vantawear.db"
UPLOADS = BASE / "static" / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)

ALLOWED = {"png", "jpg", "jpeg", "webp"}

ORDER_STATUSES = [
    "Төлбөр хүлээгдэж байна",
    "Төлбөр баталгаажсан",
    "Бэлтгэж байна",
    "Хүргэлтэд гарсан",
    "Хүргэгдсэн",
    "Цуцалсан"
]

DELIVERY_AREA = "Сайншанд, Дорноговь"

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "0") == "1"


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS products(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price INTEGER NOT NULL,
                sizes TEXT NOT NULL,
                image TEXT DEFAULT '',
                description TEXT DEFAULT ''
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS orders(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                customer TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                product TEXT NOT NULL,
                size TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                total INTEGER NOT NULL,
                proof TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Төлбөр хүлээгдэж байна'
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS settings(
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        if not con.execute("SELECT id FROM products LIMIT 1").fetchone():
            con.execute(
                "INSERT INTO products(name,price,sizes,description) VALUES(?,?,?,?)",
                ("Vanguard Jacket", 70000, "L, XL", "Vantawear streetwear")
            )

        defaults = {
            "bank_name": "Банкны нэрээ тохируулна уу",
            "account_name": "Данс эзэмшигчийн нэр",
            "account_number": "Дансны дугаар",
            "instagram_username": ""
        }

        for k, v in defaults.items():
            con.execute(
                "INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",
                (k, v)
            )

        if not con.execute(
            "SELECT value FROM settings WHERE key='admin_hash'"
        ).fetchone():
            pw = os.environ.get("ADMIN_PASSWORD")

            if not pw:
                pw = secrets.token_urlsafe(16)
                print("ADMIN_PASSWORD not set. Temporary admin password:", pw)

            con.execute(
                "INSERT INTO settings(key,value) VALUES('admin_hash',?)",
                (generate_password_hash(pw),)
            )


def setting(key):
    with db() as con:
        row = con.execute(
            "SELECT value FROM settings WHERE key=?",
            (key,)
        ).fetchone()

        return row["value"] if row else ""


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))

        return fn(*args, **kwargs)

    return wrapper


@app.route("/")
def home():
    with db() as con:
        products = con.execute(
            "SELECT * FROM products ORDER BY id DESC"
        ).fetchall()

    return render_template("store.html", products=products)


@app.route("/order", methods=["POST"])
def order():
    customer = request.form.get("customer", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()
    delivery_area = request.form.get("delivery_area", "").strip()

    if delivery_area != DELIVERY_AREA:
        flash("Одоогоор зөвхөн Сайншанд суманд хүргэлттэй.")
        return redirect(url_for("home"))

    if not all([customer, phone, address]):
        flash("Нэр, утас, хүргэлтийн хаягаа бүрэн оруулна уу.")
        return redirect(url_for("home"))

    try:
        cart = json.loads(request.form.get("cart_json", "[]"))
    except (TypeError, json.JSONDecodeError):
        cart = []

    if not isinstance(cart, list) or not cart or len(cart) > 30:
        flash("Сагс хоосон эсвэл захиалгын мэдээлэл буруу байна.")
        return redirect(url_for("home"))

    lines = []
    total = 0
    total_qty = 0

    with db() as con:
        for item in cart:
            if not isinstance(item, dict):
                flash("Захиалгын мэдээлэл буруу байна.")
                return redirect(url_for("home"))

            pid = item.get("id")
            qty = item.get("qty")
            size = str(item.get("size", "")).strip()

            if (
                not isinstance(pid, int)
                or isinstance(pid, bool)
                or not isinstance(qty, int)
                or isinstance(qty, bool)
                or qty < 1
                or qty > 10
            ):
                flash("Барааны тоо ширхэг буруу байна.")
                return redirect(url_for("home"))

            p = con.execute(
                "SELECT * FROM products WHERE id=?",
                (pid,)
            ).fetchone()

            if not p or size not in [
                s.strip() for s in p["sizes"].split(",")
            ]:
                flash(
                    "Бараа эсвэл размер олдсонгүй. "
                    "Сагсаа шинэчлээд дахин оролдоно уу."
                )
                return redirect(url_for("home"))

            lines.append(f'{p["name"]} / {size} × {qty}')
            total += p["price"] * qty
            total_qty += qty

        code = "VW" + secrets.token_hex(3).upper()
        product_text = "; ".join(lines)

        con.execute("""
            INSERT INTO orders(
                code, customer, phone, address,
                product, size, quantity, total
            )
            VALUES(?,?,?,?,?,?,?,?)
        """, (
            code,
            customer,
            phone,
            address,
            product_text,
            "Олон размер/бараа",
            total_qty,
            total
        ))

    ig_user = re.sub(
        r"[^A-Za-z0-9._]",
        "",
        setting("instagram_username").lstrip("@")
    )

    message = (
        f"Сайн байна уу? Vantawear захиалга\n"
        f"Код: {code}\n"
        f"Нэр: {customer}\n"
        f"Утас: {phone}\n"
        f"Хаяг: {address}\n"
        f"Бараа: {product_text}\n"
        f"Нийт: {total:,}₮\n"
        "Төлбөрийн мэдээллээ баталгаажуулж өгнө үү."
    )

    return render_template(
        "confirmation.html",
        code=code,
        total=total,
        bank_name=setting("bank_name"),
        account_name=setting("account_name"),
        account_number=setting("account_number"),
        ig_user=ig_user,
        message=message
    )


@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        with db() as con:
            row = con.execute(
                "SELECT value FROM settings WHERE key='admin_hash'"
            ).fetchone()

        if row and check_password_hash(
            row["value"],
            request.form.get("password", "")
        ):
            session.clear()
            session["admin"] = True
            return redirect(url_for("admin"))

        flash("Нууц үг буруу байна.")

    return render_template("login.html")


@app.route("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/admin")
@admin_required
def admin():
    with db() as con:
        products = con.execute(
            "SELECT * FROM products ORDER BY id DESC"
        ).fetchall()

        orders = con.execute(
            "SELECT * FROM orders ORDER BY id DESC"
        ).fetchall()

    return render_template(
        "admin.html",
        products=products,
        orders=orders,
        bank_name=setting("bank_name"),
        account_name=setting("account_name"),
        account_number=setting("account_number"),
        instagram_username=setting("instagram_username"),
        statuses=ORDER_STATUSES
    )


@app.route("/admin/product", methods=["POST"])
@admin_required
def add_product():
    name = request.form.get("name", "").strip()
    price = request.form.get("price", type=int)
    sizes = request.form.get("sizes", "").strip()
    desc = request.form.get("description", "").strip()

    image = ""
    f = request.files.get("image")

    if f and f.filename:
        ext = f.filename.rsplit(".", 1)[-1].lower()

        if ext not in ALLOWED:
            flash("Зөвхөн JPG, PNG, WEBP зураг оруулна уу.")
            return redirect(url_for("admin"))

        filename = secure_filename(secrets.token_hex(8) + "." + ext)
        f.save(UPLOADS / filename)
        image = filename

    if name and price and price > 0 and sizes:
        with db() as con:
            con.execute(
                """
                INSERT INTO products(name,price,sizes,image,description)
                VALUES(?,?,?,?,?)
                """,
                (name, price, sizes, image, desc)
            )

        flash("Бараа нэмэгдлээ.")
    else:
        flash("Барааны нэр, үнэ, размерыг зөв бөглөнө үү.")

    return redirect(url_for("admin"))


# БАРАА УСТГАХ
@app.route("/admin/product/delete/<int:product_id>", methods=["POST"])
@admin_required
def delete_product(product_id):
    with db() as con:
        product = con.execute(
            "SELECT * FROM products WHERE id=?",
            (product_id,)
        ).fetchone()

        if not product:
            flash("Устгах бараа олдсонгүй.")
            return redirect(url_for("admin"))

        image = product["image"] or ""

        con.execute(
            "DELETE FROM products WHERE id=?",
            (product_id,)
        )

        # Ижил зураг өөр бараанд ашиглагдаж байвал файлыг устгахгүй
        still_used = False

        if image:
            still_used = con.execute(
                "SELECT id FROM products WHERE image=? LIMIT 1",
                (image,)
            ).fetchone() is not None

    # Зөвхөн тухайн бараанд хамаарах зургийг устгана
    if image and not still_used:
        safe_name = Path(image).name

        if (
            safe_name == image
            and Path(image).suffix.lower().lstrip(".") in ALLOWED
        ):
            image_path = UPLOADS / safe_name

            if image_path.is_file():
                image_path.unlink()

    flash("Бараа амжилттай устгагдлаа. Өмнөх захиалгууд хэвээр үлдсэн.")
    return redirect(url_for("admin"))


@app.route("/admin/status/<int:order_id>", methods=["POST"])
@admin_required
def update_status(order_id):
    status = request.form.get("status", "")

    if status in ORDER_STATUSES:
        with db() as con:
            con.execute(
                "UPDATE orders SET status=? WHERE id=?",
                (status, order_id)
            )

    return redirect(url_for("admin"))


@app.route("/admin/settings", methods=["POST"])
@admin_required
def save_settings():
    with db() as con:
        for key in ["bank_name", "account_name", "account_number"]:
            con.execute(
                """
                INSERT INTO settings(key,value)
                VALUES(?,?)
                ON CONFLICT(key)
                DO UPDATE SET value=excluded.value
                """,
                (key, request.form.get(key, "").strip())
            )

        ig = re.sub(
            r"[^A-Za-z0-9._]",
            "",
            request.form.get("instagram_username", "").strip().lstrip("@")
        )

        con.execute(
            """
            INSERT INTO settings(key,value)
            VALUES('instagram_username',?)
            ON CONFLICT(key)
            DO UPDATE SET value=excluded.value
            """,
            (ig,)
        )

    flash("Данс болон Instagram мэдээлэл хадгалагдлаа.")
    return redirect(url_for("admin"))


init_db()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )

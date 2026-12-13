
import os
from datetime import datetime, timezone

from flask import Flask, render_template, request, redirect, url_for, flash
from pymongo import MongoClient
from pymongo.errors import PyMongoError

app = Flask(__name__)

# ==========================================
# APPLICATION ENVIRONMENT CONFIGURATION
# ==========================================

APP_ENV = os.getenv("APP_ENV", "production").lower()
PORT = int(os.getenv("PORT", "5000"))

if APP_ENV not in ("development", "production"):
    raise ValueError("APP_ENV must be development or production")

app.secret_key = os.environ["FLASK_SECRET_KEY"]

app.config.update(
    DEBUG=(APP_ENV == "development"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(APP_ENV == "production")
)

# ==========================================
# MONGODB CONFIGURATION
# ==========================================

MONGO_HOST = os.environ["MONGO_HOST"]
MONGO_PORT = int(os.getenv("MONGO_PORT", "27017"))
MONGO_DATABASE = os.environ["MONGO_DATABASE"]
MONGO_USERNAME = os.environ["MONGO_APP_USERNAME"]
MONGO_PASSWORD = os.environ["MONGO_APP_PASSWORD"]

client = MongoClient(
    host=MONGO_HOST,
    port=MONGO_PORT,
    username=MONGO_USERNAME,
    password=MONGO_PASSWORD,
    authSource=MONGO_DATABASE,
    serverSelectionTimeoutMS=5000
)

database = client[MONGO_DATABASE]
people = database["people"]

# ==========================================
# HOME PAGE AND REGISTRATION
# ==========================================

@app.route("/", methods=["GET", "POST"])
def index():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        age_value = request.form.get("age", "").strip()
        country = request.form.get("country", "").strip()
        sex = request.form.get("sex", "").strip()

        # Validate required fields
        if not name or not age_value or not country or not sex:
            flash("Please complete all fields.", "error")
            return redirect(url_for("index"))

        if len(name) > 100 or len(country) > 100:
            flash(
                "Name and country must be 100 characters or fewer.",
                "error"
            )
            return redirect(url_for("index"))

        # Validate age
        try:
            age = int(age_value)

            if age < 0 or age > 130:
                raise ValueError

        except ValueError:
            flash("Enter a valid age between 0 and 130.", "error")
            return redirect(url_for("index"))

        # Validate sex
        allowed_sex = [
            "Male",
            "Female",
            "Other",
            "Prefer not to say"
        ]

        if sex not in allowed_sex:
            flash("Please select a valid option.", "error")
            return redirect(url_for("index"))

        # Create person document
        person = {
            "name": name,
            "age": age,
            "country": country,
            "sex": sex,
            "created_at": datetime.now(timezone.utc)
        }

        # Save to MongoDB
        try:
            people.insert_one(person)
            flash("Information saved successfully!", "success")

        except PyMongoError:
            app.logger.exception("MongoDB insert failed")
            flash(
                "Could not save information. Please try again.",
                "error"
            )

        return redirect(url_for("index"))

    # ======================================
    # RETRIEVE REGISTERED PEOPLE
    # ======================================

    try:
        records = list(
            people.find(
                {},
                {
                    "name": 1,
                    "age": 1,
                    "country": 1,
                    "sex": 1,
                    "created_at": 1
                }
            ).sort("_id", -1).limit(100)
        )

        database_status = "Connected"

    except PyMongoError:
        app.logger.exception("MongoDB query failed")
        records = []
        database_status = "Unavailable"

    return render_template(
        "index.html",
        people=records,
        database_status=database_status
    )

# ==========================================
# APPLICATION HEALTH CHECK
# ==========================================

@app.route("/health")
def health():

    try:
        client.admin.command("ping")

        return {
            "status": "healthy",
            "environment": APP_ENV,
            "database": "connected"
        }, 200

    except PyMongoError:

        return {
            "status": "unhealthy",
            "environment": APP_ENV,
            "database": "disconnected"
        }, 503

# ==========================================
# APPLICATION STARTUP
# ==========================================

if __name__ == "__main__":

    if APP_ENV == "development":

        app.run(
            host="0.0.0.0",
            port=PORT,
            debug=True
        )

    else:

        app.run(
            host="0.0.0.0",
            port=PORT,
            debug=False
        )

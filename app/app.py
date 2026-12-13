
import os
from datetime import datetime, timezone

from flask import Flask, render_template, request, redirect, url_for, flash
from pymongo import MongoClient
from pymongo.errors import PyMongoError

app = Flask(__name__)

# Flask configuration from environment variables
app.secret_key = os.environ["FLASK_SECRET_KEY"]

# MongoDB configuration from environment variables
mongo_host = os.environ["MONGO_HOST"]
mongo_port = int(os.environ["MONGO_PORT"])
mongo_database = os.environ["MONGO_DATABASE"]
mongo_username = os.environ["MONGO_APP_USERNAME"]
mongo_password = os.environ["MONGO_APP_PASSWORD"]

client = MongoClient(
    host=mongo_host,
    port=mongo_port,
    username=mongo_username,
    password=mongo_password,
    authSource=mongo_database,
    serverSelectionTimeoutMS=5000
)

database = client[mongo_database]
people = database["people"]


@app.route("/", methods=["GET", "POST"])
def index():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        age_value = request.form.get("age", "").strip()
        country = request.form.get("country", "").strip()
        sex = request.form.get("sex", "").strip()

        if not name or not age_value or not country or not sex:
            flash("Please complete all fields.", "error")
            return redirect(url_for("index"))

        if len(name) > 100 or len(country) > 100:
            flash("Name and country must be 100 characters or fewer.", "error")
            return redirect(url_for("index"))

        try:
            age = int(age_value)
            if age < 0 or age > 130:
                raise ValueError
        except ValueError:
            flash("Enter a valid age between 0 and 130.", "error")
            return redirect(url_for("index"))

        allowed_sex = [
            "Male",
            "Female",
            "Other",
            "Prefer not to say"
        ]

        if sex not in allowed_sex:
            flash("Please select a valid option.", "error")
            return redirect(url_for("index"))

        person = {
            "name": name,
            "age": age,
            "country": country,
            "sex": sex,
            "created_at": datetime.now(timezone.utc)
        }

        try:
            people.insert_one(person)
            flash("Information saved successfully!", "success")

        except PyMongoError:
            app.logger.exception("MongoDB insert failed")
            flash("Could not save information. Please try again.", "error")

        return redirect(url_for("index"))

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


@app.route("/health")
def health():
    try:
        client.admin.command("ping")
        return {"status": "healthy", "database": "connected"}, 200
    except PyMongoError:
        return {"status": "unhealthy", "database": "disconnected"}, 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

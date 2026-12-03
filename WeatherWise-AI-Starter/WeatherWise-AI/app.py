from flask import Flask, render_template, request, redirect, url_for, session, flash
from config import Config
from supabase_client import auth_request, db_request
from weather_service import search_city, get_weather, weather_description, weather_icon
from ai_suggestions import generate_suggestions

app = Flask(__name__)
app.config.from_object(Config)

def is_logged_in():
    return bool(session.get("access_token") and session.get("user_id"))

@app.context_processor
def inject_user():
    return {"logged_in": is_logged_in(), "user_email": session.get("email")}

@app.route("/")
def home():
    return redirect(url_for("dashboard"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if not email or len(password) < 8:
            flash("Enter a valid email and a password with at least 8 characters.", "error")
            return render_template("register.html")
        try:
            result = auth_request("signup", {"email": email, "password": password})
            if result.get("session"):
                session["access_token"] = result["session"]["access_token"]
                session["refresh_token"] = result["session"].get("refresh_token")
                session["user_id"] = result["user"]["id"]
                session["email"] = email
                return redirect(url_for("dashboard"))
            flash("Account created. Check your email to confirm your account, then log in.", "success")
            return redirect(url_for("login"))
        except Exception as exc:
            flash(str(exc), "error")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        try:
            result = auth_request("token?grant_type=password", {"email": email, "password": password})
            session.clear()
            session["access_token"] = result["access_token"]
            session["refresh_token"] = result.get("refresh_token")
            session["user_id"] = result["user"]["id"]
            session["email"] = result["user"].get("email", email)
            return redirect(url_for("dashboard"))
        except Exception as exc:
            flash(str(exc), "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    if session.get("access_token"):
        try:
            auth_request("logout", method="POST", access_token=session.get("access_token"))
        except Exception:
            pass
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))

@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    city = request.form.get("city", "").strip() if request.method == "POST" else request.args.get("city", "Pune")
    unit = request.args.get("unit", "celsius")
    if unit not in ("celsius", "fahrenheit"):
        unit = "celsius"
    try:
        place = search_city(city)
        weather = get_weather(place, unit)
        current = weather["current"]
        daily = weather["daily"]
        hourly = weather["hourly"]
        current_code = current.get("weather_code", 0)
        current["description"] = weather_description(current_code)
        current["icon"] = weather_icon(current_code, current.get("is_day", 1))
        suggestions = generate_suggestions(current, daily)

        # Save a search for signed-in users. A database failure should not hide weather.
        if is_logged_in():
            try:
                db_request("search_history", method="POST",
                    payload={"user_id": session["user_id"], "city_name": place["name"], "country": place["country"]},
                    prefer="return=minimal")
            except Exception:
                pass

        return render_template("dashboard.html", place=place, current=current,
            daily=daily, hourly=hourly, suggestions=suggestions, unit=unit,
            description=weather_description, icon=weather_icon)
    except Exception as exc:
        flash(f"Could not load weather: {exc}", "error")
        return render_template("dashboard.html", place=None, current=None,
            daily=None, hourly=None, suggestions=[], unit=unit,
            description=weather_description, icon=weather_icon)

@app.route("/favorites")
def favorites():
    if not is_logged_in():
        flash("Log in to manage your favorite cities.", "error")
        return redirect(url_for("login"))
    try:
        rows = db_request("favorites", params={"select": "*", "user_id": f"eq.{session['user_id']}", "order": "created_at.desc"})
    except Exception as exc:
        rows = []
        flash(f"Could not load favorites: {exc}", "error")
    return render_template("favorites.html", favorites=rows)

@app.route("/favorites/add", methods=["POST"])
def add_favorite():
    if not is_logged_in():
        return redirect(url_for("login"))
    city = request.form.get("city", "").strip()
    try:
        place = search_city(city)
        db_request("favorites", method="POST",
            payload={"user_id": session["user_id"], "city_name": place["name"],
                     "country": place["country"], "latitude": place["latitude"],
                     "longitude": place["longitude"]},
            prefer="return=minimal")
        flash(f"{place['name']} added to favorites.", "success")
    except Exception as exc:
        flash(f"Could not save favorite: {exc}", "error")
    return redirect(url_for("favorites"))

@app.route("/favorites/delete/<int:favorite_id>", methods=["POST"])
def delete_favorite(favorite_id):
    if not is_logged_in():
        return redirect(url_for("login"))
    try:
        db_request("favorites", method="DELETE",
            params={"id": f"eq.{favorite_id}", "user_id": f"eq.{session['user_id']}"},
            prefer="return=minimal")
        flash("Favorite removed.", "success")
    except Exception as exc:
        flash(f"Could not remove favorite: {exc}", "error")
    return redirect(url_for("favorites"))

@app.errorhandler(413)
def too_large(_error):
    return "Request too large.", 413

if __name__ == "__main__":
    app.run(debug=True)

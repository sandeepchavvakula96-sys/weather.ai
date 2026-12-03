
import os
import streamlit as st
import pandas as pd
import plotly.express as px

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="WeatherWise AI",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# LOAD STREAMLIT SECRETS
# ==========================================

for key in ["SUPABASE_URL", "SUPABASE_ANON_KEY", "SECRET_KEY"]:
    try:
        if key in st.secrets:
            os.environ[key] = str(st.secrets[key])
    except Exception:
        pass

# ==========================================
# IMPORT PROJECT MODULES
# ==========================================

from supabase_client import auth_request, db_request
from weather_service import (
    search_city,
    get_weather,
    weather_description,
    weather_icon
)
from ai_suggestions import generate_suggestions

# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background:
    radial-gradient(circle at 10% 10%, #24205b 0%, transparent 35%),
    radial-gradient(circle at 90% 80%, #152c59 0%, transparent 35%),
    #090d1e;
    color: #ffffff;
}

section[data-testid="stSidebar"] {
    background: #11162b;
    border-right: 1px solid #252b4c;
}

section[data-testid="stSidebar"] * {
    color: #ffffff;
}

h1, h2, h3 {
    color: #ffffff !important;
}

.weather-card {
    background: linear-gradient(135deg, #28265d, #172e58);
    border: 1px solid #414b82;
    border-radius: 22px;
    padding: 25px;
    margin-bottom: 18px;
}

.metric-card {
    background: #171e38;
    border: 1px solid #303b65;
    border-radius: 16px;
    padding: 18px;
    text-align: center;
}

.metric-value {
    font-size: 25px;
    font-weight: 800;
    color: #ffffff;
}

.metric-label {
    font-size: 13px;
    color: #aebce5;
}

.tip-card {
    background: #1b2545;
    border-left: 4px solid #8b7cff;
    padding: 15px;
    border-radius: 10px;
    margin-bottom: 12px;
}

div.stButton > button {
    background: linear-gradient(90deg, #7165ee, #3486ed);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 700;
    min-height: 42px;
}

div.stButton > button:hover {
    border: 1px solid #ffffff;
    color: white;
}

div[data-testid="stForm"] {
    background: #151c35;
    padding: 20px;
    border: 1px solid #303b65;
    border-radius: 15px;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# SESSION STATE
# ==========================================

defaults = {
    "access_token": None,
    "refresh_token": None,
    "user_id": None,
    "email": None,
    "city": "Pune",
    "unit": "celsius",
    "weather_data": None,
    "place_data": None,
    "suggestions": [],
    "page": "Weather Dashboard"
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def is_logged_in():
    return bool(
        st.session_state.get("access_token")
        and st.session_state.get("user_id")
    )


# ==========================================
# AUTHENTICATION
# ==========================================

def register_user():

    st.subheader("Create Your Account")
    st.write("Join WeatherWise AI.")

    with st.form("register_form"):

        email = st.text_input("Email Address")
        password = st.text_input(
            "Password",
            type="password"
        )
        confirm = st.text_input(
            "Confirm Password",
            type="password"
        )

        submit = st.form_submit_button(
            "Create Account",
            use_container_width=True
        )

    if submit:

        email = email.strip()

        if not email or "@" not in email:
            st.error("Enter a valid email address.")
            return

        if len(password) < 8:
            st.error("Password must contain at least 8 characters.")
            return

        if password != confirm:
            st.error("Passwords do not match.")
            return

        try:

            result = auth_request(
                "signup",
                {
                    "email": email,
                    "password": password
                }
            )

            if result.get("session"):

                st.session_state.access_token = (
                    result["session"]["access_token"]
                )

                st.session_state.refresh_token = (
                    result["session"].get("refresh_token")
                )

                st.session_state.user_id = result["user"]["id"]
                st.session_state.email = email

                st.success("Registration successful!")
                st.rerun()

            else:

                st.success(
                    "Account created! Check your email "
                    "and confirm your account before logging in."
                )

        except Exception as exc:
            st.error(f"Registration failed: {exc}")


def login_user():

    st.subheader("Welcome Back")

    with st.form("login_form"):

        email = st.text_input("Email Address")
        password = st.text_input(
            "Password",
            type="password"
        )

        submit = st.form_submit_button(
            "Login",
            use_container_width=True
        )

    if submit:

        try:

            result = auth_request(
                "token?grant_type=password",
                {
                    "email": email.strip(),
                    "password": password
                }
            )

            st.session_state.access_token = result["access_token"]
            st.session_state.refresh_token = result.get("refresh_token")
            st.session_state.user_id = result["user"]["id"]
            st.session_state.email = result["user"].get(
                "email", email.strip()
            )

            st.success("Login successful!")
            st.rerun()

        except Exception as exc:
            st.error(f"Login failed: {exc}")


def logout_user():

    token = st.session_state.get("access_token")

    if token:
        try:
            auth_request(
                "logout",
                method="POST",
                access_token=token
            )
        except Exception:
            pass

    for key, value in defaults.items():
        st.session_state[key] = value

    st.success("Logged out successfully.")
    st.rerun()


# ==========================================
# SAVE SEARCH HISTORY
# ==========================================

def save_search(place):

    if not is_logged_in():
        return

    try:

        db_request(
            "search_history",
            method="POST",
            payload={
                "user_id": st.session_state.user_id,
                "city_name": place["name"],
                "country": place["country"]
            },
            prefer="return=minimal"
        )

    except Exception as exc:
        st.warning(f"Search history could not be saved: {exc}")


# ==========================================
# WEATHER SEARCH
# ==========================================

def load_weather(city, unit):

    try:

        with st.spinner("Fetching live weather information..."):

            place = search_city(city)
            weather = get_weather(place, unit)

        current = weather["current"]
        daily = weather["daily"]
        hourly = weather["hourly"]

        code = current.get("weather_code", 0)

        description = weather_description(code)

        icon = weather_icon(
            code,
            current.get("is_day", 1)
        )

        suggestions = generate_suggestions(
            current,
            daily
        )

        st.session_state.weather_data = weather
        st.session_state.place_data = place
        st.session_state.suggestions = suggestions

        save_search(place)

        st.success("Weather information updated!")

    except Exception as exc:

        st.session_state.weather_data = None
        st.session_state.place_data = None

        st.error(f"Unable to get weather: {exc}")


# ==========================================
# DASHBOARD
# ==========================================

def show_dashboard():

    st.title("🌦️ WeatherWise AI")
    st.caption("Your intelligent weather companion.")

    # Search
    with st.form("weather_search"):

        col1, col2 = st.columns([4, 1])

        city = col1.text_input(
            "Search City",
            value=st.session_state.city,
            placeholder="Enter a city name"
        )

        search = col2.form_submit_button(
            "Search 🔍",
            use_container_width=True
        )

    if search:

        if city.strip():

            st.session_state.city = city.strip()

            load_weather(
                city.strip(),
                st.session_state.unit
            )

        else:
            st.warning("Enter a city name.")

    if st.session_state.weather_data is None:

        load_weather(
            st.session_state.city,
            st.session_state.unit
        )

    weather = st.session_state.weather_data
    place = st.session_state.place_data

    if not weather or not place:
        return

    current = weather["current"]
    daily = weather["daily"]
    hourly = weather["hourly"]

    code = current.get("weather_code", 0)

    description = weather_description(code)

    icon = weather_icon(
        code,
        current.get("is_day", 1)
    )

    unit = (
        "°C"
        if st.session_state.unit == "celsius"
        else "°F"
    )

    # Current weather
    st.markdown("---")

    st.markdown(
        f"""
        <div class="weather-card">
            <h2>📍 {place['name']}, {place['country']}</h2>
            <h1 style="font-size:65px;">
                {icon} {current.get('temperature', '--')}{unit}
            </h1>
            <h3>{description}</h3>
            <p>Current Weather Conditions</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Metrics
    st.subheader("Weather Overview")

    col1, col2, col3, col4 = st.columns(4)

    metrics = [
        (
            col1,
            "Feels Like",
            current.get("apparent_temperature", "--"),
            unit
        ),
        (
            col2,
            "Humidity",
            current.get("relative_humidity_2m", "--"),
            "%"
        ),
        (
            col3,
            "Wind Speed",
            current.get("wind_speed_10m", "--"),
            " km/h"
        ),
        (
            col4,
            "Pressure",
            current.get("surface_pressure", "--"),
            " hPa"
        )
    ]

    for column, label, value, suffix in metrics:

        column.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">{label}</div>
                <div class="metric-value">{value}{suffix}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    # Hourly forecast
    st.markdown("---")
    st.subheader("🕒 Hourly Forecast")

    if isinstance(hourly, list) and hourly:

        hourly_df = pd.DataFrame(hourly)

        st.dataframe(
            hourly_df,
            use_container_width=True,
            hide_index=True
        )

        if "temperature" in hourly_df.columns:

            chart = px.line(
                hourly_df,
                x="time",
                y="temperature",
                title="Hourly Temperature",
                markers=True
            )

            chart.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )

            st.plotly_chart(
                chart,
                use_container_width=True
            )

    elif isinstance(hourly, dict):

        st.json(hourly)

    else:
        st.info("Hourly forecast is unavailable.")

    # Daily forecast
    st.markdown("---")
    st.subheader("📅 7-Day Forecast")

    if isinstance(daily, list) and daily:

        daily_df = pd.DataFrame(daily)

        st.dataframe(
            daily_df,
            use_container_width=True,
            hide_index=True
        )

        if "temperature_max" in daily_df.columns:

            chart = px.bar(
                daily_df,
                x="date",
                y="temperature_max",
                title="Daily Maximum Temperature"
            )

            chart.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )

            st.plotly_chart(
                chart,
                use_container_width=True
            )

    elif isinstance(daily, dict):

        st.json(daily)

    else:
        st.info("Daily forecast is unavailable.")

    # AI suggestions
    st.markdown("---")
    st.subheader("🤖 AI Weather Suggestions")

    suggestions = st.session_state.suggestions

    if isinstance(suggestions, dict):

        for heading, tip in suggestions.items():

            st.markdown(
                f"""
                <div class="tip-card">
                    <b>{heading}</b><br>
                    {tip}
                </div>
                """,
                unsafe_allow_html=True
            )

    elif suggestions:

        for tip in suggestions:

            st.markdown(
                f"""
                <div class="tip-card">
                    {tip}
                </div>
                """,
                unsafe_allow_html=True
            )

    else:
        st.info("No weather suggestions available.")

    # Add favorite
    if is_logged_in():

        st.markdown("---")

        if st.button(
            "⭐ Add City to Favorites",
            use_container_width=True
        ):

            try:

                db_request(
                    "favorites",
                    method="POST",
                    payload={
                        "user_id": st.session_state.user_id,
                        "city_name": place["name"],
                        "country": place["country"],
                        "latitude": place["latitude"],
                        "longitude": place["longitude"]
                    },
                    prefer="return=minimal"
                )

                st.success("City saved to favorites!")

            except Exception as exc:
                st.error(f"Could not save favorite: {exc}")


# ==========================================
# FAVORITES
# ==========================================

def show_favorites():

    st.title("⭐ My Favorite Cities")

    if not is_logged_in():

        st.warning("Please log in to access favorites.")
        return

    try:

        rows = db_request(
            "favorites",
            params={
                "select": "*",
                "user_id": f"eq.{st.session_state.user_id}",
                "order": "created_at.desc"
            }
        )

        if not rows:

            st.info("No favorite cities saved yet.")
            return

        for favorite in rows:

            city = favorite.get("city_name", "Unknown")
            country = favorite.get("country", "")
            favorite_id = favorite.get("id")

            col1, col2 = st.columns([4, 1])

            col1.markdown(
                f"### 📍 {city}, {country}"
            )

            if col2.button(
                "Remove",
                key=f"remove_{favorite_id}"
            ):

                try:

                    db_request(
                        "favorites",
                        method="DELETE",
                        params={
                            "id": f"eq.{favorite_id}",
                            "user_id": f"eq.{st.session_state.user_id}"
                        },
                        prefer="return=minimal"
                    )

                    st.success("Favorite removed.")
                    st.rerun()

                except Exception as exc:
                    st.error(f"Delete failed: {exc}")

    except Exception as exc:

        st.error(f"Unable to load favorites: {exc}")


# ==========================================
# SEARCH HISTORY
# ==========================================

def show_history():

    st.title("🕘 Search History")

    if not is_logged_in():

        st.warning("Please log in to view search history.")
        return

    try:

        rows = db_request(
            "search_history",
            params={
                "select": "*",
                "user_id": f"eq.{st.session_state.user_id}",
                "order": "created_at.desc",
                "limit": "50"
            }
        )

        if not rows:

            st.info("No search history available.")
            return

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True
        )

    except Exception as exc:
        st.error(f"Unable to load history: {exc}")


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("🌦️ WeatherWise AI")
st.sidebar.caption("Smart Weather Forecasting")

st.sidebar.markdown("---")

if is_logged_in():

    st.sidebar.success(
        f"Welcome, {st.session_state.email}"
    )

else:

    st.sidebar.info("Guest Mode")

page = st.sidebar.radio(
    "Navigation",
    [
        "Weather Dashboard",
        "Favorites",
        "Search History",
        "Account"
    ]
)

st.sidebar.markdown("---")

unit_choice = st.sidebar.selectbox(
    "Temperature Unit",
    [
        "Celsius (°C)",
        "Fahrenheit (°F)"
    ],
    index=(
        0
        if st.session_state.unit == "celsius"
        else 1
    )
)

new_unit = (
    "celsius"
    if unit_choice == "Celsius (°C)"
    else "fahrenheit"
)

if new_unit != st.session_state.unit:

    st.session_state.unit = new_unit
    st.session_state.weather_data = None
    st.rerun()

st.sidebar.markdown("---")

if is_logged_in():

    if st.sidebar.button(
        "Logout",
        use_container_width=True
    ):

        logout_user()

st.sidebar.caption("Powered by Open-Meteo")


# ==========================================
# PAGE ROUTING
# ==========================================

if page == "Weather Dashboard":

    show_dashboard()

elif page == "Favorites":

    show_favorites()

elif page == "Search History":

    show_history()

elif page == "Account":

    st.title("👤 Account")

    if is_logged_in():

        st.success("You are logged in.")

        st.write(
            f"Email: {st.session_state.email}"
        )

        if st.button("Logout"):
            logout_user()

    else:

        login_tab, register_tab = st.tabs(
            ["Login", "Register"]
        )

        with login_tab:
            login_user()

        with register_tab:
            register_user()


# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.caption(
    "🌦️ WeatherWise AI | Smart Weather Forecasting System"
)

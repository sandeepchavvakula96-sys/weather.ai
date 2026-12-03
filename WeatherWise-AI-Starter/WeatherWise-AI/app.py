
import streamlit as st

from config import Config
from supabase_client import auth_request, db_request
from weather_service import (
    search_city,
    get_weather,
    weather_description,
    weather_icon,
)
from ai_suggestions import generate_suggestions


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="WeatherWise AI",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

DEFAULTS = {
    "access_token": None,
    "refresh_token": None,
    "user_id": None,
    "email": None,
    "city": "Pune",
    "unit": "celsius",
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


def is_logged_in():
    return bool(
        st.session_state.get("access_token")
        and st.session_state.get("user_id")
    )


def show_message(message, message_type="info"):
    if message_type == "success":
        st.success(message)
    elif message_type == "error":
        st.error(message)
    else:
        st.info(message)


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

def register_user():
    with st.form("register_form"):
        st.subheader("Create your account")
        email = st.text_input("Email address")
        password = st.text_input("Password", type="password")
        confirm_password = st.text_input(
            "Confirm password", type="password"
        )
        submitted = st.form_submit_button(
            "Create Account",
            use_container_width=True,
        )

    if submitted:
        email = email.strip()

        if not email or "@" not in email:
            st.error("Please enter a valid email address.")
            return

        if len(password) < 8:
            st.error("Password must contain at least 8 characters.")
            return

        if password != confirm_password:
            st.error("Passwords do not match.")
            return

        try:
            result = auth_request(
                "signup",
                {"email": email, "password": password},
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

                st.success("Account created successfully!")
                st.rerun()
            else:
                st.success(
                    "Account created. Check your email to confirm "
                    "your account, then log in."
                )

        except Exception as exc:
            st.error(f"Registration failed: {exc}")


def login_user():
    with st.form("login_form"):
        st.subheader("Welcome back")
        email = st.text_input("Email address")
        password = st.text_input("Password", type="password")

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True,
        )

    if submitted:
        try:
            result = auth_request(
                "token?grant_type=password",
                {
                    "email": email.strip(),
                    "password": password,
                },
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
                access_token=token,
            )
        except Exception:
            pass

    for key, value in DEFAULTS.items():
        st.session_state[key] = value

    st.success("You have been logged out.")
    st.rerun()


# --------------------------------------------------
# WEATHER DISPLAY
# --------------------------------------------------

def display_weather(city, unit):
    try:
        with st.spinner(f"Getting weather for {city}..."):
            place = search_city(city)
            weather = get_weather(place, unit)

        current = weather["current"]
        daily = weather["daily"]
        hourly = weather["hourly"]

        current_code = current.get("weather_code", 0)

        description = weather_description(current_code)
        icon = weather_icon(
            current_code,
            current.get("is_day", 1),
        )

        suggestions = generate_suggestions(current, daily)

        # Save search history for logged-in users.
        if is_logged_in():
            try:
                db_request(
                    "search_history",
                    method="POST",
                    payload={
                        "user_id": st.session_state.user_id,
                        "city_name": place["name"],
                        "country": place["country"],
                    },
                    prefer="return=minimal",
                )
            except Exception:
                pass

        st.markdown("---")

        st.subheader(
            f"📍 {place['name']}, {place.get('country', '')}"
        )

        st.markdown(
            f"<h1 style='font-size:65px; margin-bottom:0;'>"
            f"{icon} {current.get('temperature', '--')}°"
            f"</h1>",
            unsafe_allow_html=True,
        )

        st.markdown(f"### {description}")

        temp_unit = "°C" if unit == "celsius" else "°F"

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Feels like",
            f"{current.get('apparent_temperature', '--')}{temp_unit}",
        )

        col2.metric(
            "Humidity",
            f"{current.get('relative_humidity_2m', '--')}%",
        )

        col3.metric(
            "Wind speed",
            f"{current.get('wind_speed_10m', '--')} km/h",
        )

        col4.metric(
            "Pressure",
            f"{current.get('surface_pressure', '--')} hPa",
        )

        # Hourly forecast
        st.markdown("---")
        st.subheader("🕒 Hourly Forecast")

        if isinstance(hourly, list) and hourly:
            st.dataframe(
                hourly,
                use_container_width=True,
                hide_index=True,
            )
        elif isinstance(hourly, dict):
            st.json(hourly)
        else:
            st.info("Hourly forecast data is unavailable.")

        # Seven-day forecast
        st.markdown("---")
        st.subheader("📅 7-Day Forecast")

        if isinstance(daily, list) and daily:
            st.dataframe(
                daily,
                use_container_width=True,
                hide_index=True,
            )
        elif isinstance(daily, dict):
            st.json(daily)
        else:
            st.info("Daily forecast data is unavailable.")

        # AI suggestions
        st.markdown("---")
        st.subheader("🤖 WeatherWise AI Suggestions")

        if suggestions:
            if isinstance(suggestions, dict):
                for heading, tip in suggestions.items():
                    st.info(f"**{heading}:** {tip}")
            else:
                for tip in suggestions:
                    st.info(str(tip))
        else:
            st.info("No suggestions available.")

        # Save to favorites
        if is_logged_in():
            st.markdown("---")
            st.subheader("⭐ Save this city")

            if st.button(
                f"Add {place['name']} to Favorites",
                use_container_width=True,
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
                            "longitude": place["longitude"],
                        },
                        prefer="return=minimal",
                    )
                    st.success("City added to favorites!")
                except Exception as exc:
                    st.error(f"Could not save favorite: {exc}")

    except Exception as exc:
        st.error(f"Could not load weather: {exc}")
        st.info(
            "Check your internet connection, city name, "
            "and Open-Meteo API response."
        )


# --------------------------------------------------
# FAVORITES
# --------------------------------------------------

def show_favorites():
    st.title("⭐ Favorite Cities")

    if not is_logged_in():
        st.warning("Please log in to manage your favorite cities.")
        return

    try:
        rows = db_request(
            "favorites",
            params={
                "select": "*",
                "user_id": f"eq.{st.session_state.user_id}",
                "order": "created_at.desc",
            },
        )

        if not rows:
            st.info("You haven't saved any favorite cities yet.")
            return

        for favorite in rows:
            city_name = favorite.get("city_name", "Unknown")
            country = favorite.get("country", "")
            favorite_id = favorite.get("id")

            col1, col2 = st.columns([4, 1])

            col1.write(f"📍 **{city_name}, {country}**")

            if col2.button(
                "Remove",
                key=f"delete_{favorite_id}",
            ):
                try:
                    db_request(
                        "favorites",
                        method="DELETE",
                        params={
                            "id": f"eq.{favorite_id}",
                            "user_id": f"eq.{st.session_state.user_id}",
                        },
                        prefer="return=minimal",
                    )
                    st.success(f"{city_name} removed.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not remove favorite: {exc}")

    except Exception as exc:
        st.error(f"Could not load favorites: {exc}")


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("🌦️ WeatherWise AI")
st.sidebar.caption("Smart Weather Forecasting")

st.sidebar.markdown("---")

if is_logged_in():
    st.sidebar.success(
        f"Logged in as {st.session_state.email}"
    )
else:
    st.sidebar.info("You are browsing as a guest.")

page = st.sidebar.radio(
    "Navigation",
    ["Weather Dashboard", "Favorites", "Account"],
)

st.sidebar.markdown("---")

unit_label = st.sidebar.selectbox(
    "Temperature Unit",
    ["Celsius (°C)", "Fahrenheit (°F)"],
)

st.session_state.unit = (
    "celsius"
    if unit_label == "Celsius (°C)"
    else "fahrenheit"
)


# --------------------------------------------------
# MAIN APPLICATION
# --------------------------------------------------

if page == "Weather Dashboard":

    st.title("🌤️ Weather Dashboard")
    st.write(
        "Explore current weather, forecasts, and intelligent "
        "weather recommendations."
    )

    with st.form("city_search_form"):
        city_input = st.text_input(
            "Search for a city",
            value=st.session_state.city,
            placeholder="Example: Chennai, London, Pune",
        )

        search_button = st.form_submit_button(
            "🔍 Search Weather",
            use_container_width=True,
        )

    if search_button:
        if city_input.strip():
            st.session_state.city = city_input.strip()
        else:
            st.warning("Please enter a city name.")

    display_weather(
        st.session_state.city,
        st.session_state.unit,
    )


elif page == "Favorites":
    show_favorites()


elif page == "Account":

    st.title("👤 Account")

    if is_logged_in():
        st.success("You are logged in.")
        st.write(f"**Email:** {st.session_state.email}")

        if st.button("Logout", use_container_width=True):
            logout_user()

    else:
        login_tab, register_tab = st.tabs(
            ["Login", "Register"]
        )

        with login_tab:
            login_user()

        with register_tab:
            register_user()


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.sidebar.markdown("---")
st.sidebar.caption("WeatherWise AI | Powered by Open-Meteo")

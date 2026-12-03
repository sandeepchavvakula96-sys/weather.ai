
import time
import streamlit as st

from supabase_client import (
    auth_request,
    db_request,
    refresh_session,
)

from weather_service import (
    search_city,
    get_weather,
    weather_description,
    weather_icon,
)

from ai_suggestions import generate_suggestions


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="WeatherWise AI",
    page_icon="🌦️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==================================================
# SESSION STATE
# ==================================================

DEFAULTS = {
    "access_token": None,
    "refresh_token": None,
    "user_id": None,
    "email": None,
    "expires_at": 0,
    "city": "Pune",
    "unit": "celsius",
    "auth_message": None,
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


def is_logged_in():
    return bool(
        st.session_state.get("access_token")
        and st.session_state.get("user_id")
    )


def clear_session():
    for key, value in DEFAULTS.items():
        st.session_state[key] = value


def save_session(result):
    """Save the Supabase authentication response."""

    user = result.get("user") or {}
    session = result.get("session") or result

    access_token = session.get("access_token")
    refresh_token = session.get("refresh_token")

    if not access_token or not user.get("id"):
        raise ValueError(
            "Supabase did not return a valid login session. "
            "Check your email confirmation settings."
        )

    st.session_state["access_token"] = access_token
    st.session_state["refresh_token"] = refresh_token
    st.session_state["user_id"] = user["id"]
    st.session_state["email"] = user.get("email", "")
    st.session_state["expires_at"] = (
        time.time() + int(session.get("expires_in", 3600)) - 60
    )


def restore_session():
    """Refresh an expired access token when possible."""

    if not st.session_state.get("refresh_token"):
        return

    if not is_logged_in():
        return

    if time.time() < st.session_state.get("expires_at", 0):
        return

    try:
        result = refresh_session(
            st.session_state["refresh_token"]
        )
        save_session(result)

    except Exception:
        clear_session()
        st.session_state["auth_message"] = (
            "Your session expired. Please log in again."
        )


restore_session()


def show_auth_message():
    message = st.session_state.get("auth_message")

    if message:
        st.info(message)
        st.session_state["auth_message"] = None


# ==================================================
# AUTHENTICATION
# ==================================================

def login_user():
    st.subheader("Welcome back")
    st.write("Sign in to your WeatherWise AI account.")

    with st.form("login_form"):
        email = st.text_input(
            "Email address",
            placeholder="you@example.com",
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True,
            type="primary",
        )

    if submitted:
        email = email.strip().lower()

        if not email or not password:
            st.error("Please enter your email and password.")
            return

        try:
            with st.spinner("Signing you in..."):
                result = auth_request(
                    "token?grant_type=password",
                    {
                        "email": email,
                        "password": password,
                    },
                )

                save_session(result)

            st.success("Login successful!")
            st.rerun()

        except Exception as exc:
            st.error(f"Login failed: {exc}")


def register_user():
    st.subheader("Create your account")
    st.write("Join WeatherWise AI and save your favorite cities.")

    with st.form("register_form"):
        email = st.text_input(
            "Email address",
            placeholder="you@example.com",
        )

        password = st.text_input(
            "Create password",
            type="password",
            placeholder="Minimum 8 characters",
        )

        confirm_password = st.text_input(
            "Confirm password",
            type="password",
            placeholder="Enter your password again",
        )

        submitted = st.form_submit_button(
            "Create Account",
            use_container_width=True,
            type="primary",
        )

    if submitted:
        email = email.strip().lower()

        if not email or "@" not in email:
            st.error("Enter a valid email address.")
            return

        if len(password) < 8:
            st.error("Password must contain at least 8 characters.")
            return

        if password != confirm_password:
            st.error("Passwords do not match.")
            return

        try:
            with st.spinner("Creating your account..."):
                result = auth_request(
                    "signup",
                    {
                        "email": email,
                        "password": password,
                    },
                )

            user = result.get("user") or {}
            session = result.get("session")

            if session and user.get("id"):
                save_session(result)
                st.success("Account created successfully!")
                st.rerun()

            else:
                st.success(
                    "Your account has been created. "
                    "Please check your email and confirm your "
                    "account before logging in."
                )

        except Exception as exc:
            st.error(f"Registration failed: {exc}")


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

    clear_session()

    st.session_state["auth_message"] = (
        "You have successfully logged out."
    )

    st.rerun()


# ==================================================
# WEATHER DISPLAY
# ==================================================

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

        suggestions = generate_suggestions(
            current,
            daily,
        )

        # Save search history for logged-in users.
        if is_logged_in():
            try:
                db_request(
                    "search_history",
                    method="POST",
                    payload={
                        "user_id": st.session_state.user_id,
                        "city_name": place["name"],
                        "country": place.get("country", ""),
                    },
                    prefer="return=minimal",
                )
            except Exception:
                pass

        st.markdown("---")

        st.subheader(
            f"📍 {place['name']}, "
            f"{place.get('country', '')}"
        )

        st.markdown(
            f"<h1 style='font-size:65px;margin-bottom:0;'>"
            f"{icon} {current.get('temperature', '--')}°"
            f"</h1>",
            unsafe_allow_html=True,
        )

        st.markdown(f"### {description}")

        temp_unit = (
            "°C" if unit == "celsius" else "°F"
        )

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

        # HOURLY FORECAST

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
            st.info("Hourly forecast is unavailable.")

        # DAILY FORECAST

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
            st.info("Daily forecast is unavailable.")

        # AI SUGGESTIONS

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
            st.info("No AI suggestions available.")

        # FAVORITES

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
                            "country": place.get("country", ""),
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


# ==================================================
# FAVORITES
# ==================================================

def show_favorites():

    st.title("⭐ Favorite Cities")

    if not is_logged_in():
        st.warning(
            "Please log in to manage your favorite cities."
        )
        st.info(
            "Open Login / Register in the sidebar "
            "to access your saved cities."
        )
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
            st.info(
                "You haven't saved any favorite cities yet."
            )
            return

        for favorite in rows:

            city_name = favorite.get(
                "city_name", "Unknown"
            )

            country = favorite.get("country", "")
            favorite_id = favorite.get("id")

            col1, col2 = st.columns([4, 1])

            col1.write(
                f"📍 **{city_name}, {country}**"
            )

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


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.title("🌦️ WeatherWise AI")
st.sidebar.caption("Smart Weather Forecasting")

st.sidebar.markdown("---")

if is_logged_in():

    st.sidebar.success("Logged in")

    st.sidebar.write(
        f"👤 {st.session_state.email}"
    )

    navigation = [
        "Weather Dashboard",
        "Favorites",
        "My Account",
    ]

else:

    st.sidebar.info("Guest Mode")

    st.sidebar.write(
        "You are browsing as a guest. "
        "Log in to save your favorite cities."
    )

    navigation = [
        "Weather Dashboard",
        "Favorites",
        "Login / Register",
    ]

page = st.sidebar.radio(
    "Navigation",
    navigation,
    key="main_navigation",
)

st.sidebar.markdown("---")

unit_label = st.sidebar.selectbox(
    "Temperature Unit",
    [
        "Celsius (°C)",
        "Fahrenheit (°F)",
    ],
    index=(
        0 if st.session_state.unit == "celsius" else 1
    ),
)

st.session_state.unit = (
    "celsius"
    if unit_label == "Celsius (°C)"
    else "fahrenheit"
)


# ==================================================
# MAIN APPLICATION
# ==================================================

show_auth_message()

if page == "Weather Dashboard":

    st.title("🌤️ Weather Dashboard")

    st.write(
        "Explore current weather, forecasts, "
        "and intelligent weather recommendations."
    )

    if not is_logged_in():
        st.caption(
            "Browsing as Guest | Log in to save your favorites."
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


elif page == "Login / Register":

    st.title("👤 Your Account")

    if is_logged_in():

        st.success(
            f"You are logged in as {st.session_state.email}"
        )

        if st.button(
            "Go to Weather Dashboard",
            use_container_width=True,
        ):
            st.session_state["main_navigation"] = (
                "Weather Dashboard"
            )
            st.rerun()

        if st.button(
            "Logout",
            use_container_width=True,
        ):
            logout_user()

    else:

        login_tab, register_tab = st.tabs(
            ["🔐 Login", "✨ Register"]
        )

        with login_tab:
            login_user()

        with register_tab:
            register_user()


elif page == "My Account":

    st.title("👤 My Account")

    st.success("You are successfully logged in!")

    st.write(
        f"**Email:** {st.session_state.email}"
    )

    st.write(
        f"**User ID:** {st.session_state.user_id}"
    )

    if st.button(
        "Logout",
        type="primary",
        use_container_width=True,
    ):
        logout_user()


# ==================================================
# FOOTER
# ==================================================

st.sidebar.markdown("---")

st.sidebar.caption(
    "WeatherWise AI | Powered by Open-Meteo"
)

# 🌦️ WeatherWise AI – Smart Weather Forecasting System

WeatherWise AI is an intelligent weather forecasting web application built using Python and Streamlit. It provides real-time weather information, hourly forecasts, 7-day weather forecasts, interactive charts, and AI-powered weather recommendations using Google Gemini AI.

The application helps users understand weather conditions and make better daily decisions.

## 🚀 Features

- **City Search:** Search weather information for different cities.
- **Current Weather:** View temperature and current weather conditions.
- **Hourly Forecast:** Explore upcoming hourly weather predictions.
- **7-Day Forecast:** View weather predictions for the next seven days.
- **Weather Analytics:** Interactive weather charts using Plotly.
- **AI Weather Assistant:** Generate intelligent weather suggestions using Google Gemini AI.
- **Smart Recommendations:** Receive suggestions about clothing, rain, travel, hydration and outdoor activities.
- **User Authentication:** Register and log in using Supabase Authentication.
- **Favorites:** Save favorite cities.
- **Search History:** View previously searched cities.
- **Responsive Interface:** Modern dark purple and blue gradient design.

## 🧠 AI Integration

WeatherWise AI integrates **Google Gemini AI** to generate natural-language weather recommendations.

Gemini analyzes weather information and provides:
- Weather summaries.
- Clothing recommendations.
- Rain and umbrella suggestions.
- Travel recommendations.
- Outdoor activity suggestions.
- Weather-related safety tips.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Frontend and web application |
| Google Gemini AI | AI-powered weather recommendations |
| Open-Meteo API | Weather and forecast data |
| Supabase | Authentication and database |
| PostgreSQL | Database management |
| Pandas | Data processing |
| Plotly | Interactive charts |
| Requests | API communication |

## 📂 Project Structure

```text
WeatherWise-AI/
│
├── streamlit_app.py
├── app.py
├── config.py
├── supabase_client.py
├── weather_service.py
├── ai_suggestions.py
├── gemini_service.py
├── requirements.txt
├── README.md
├── .gitignore
│
└── database/
    └── schema.sql
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/sandeepchavvakula96-sys/weather.ai.git
```

### 2. Open the Project Folder

```bash
cd weather.ai/WeatherWise-AI-Starter/WeatherWise-AI
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure API Keys

Create Streamlit secrets or configure the required environment variables.

For Streamlit Cloud, open:

**App Settings → Secrets**

Add:

```toml
SUPABASE_URL = "YOUR_SUPABASE_PROJECT_URL"
SUPABASE_ANON_KEY = "YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY"
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
SECRET_KEY = "YOUR_RANDOM_SECRET_KEY"
```

Never upload API keys or private credentials to GitHub.

### 6. Configure Supabase

1. Create a project in Supabase.
2. Open the SQL Editor.
3. Execute the SQL commands from `database/schema.sql`.
4. Copy your project URL and publishable/anon key.
5. Add them to Streamlit Secrets.

### 7. Run the Application

```bash
streamlit run streamlit_app.py
```

The application will open in your browser.

## 🌐 APIs Used

### Open-Meteo API

Used to retrieve:
- Current weather information.
- Temperature.
- Humidity.
- Wind speed.
- Hourly forecasts.
- Daily forecasts.

Website: https://open-meteo.com/

### Google Gemini AI

Used to generate intelligent weather explanations and recommendations.

Website: https://aistudio.google.com/

### Supabase

Used for authentication and storing user-related information.

Website: https://supabase.com/

## ☁️ Deployment

The application can be deployed using **Streamlit Community Cloud**.

1. Push the project to GitHub.
2. Open https://share.streamlit.io/
3. Connect your GitHub repository.
4. Select the `main` branch.
5. Set the main file path to:

```text
WeatherWise-AI-Starter/WeatherWise-AI/streamlit_app.py
```

6. Select Python 3.11.
7. Add the required secrets.
8. Deploy the application.

## 🔐 Security

- API keys are stored using Streamlit Secrets.
- Supabase Row Level Security protects user data.
- Private credentials should never be committed to GitHub.
- Authentication is handled through Supabase.

## 🎯 Project Objective

The main objective of WeatherWise AI is to combine weather forecasting, data visualization and artificial intelligence to create a smart weather information system that helps users make informed daily decisions.

## 🔮 Future Enhancements

- Conversational AI weather chatbot.
- Severe weather notifications.
- Location-based weather detection.
- Weather-based travel planning.
- Advanced weather analytics.
- Personalized weather recommendations.

## 👨‍💻 Developer

**Project Name:** WeatherWise AI – Smart Weather Forecasting System

**Domain:** Artificial Intelligence and Weather Forecasting

**Technologies:** Python, Streamlit, Gemini AI, Supabase and Open-Meteo API.

---

⭐ If you find this project useful, consider giving the repository a star!

**WeatherWise AI – Smarter Weather, Better Decisions.**

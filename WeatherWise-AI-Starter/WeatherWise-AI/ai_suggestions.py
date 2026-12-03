def generate_suggestions(current, daily):
    """Rule-based weather assistant. Suggestions are informational, not guarantees."""
    temp = current.get("temperature_2m", 20)
    feels = current.get("apparent_temperature", temp)
    humidity = current.get("relative_humidity_2m", 50)
    wind = current.get("wind_speed_10m", 0)
    rain_chance = (daily.get("precipitation_probability_max") or [0])[0] or 0
    uv_values = daily.get("uv_index_max") or [0]
    uv = uv_values[0] or 0

    tips = []
    if rain_chance >= 50:
        tips.append({"icon": "☔", "title": "Carry an umbrella", "text": f"Rain probability may reach {rain_chance}% today."})
    elif rain_chance >= 25:
        tips.append({"icon": "🌦️", "title": "Keep rain protection handy", "text": "There is some chance of rain today."})
    else:
        tips.append({"icon": "🌤️", "title": "Outdoor plans", "text": "The forecast currently shows a relatively low chance of rain."})

    if feels >= 32:
        tips.append({"icon": "💧", "title": "Stay hydrated", "text": "It may feel hot. Drink water regularly and take breaks in the shade."})
    elif feels <= 12:
        tips.append({"icon": "🧥", "title": "Dress warmly", "text": "A light jacket or warm layer may be useful."})
    else:
        tips.append({"icon": "👕", "title": "Comfortable clothing", "text": "Choose clothing suitable for the current feels-like temperature."})

    if uv >= 6:
        tips.append({"icon": "🧴", "title": "Sun protection", "text": f"The forecast UV index is {uv}. Consider shade, a hat and sunscreen."})
    if wind >= 30:
        tips.append({"icon": "💨", "title": "Windy conditions", "text": f"Wind speed is around {wind} km/h. Secure loose outdoor items."})
    if humidity >= 75:
        tips.append({"icon": "🌫️", "title": "High humidity", "text": f"Humidity is {humidity}%. Choose breathable clothing and take breaks if needed."})

    return tips[:5]

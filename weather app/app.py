"""
Weather Web App — Flask + Open-Meteo API
Uses geocoding to resolve city names to coordinates,
then fetches current weather from Open-Meteo.
"""

from flask import Flask, render_template, request
import requests

app = Flask(__name__)


WMO_CODES = {
    0:  ("Clear sky",            "☀️"),
    1:  ("Mainly clear",         "🌤️"),
    2:  ("Partly cloudy",        "⛅"),
    3:  ("Overcast",             "☁️"),
    45: ("Fog",                  "🌫️"),
    48: ("Depositing rime fog",  "🌫️"),
    51: ("Light drizzle",        "🌦️"),
    53: ("Moderate drizzle",     "🌦️"),
    55: ("Dense drizzle",        "🌧️"),
    56: ("Light freezing drizzle","🌧️"),
    57: ("Dense freezing drizzle","🌧️"),
    61: ("Slight rain",          "🌦️"),
    63: ("Moderate rain",        "🌧️"),
    65: ("Heavy rain",           "🌧️"),
    66: ("Light freezing rain",  "🌧️"),
    67: ("Heavy freezing rain",  "🌧️"),
    71: ("Slight snowfall",      "🌨️"),
    73: ("Moderate snowfall",    "🌨️"),
    75: ("Heavy snowfall",       "❄️"),
    77: ("Snow grains",          "❄️"),
    80: ("Slight rain showers",  "🌦️"),
    81: ("Moderate rain showers","🌧️"),
    82: ("Violent rain showers", "⛈️"),
    85: ("Slight snow showers",  "🌨️"),
    86: ("Heavy snow showers",   "❄️"),
    95: ("Thunderstorm",         "⛈️"),
    96: ("Thunderstorm with slight hail", "⛈️"),
    99: ("Thunderstorm with heavy hail",  "⛈️"),
}


def geocode_city(city_name: str):
    """Resolve a city name to (latitude, longitude, display_name) using Open-Meteo Geocoding."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city_name, "count": 1, "language": "en", "format": "json"}
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    if "results" not in data or len(data["results"]) == 0:
        return None

    loc = data["results"][0]
    display = f"{loc['name']}, {loc.get('admin1', '')}, {loc['country']}".replace(", ,", ",")
    return loc["latitude"], loc["longitude"], display


def fetch_weather(lat: float, lon: float):
    """Fetch current weather from Open-Meteo forecast API."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "hourly": "temperature_2m",
        "timezone": "auto",
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()


@app.route("/", methods=["GET", "POST"])
def index():
    weather = None
    error = None
    city_query = ""

    if request.method == "POST":
        city_query = request.form.get("city", "").strip()

        if not city_query:
            error = "Please enter a city name."
        else:
            try:
                location = geocode_city(city_query)
                if location is None:
                    error = f'Could not find a city named "{city_query}". Please check the spelling and try again.'
                else:
                    lat, lon, display_name = location
                    data = fetch_weather(lat, lon)
                    current = data["current"]
                    units = data["current_units"]
                    code = current["weather_code"]
                    description, icon = WMO_CODES.get(code, ("Unknown", "❓"))

                    weather = {
                        "city": display_name,
                        "temperature": f"{current['temperature_2m']} {units['temperature_2m']}",
                        "humidity": f"{current['relative_humidity_2m']} {units['relative_humidity_2m']}",
                        "wind_speed": f"{current['wind_speed_10m']} {units['wind_speed_10m']}",
                        "condition": description,
                        "icon": icon,
                        "time": current["time"].replace("T", " "),
                    }
            except requests.exceptions.ConnectionError:
                error = "Unable to connect to the weather service. Please check your internet connection."
            except requests.exceptions.Timeout:
                error = "The weather service is taking too long to respond. Please try again later."
            except Exception as e:
                error = f"An unexpected error occurred: {e}"

    return render_template("index.html", weather=weather, error=error, city=city_query)


if __name__ == "__main__":
    app.run(debug=True, port=5000)

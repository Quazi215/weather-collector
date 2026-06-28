import requests
import sqlite3
import pandas as pd
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

API_KEY = os.getenv("WEATHER_API_KEY")
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"


def create_database():
    """Create the SQLite database and weather table."""
    conn = sqlite3.connect("weather.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS weather (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            country TEXT NOT NULL,
            temperature REAL NOT NULL,
            feels_like REAL NOT NULL,
            humidity INTEGER NOT NULL,
            description TEXT NOT NULL,
            wind_speed REAL NOT NULL,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def fetch_weather(city):
    """Fetch current weather data for a city from OpenWeatherMap API."""
    params = {
        "q": city,
        "appid": API_KEY,
        "units": "metric"
    }

    response = requests.get(BASE_URL, params=params)

    if response.status_code == 200:
        data = response.json()
        weather_info = {
            "city": data["name"],
            "country": data["sys"]["country"],
            "temperature": data["main"]["temp"],
            "feels_like": data["main"]["feels_like"],
            "humidity": data["main"]["humidity"],
            "description": data["weather"][0]["description"],
            "wind_speed": data["wind"]["speed"]
        }
        return weather_info
    elif response.status_code == 401:
        print(f"Error: Invalid API key. Check your .env file.")
        return None
    elif response.status_code == 404:
        print(f"Error: City '{city}' not found.")
        return None
    else:
        print(f"Error: Request failed with status code {response.status_code}")
        return None


def save_weather(weather_info):
    """Save weather data to the SQLite database."""
    conn = sqlite3.connect("weather.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO weather (city, country, temperature, feels_like, humidity, description, wind_speed)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        weather_info["city"],
        weather_info["country"],
        weather_info["temperature"],
        weather_info["feels_like"],
        weather_info["humidity"],
        weather_info["description"],
        weather_info["wind_speed"]
    ))
    conn.commit()
    conn.close()

def fetch_and_store(city):
    weather_info = fetch_weather(city)
    if weather_info:
        save_weather(weather_info)
        print(f"Saved weather for {weather_info['city']}: {weather_info['temperature']}C, {weather_info['description']}")
        
    return weather_info

def analyze_data():
    connection = sqlite3.connect('weather.db')
    df = pd.read_sql_query("SELECT * FROM weather", connection)
    connection.close()
    
    if df.empty:
        print("No data in database yet. Run the collector first!")
        return
    
    print("\n" + "=" * 50)
    print(" " * 14 + "WEATHER DATA ANALYSIS")
    print("=" * 50)

    print(df[['city', 'country', 'temperature', 'humidity', 'description']].to_string(index=False))
    
    hottest = df.loc[df['temperature'].idxmax()]
    coldest = df.loc[df['temperature'].idxmin()]
    avg_temp = df['temperature'].mean()
    avg_humidity = df['humidity'].mean()
    
    print('-' * 50)
    print(f"Hottest temperature is in {hottest['city']}: {hottest['temperature']}")
    print(f"Coldest temperature is in {coldest['city']}: {coldest['temperature']}")
    print(f"Average temperature is: {avg_temp:.1f}C")
    print(f"Average humidity is: {avg_humidity:.1f}%")
    
    print("\n--- Cities Ranked by Temperature ---")
    ranked = df.sort_values("temperature", ascending=False)
    print(ranked[["city", "temperature", "humidity"]].to_string(index=False))

    print("\n--- Summary Statistics ---")
    print(df[["temperature", "feels_like", "humidity", "wind_speed"]].describe().to_string())


def compare_city(city):
    city_weather_info = fetch_weather(city)
    
    conn = sqlite3.connect('weather.db')
    df = pd.read_sql_query("SELECT * FROM weather", conn)
    conn.close()
    
    #THINGS I LEARNED DOING THIS BY MYSELF
    # I didn't need to put this into a dataframe. 
    # Since it was already in a dictionary I could have pulled the values and compared it to the statistics table. 
    # Below I'll do an example to show what I'm talking about
    city_df = pd.DataFrame([city_weather_info])
    city_statistics = city_df[['temperature', 'feels_like', 'humidity', 'wind_speed']].describe()
    
    avg_statistics = df[['temperature', 'feels_like', 'humidity', 'wind_speed']].describe()

    compared_statistic = city_statistics.compare(avg_statistics)
    print(compared_statistic)
    
    #Example
    avg_temp = avg_statistics.at['mean', 'temperature']
    #can also grab avg_temp without creating a statistics dataframe
    #that would be like this
    #df['temperature'].mean()
    temp_diff = city_weather_info['temperature'] - avg_temp
    print(f"Temperature difference is: {temp_diff:.5f}")

if __name__ == '__main__':
    create_database()
    
    cities = ["London", "Tokyo", "New York", "Sydney", "Cairo"]
    print("Fetching weather data...")
    for city in cities:
        fetch_and_store(city)
        
    compare_city('London')
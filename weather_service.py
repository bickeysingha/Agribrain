import requests
from typing import Optional, Dict
import os
from dotenv import load_dotenv

load_dotenv()

class WeatherService:
    """Fetches weather data from OpenWeatherMap API"""
    
    def __init__(self):
        self.api_key = os.getenv('OPENWEATHER_API_KEY', '')
        if not self.api_key:
            raise ValueError("OpenWeather API key not found. Add OPENWEATHER_API_KEY to .env file")
        self.base_url = "http://api.openweathermap.org/data/2.5/weather"

    def get_weather(self, location: str) -> Optional[Dict]:
        """
        Fetch current weather for a location
        Returns: dict with temp_c, humidity, description, or None if error
        """
        try:
            params = {
                'q': location,
                'appid': self.api_key,
                'units': 'metric'  # Get temperature in Celsius
            }
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            return {
                'temp_c': data['main']['temp'],
                'humidity': data['main']['humidity'],
                'description': data['weather'][0]['description'],
                'wind_speed': data['wind']['speed'],
                'clouds': data['clouds']['all']
            }
        except Exception as e:
            print(f"Error fetching weather: {e}")
            return None
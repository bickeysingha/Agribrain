🌾 AgriBrain – Smart Farming Web Dashboard

Real-time Arduino sensor monitoring + AI-powered agricultural recommendations

AgriBrain is an intelligent Farming Assistant that uses live Arduino sensor data, weather API data, and an AI recommendation engine to help farmers make smart decisions about irrigation, fertilizing, and crop care.

This dashboard is built using Streamlit, Plotly, Arduino, and an AI backend agent.

🚀 Features
🔌 1. Live Arduino Sensor Integration

Auto-detect or manually select the connected COM port

Real-time background serial reader

Auto-refresh every second (server or JS-based reload)

Captures:

Soil Moisture (%)

Temperature (°C)

AQI / Nitrogen (ppm)

📡 2. Weather API Integration

Fetches real-time weather based on user location:

Outside temperature

Humidity

Wind speed

Weather description

🧠 3. AI-Powered Agricultural Recommendations

Uses your custom AgriBrainAgent

Auto-generates recommendations whenever new sensor data arrives

Smart fallback logic if AI agent is unavailable:

Moisture analysis (irrigation advice)

Temperature warnings

Nitrogen nutrient recommendations

📊 4. Interactive Dashboard

Real-time sensor table

Radar/Spider visualization

Auto-updating line graphs (history of last 300 readings)

7-Day simulated historical trend charts

📱 5. WhatsApp Notification

Sends AI recommendations directly via WhatsApp (Twilio)

Auto detection of Twilio configuration

Optional dry-run mode

🛠️ Tech Stack
Component	Technology
Frontend	Streamlit UI
Charts	Plotly
Hardware	Arduino (Serial over USB)
AI Engine	Custom AgriBrainAgent
Weather API	OpenWeather API wrapper
Messaging	WhatsApp via Twilio
Backend helper modules	agri_brain_agent.py, weather_service.py, arduino_sensor.py

# agri_brain_frontend.py
import requests
from PIL import Image
from io import BytesIO
import os
from dotenv import load_dotenv

import streamlit as st
import plotly.graph_objects as go
from agri_brain_agent import AgriBrainAgent
from arduino_sensor import ArduinoSensor
from weather_service import WeatherService
from whatsapp_service import send_whatsapp_message, is_configured as whatsapp_configured
import pandas as pd
import time
import streamlit.components.v1 as components
from serial.tools import list_ports

load_dotenv()
# ---------------------
# PAGE CONFIGURATION
# ---------------------
st.set_page_config(page_title="🌾 AgriBrain Web Dashboard", layout="wide")

# Initialize Arduino connection and port selection in session state
if 'available_ports' not in st.session_state:
    try:
        st.session_state.available_ports = ArduinoSensor.list_ports()
    except Exception:
        st.session_state.available_ports = []

if 'selected_port' not in st.session_state:
    # default to Auto-detect option
    st.session_state.selected_port = 'Auto-detect'

# Initialize services in session state
if 'arduino_sensor' not in st.session_state:
    st.session_state.arduino_sensor = None
    st.session_state.sensor_connected = False
    st.session_state.tried_auto_connect = False
    st.session_state.refresh_interval = 1  # Default refresh interval in seconds (auto-update every 1s)
    st.session_state.auto_refresh = True

if 'last_refresh' not in st.session_state:
    st.session_state.last_refresh = time.time()

# History for realtime graph (list of dicts with ts, moisture, temperature, nitrogen)
if 'history' not in st.session_state:
    st.session_state.history = []
    st.session_state.max_history = 300  # keep last 300 samples

if 'weather_service' not in st.session_state:
    try:
        st.session_state.weather_service = WeatherService()
        st.session_state.weather_enabled = True
    except Exception as e:
        st.session_state.weather_enabled = False
        st.sidebar.error(f"❌ Weather API not configured: {e}")

st.sidebar.header("🔌 Arduino Connection")

# Auto-refresh section
with st.sidebar:
    auto_refresh_container = st.container()
    
    # Auto-refresh interval selector
    st.session_state.refresh_interval = st.slider(
        "Auto-refresh interval (seconds)",
        min_value=1,
        max_value=60,
        value=st.session_state.refresh_interval,
        step=1,
        key="refresh_slider"
    )

    # Optional client-side JS autorefresh (more reliable than server-side rerun)
    if 'use_js_refresh' not in st.session_state:
        # enable JS refresh by default so the app updates every second automatically
        st.session_state.use_js_refresh = True
    st.session_state.use_js_refresh = st.checkbox('Use JS auto-refresh (reload page every interval)', value=st.session_state.use_js_refresh)

    if st.button("Stop" if st.session_state.get('auto_refresh', True) else "Start", key="refresh_toggle"):
        st.session_state.auto_refresh = not st.session_state.get('auto_refresh', True)

    # Refresh logic
    if st.session_state.get('auto_refresh', True):
        current_time = time.time()
        if current_time - st.session_state.last_refresh >= st.session_state.refresh_interval:
            st.session_state.last_refresh = current_time
            st.rerun()

        # If user enabled JS refresh, inject a small script to reload the page every interval seconds.
        try:
            if st.session_state.use_js_refresh:
                # pass interval value into JS; ensure integer milliseconds
                ms = int(max(1, st.session_state.refresh_interval) * 1000)
                components.html(f"<script>setInterval(()=>{{window.location.reload();}}, {ms});</script>", height=0)
        except Exception:
            pass

        # Show countdown
        time_left = max(0.0, st.session_state.refresh_interval - (time.time() - st.session_state.last_refresh))
        auto_refresh_container.text(f"Next refresh in: {time_left:.1f}s")
    else:
        auto_refresh_container.text("Auto-refresh paused")

# Port selector (Auto-detect or explicit port)
port_options = ['Auto-detect'] + st.session_state.available_ports
st.session_state.selected_port = st.sidebar.selectbox('Serial port', port_options, index=0)

if st.sidebar.button('Connect'):
    # Attempt to (re)connect using the selected port
    try:
        # Disconnect existing connection if any
        if st.session_state.arduino_sensor:
            try:
                st.session_state.arduino_sensor.close()
            except:
                pass
            st.session_state.arduino_sensor = None
            
        port = None if st.session_state.selected_port == 'Auto-detect' else st.session_state.selected_port.split(' ')[0]
        with st.sidebar.status(f"Connecting to {'auto-detected port' if port is None else port}..."):
            st.session_state.arduino_sensor = ArduinoSensor(port=port)
            st.session_state.sensor_connected = True
            # Start background reader immediately after connect
            try:
                st.session_state.arduino_sensor.start_background_reader(interval=1.0)
                st.session_state.live_reader_started = True
            except Exception:
                st.session_state.live_reader_started = False

            st.sidebar.success(f"✅ Connected to {st.session_state.arduino_sensor.port}")
    except Exception as e:
        st.session_state.sensor_connected = False
        st.sidebar.error(f"❌ Failed to connect to Arduino: {e}")
        # Show available ports in error message
        try:
            ports = [f"  - {p.device} ({p.description})" for p in list_ports.comports()]
            if ports:
                st.sidebar.info("Available ports:\n" + "\n".join(ports))
            else:
                st.sidebar.warning("No COM ports found. Is the Arduino connected via USB?")
        except Exception as port_err:
            st.sidebar.warning("Could not enumerate COM ports")

if st.sidebar.button('Disconnect'):
    try:
        if st.session_state.arduino_sensor:
            st.session_state.arduino_sensor.close()
        st.session_state.arduino_sensor = None
        st.session_state.sensor_connected = False
        st.sidebar.info('Disconnected')
    except Exception as e:
        st.sidebar.error(f"Error disconnecting: {e}")

# Auto-connect once on initial load if the user didn't explicitly connect
if not st.session_state.sensor_connected and not st.session_state.tried_auto_connect:
    try:
        # If user selected explicit port, use that; otherwise, try the first available port
        if st.session_state.selected_port != 'Auto-detect':
            port = st.session_state.selected_port.split(' ')[0]
        else:
            port = None
            if st.session_state.available_ports:
                # pick first detected port device name (e.g., 'COM13 (...') -> 'COM13'
                port = st.session_state.available_ports[0].split(' ')[0]

        if port is not None:
            st.session_state.arduino_sensor = ArduinoSensor(port=port)
            st.session_state.sensor_connected = True
            # start background reader for auto-connection
            try:
                st.session_state.arduino_sensor.start_background_reader(interval=1.0)
                st.session_state.live_reader_started = True
            except Exception:
                st.session_state.live_reader_started = False

            st.sidebar.success(f"Auto-connected to {st.session_state.arduino_sensor.port}")
    except Exception as e:
        # don't spam UI on failure; just mark that we've tried
        st.session_state.sensor_connected = False
    finally:
        st.session_state.tried_auto_connect = True

st.title("🌾 AgriBrain - Smart Farming Advisor")
st.markdown("""
An intelligent agricultural assistant that provides actionable recommendations 
by analyzing soil and weather data.
""")

# ---------------------
# SIDEBAR INPUT
# ---------------------
st.sidebar.header("🌱 Input Farm Details")

location = st.sidebar.text_input("Farm Location", "kolkata, West Bengal")
if st.session_state.weather_enabled:
    weather_data = st.session_state.weather_service.get_weather(location)
    if weather_data:
        st.sidebar.success("🌤️ Weather data loaded!")
        st.sidebar.metric("Outside Temperature", f"{weather_data['temp_c']:.1f}°C")
        st.sidebar.metric("Humidity", f"{weather_data['humidity']}%")
        st.sidebar.text(f"Conditions: {weather_data['description']}")
        st.sidebar.text(f"Wind: {weather_data['wind_speed']} m/s")
    else:
        st.sidebar.warning("⚠️ Couldn't fetch weather data")


# Auto-fill crop and soil type based on location
def get_crop_soil_by_location(loc):
    loc = loc.lower()
    if "kolkata" in loc:
        return "Paddy Rice", "Clay Loam"
    if "pune" in loc:
        return "Cotton", "Black Soil"
    if "ramgarh" in loc:
        return "Wheat", "Sandy Loam"
    # Add more mappings as needed
    return "Paddy Rice", "Clay Loam"  # default

crop, soil = get_crop_soil_by_location(location)
st.sidebar.markdown(f"**Crop Type:** {crop}")
st.sidebar.markdown(f"**Soil Type:** {soil}")

# WhatsApp settings
if 'whatsapp_to' not in st.session_state:
    st.session_state.whatsapp_to = ''
st.session_state.whatsapp_to = st.sidebar.text_input("WhatsApp recipient number (E.164, e.g. +9198xxxx)", st.session_state.whatsapp_to)
send_whatsapp_checkbox = st.sidebar.checkbox("Send AI suggestion to WhatsApp",
                                           value=False,
                                           help="If checked, the generated AI suggestion will be sent to the number above via Twilio WhatsApp")

st.sidebar.header("🌡️ Sensor Data")

if st.session_state.sensor_connected:
    # Start background reader with shorter interval for more frequent updates
    if not st.session_state.get('live_reader_started', False):
        try:
            st.session_state.arduino_sensor.start_background_reader(interval=0.5)  # Faster updates
            st.session_state.live_reader_started = True
            st.sidebar.info("Live sensor reader started")
        except Exception as e:
            st.sidebar.warning(f"Could not start live reader: {e}")

    # Update Data button
    if st.sidebar.button("Update Data"):  # Renamed from "Force Refresh"
        st.rerun()

    # Start background reader once to continuously cache latest readings
    if not st.session_state.get('live_reader_started', False):
        try:
            st.session_state.arduino_sensor.start_background_reader(interval=1.0)
            st.session_state.live_reader_started = True
            st.sidebar.info("Live sensor reader started")
        except Exception as e:
            st.sidebar.warning(f"Could not start live reader: {e}")

    # On every rerun, prefer the latest cached reading from the background reader
    try:
        latest = st.session_state.arduino_sensor.get_latest()
        if latest:
            # Prefer parsed 'moisture','temperature','nitrogen' keys
            if 'moisture' in latest:
                st.session_state.current_moisture = latest.get('moisture')
                # Record sensor update time when we get valid data
                st.session_state.last_sensor_ts = time.time()
            elif 'moisture_raw' in latest:
                # store raw value if provided (caller can map later)
                st.session_state.current_moisture_raw = latest.get('moisture_raw')
                # Record sensor update time when we get valid data
                st.session_state.last_sensor_ts = time.time()

            if 'temperature' in latest:
                st.session_state.current_temperature = latest.get('temperature')
                st.session_state.last_sensor_ts = time.time()

            if 'nitrogen' in latest:
                st.session_state.current_nitrogen = latest.get('nitrogen')
                st.session_state.last_sensor_ts = time.time()

            # Force AI to generate on any valid data
            try:
                if getattr(st.session_state, 'current_moisture', None) is not None or \
                   getattr(st.session_state, 'current_temperature', None) is not None or \
                   getattr(st.session_state, 'current_nitrogen', None) is not None:
                    generate_btn = True
            except Exception:
                pass
    except Exception:
        # keep UI resilient
        pass

    # Auto-generate AI suggestion when new sensor data arrives (default to True)
    if 'auto_ai' not in st.session_state:
        st.session_state.auto_ai = True  # Default to True
    st.session_state.auto_ai = st.sidebar.checkbox("Auto-generate AI suggestion on new data", value=st.session_state.auto_ai, help="If checked, the dashboard will automatically generate a recommendation whenever new sensor data arrives.")

    # Determine whether we should auto-generate now
    try:
        last_sensor = st.session_state.get('last_sensor_ts', None)
        last_ai = st.session_state.get('last_ai_ts', 0)
        generate_now = False
        if st.session_state.auto_ai and last_sensor and last_sensor > last_ai:
            # Only generate if sensor updated since last AI run
            generate_now = True
            st.session_state.last_ai_ts = last_sensor
    except Exception:
        generate_now = False

    # Append to history for realtime plotting if we have numeric readings
    try:
        ts = time.time()
        m = getattr(st.session_state, 'current_moisture', None)
        tval = getattr(st.session_state, 'current_temperature', None)
        n = getattr(st.session_state, 'current_nitrogen', None)
        if any(x is not None for x in (m, tval, n)):
            entry = {'ts': ts}
            if m is not None:
                entry['moisture'] = float(m)
            if tval is not None:
                entry['temperature'] = float(tval)
            if n is not None:
                entry['nitrogen'] = float(n)
            st.session_state.history.append(entry)
            # trim
            if len(st.session_state.history) > st.session_state.max_history:
                st.session_state.history = st.session_state.history[-st.session_state.max_history:]
            # record last update time
            st.session_state.last_sensor_ts = ts
    except Exception:
        pass

    # Display current sensor values
    st.sidebar.metric("Soil Moisture (%)", 
                     value=(getattr(st.session_state, 'current_moisture', None) if getattr(st.session_state, 'current_moisture', None) is not None else (getattr(st.session_state, 'current_moisture_raw', None) or 'No data')))
    st.sidebar.metric("Temperature (°C)", 
                     value=(getattr(st.session_state, 'current_temperature', None) if getattr(st.session_state, 'current_temperature', None) is not None else 'No data'))
    st.sidebar.metric("Current AQI", 
                     value=(getattr(st.session_state, 'current_nitrogen', None) if getattr(st.session_state, 'current_nitrogen', None) is not None else 'No data'))

    generate_btn = st.sidebar.button("🔍 Generate AI Recommendation")

    # Show last sensor update time
    try:
        last_ts = st.session_state.get('last_sensor_ts', None)
        if last_ts:
            age = time.time() - last_ts
            st.sidebar.markdown(f"**Last sensor update:** {age:.1f}s ago")
        else:
            st.sidebar.markdown("**Last sensor update:** No data yet")
    except Exception:
        pass

    # Temporary debug panel (toggleable)
    try:
        if 'show_debug' not in st.session_state:
            st.session_state.show_debug = True
        st.session_state.show_debug = st.sidebar.checkbox('Show debug info', value=st.session_state.show_debug)

        if st.session_state.show_debug:
            st.sidebar.markdown("---")
            st.sidebar.markdown("**Debug info (temporary)**")
            st.sidebar.text(f"live_reader_started: {st.session_state.get('live_reader_started', False)}")
            st.sidebar.text(f"last_sensor_ts: {st.session_state.get('last_sensor_ts', None)}")
            st.sidebar.text(f"last_ai_ts: {st.session_state.get('last_ai_ts', None)}")
            st.sidebar.text(f"agent_init_error: {st.session_state.get('agent_init_error', '')}")
            st.sidebar.text(f"current_moisture: {st.session_state.get('current_moisture', None)}")
            st.sidebar.text(f"current_temperature: {st.session_state.get('current_temperature', None)}")
            st.sidebar.text(f"current_nitrogen: {st.session_state.get('current_nitrogen', None)}")
            st.sidebar.text(f"history_length: {len(st.session_state.get('history', []))}")
            # Show raw serial data
            try:
                raw = st.session_state.arduino_sensor.get_raw_data()
                if raw:
                    st.sidebar.text("Last raw serial data:")
                    st.sidebar.code(str(raw))
            except Exception:
                pass
    except Exception:
        pass
else:
    st.sidebar.error("❌ Arduino not connected. Please check the connection and restart the application.")
    generate_btn = st.sidebar.button("🔍 Generate AI Recommendation", disabled=True)

# ---------------------
# MAIN PAGE VISUALS
# ---------------------
col1, col2 = st.columns(2)

with col1:
    st.subheader("🌦️ Current Sensor Overview")

    current_moisture = getattr(st.session_state, 'current_moisture', 0)
    current_temperature = getattr(st.session_state, 'current_temperature', 0)
    current_nitrogen = getattr(st.session_state, 'current_nitrogen', 0)

    df = pd.DataFrame({
        "Parameter": ["Soil Moisture (%)", "Temperature (°C)", "Nitrogen (ppm)"],
        "Value": [current_moisture, current_temperature, current_nitrogen]
    })

    st.dataframe(df, use_container_width=True)

    # Plot a radar/spider chart for visualization
    fig = go.Figure()

    categories = ["Soil Moisture", "Temperature", "Nitrogen"]
    fig.add_trace(go.Scatterpolar(
        r=[current_moisture, current_temperature, current_nitrogen],
        theta=categories,
        fill='toself',
        name='Current Sensor Levels'
    ))

    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, max(100, current_nitrogen)])),
        showlegend=False,
        title="🌾 Sensor Data Visualization"
    )

    st.plotly_chart(fig, use_container_width=True)

    # Realtime line charts (last N samples)
    try:
        if st.session_state.history:
            hist_df = pd.DataFrame(st.session_state.history)
            hist_df['ts'] = pd.to_datetime(hist_df['ts'], unit='s')
            hist_df = hist_df.set_index('ts')
            st.markdown("### Realtime Sensor Trend")
            # Show separate line charts for moisture and temperature (and nitrogen if present)
            cols = []
            if 'moisture' in hist_df.columns:
                cols.append('moisture')
            if 'temperature' in hist_df.columns:
                cols.append('temperature')
            if 'nitrogen' in hist_df.columns:
                cols.append('nitrogen')

            if cols:
                st.line_chart(hist_df[cols], use_container_width=True)
    except Exception as e:
        st.text(f"Realtime chart error: {e}")

with col2:
    st.subheader("🧠 AgriBrain Recommendation")

    # If user clicked generate OR auto-generation triggered, run the same logic
    if generate_btn or st.session_state.get('auto_ai', False) and st.session_state.get('last_sensor_ts', 0) and st.session_state.get('last_sensor_ts', 0) > st.session_state.get('last_ai_ts', 0):
        with st.spinner("Analyzing data and generating recommendation... ⏳"):
            try:
                # Initialize your backend agent
                # Try to initialize the AI agent; if it fails (missing API keys/deps),
                # fall back to a lightweight local heuristic so the UI still provides suggestions.
                agri_agent = None
                local_fallback = False
                try:
                    agri_agent = AgriBrainAgent()
                except Exception as agent_err:
                    # Record fallback and continue
                    local_fallback = True
                    # Store the detailed error for debugging but do not show raw exception to the user
                    st.session_state.agent_init_error = str(agent_err)

                # Combine local context with weather data
                farmer_context = {
                    "location": location,
                    "crop": crop,
                    "soil": soil
                }
                
                if st.session_state.weather_enabled:
                    weather_data = st.session_state.weather_service.get_weather(location)
                    if weather_data:
                        farmer_context.update({
                            "outside_temp": weather_data['temp_c'],
                            "humidity": weather_data['humidity'],
                            "weather": weather_data['description'],
                            "wind_speed": weather_data['wind_speed']
                        })

                # Get current sensor readings
                current_moisture = getattr(st.session_state, 'current_moisture', 0)
                current_temperature = getattr(st.session_state, 'current_temperature', 0)
                current_nitrogen = getattr(st.session_state, 'current_nitrogen', 0)
                
                sensor_data = {
                    "moisture": current_moisture,
                    "temp": current_temperature,
                    "nitrogen": current_nitrogen
                }

                # mark last ai ts so auto generation won't immediately re-run
                st.session_state.last_ai_ts = time.time()

                if agri_agent and not local_fallback:
                    # Use the full agent when available
                    result = agri_agent.generate_recommendation(farmer_context, sensor_data)
                else:
                    # Simple local heuristic fallback
                    m = sensor_data.get('moisture')
                    t = sensor_data.get('temp')
                    n = sensor_data.get('nitrogen')
                    if m is None:
                        result = "No sensor data available yet. Please ensure Arduino is connected and streaming."
                    else:
                        actions = []
                        if isinstance(m, (int, float)):
                            if m < 30:
                                actions.append("Soil moisture is low — irrigate the field (approx. 20-30 minutes depending on flow).")
                            elif m > 85:
                                actions.append("Soil moisture is high — pause watering and improve drainage if this persists.")
                            else:
                                actions.append("Soil moisture is within an acceptable range — no immediate irrigation needed.")
                        if isinstance(t, (int, float)) and t > 38:
                            actions.append("High temperature detected — consider shade or evaporative cooling if feasible.")
                        if isinstance(n, (int, float)) and n < 20:
                            actions.append("Low nutrient indicator — consider soil testing and targeted fertilization.")

                        result = "\n".join(actions) if actions else "No specific recommendations at this time."

                st.success("✅ Recommendation Generated Successfully!")
                st.markdown("### 💬 AI Suggestion:")
                st.write(result)

                # Optionally send the recommendation to WhatsApp
                if send_whatsapp_checkbox:
                    if not st.session_state.whatsapp_to:
                        st.warning("Please enter a WhatsApp recipient number in the sidebar before sending.")
                    else:
                        # Inform user about dry-run/config
                        if not whatsapp_configured():
                            st.info("WhatsApp is not fully configured (TWILIO env vars missing or Twilio package not installed). Using dry-run.")

                        with st.spinner("Sending suggestion via WhatsApp..."):
                            send_resp = send_whatsapp_message(st.session_state.whatsapp_to, result)
                            if send_resp.get('success'):
                                st.success(f"✅ Sent to WhatsApp (sid={send_resp.get('sid')})")
                            else:
                                st.error(f"❌ Failed to send WhatsApp message: {send_resp.get('error')}")

            except Exception as e:
                st.error(f"❌ Error: {e}")
    else:
        st.info("Please input your data on the left and click **'Generate AI Recommendation'**")

# ---------------------
# HISTORICAL CHARTS SECTION (OPTIONAL)
# ---------------------
st.markdown("---")
st.header("📊 Historical Data Simulation")

st.markdown("Visualize how your soil and temperature have changed over time.")

time_data = pd.date_range("2025-10-01", periods=7, freq="D")
moisture_data = [15, 18, 22, 25, 19, 16, 14]
temp_data = [33, 34, 35, 36, 35, 34, 33]

fig2 = go.Figure()
fig2.add_trace(go.Scatter(x=time_data, y=moisture_data, mode='lines+markers', name='Moisture (%)'))
fig2.add_trace(go.Scatter(x=time_data, y=temp_data, mode='lines+markers', name='Temperature (°C)'))
fig2.update_layout(title="📈 7-Day Sensor Trend", xaxis_title="Date", yaxis_title="Reading")
st.plotly_chart(fig2, use_container_width=True)





# ==========================================
# PLANT HEALTH ANALYSIS - SESAME LEAF MODEL
# ==========================================


st.markdown("---")
st.subheader("🌿 AgriBrain AI Tools")

if st.button("🌱 Open Plant Health Analysis", type="primary"):
    st.switch_page("pages/2_Plant_Health.py")

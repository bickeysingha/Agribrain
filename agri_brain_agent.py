# import os
# from dotenv import load_dotenv 

# # CORE LANGCHAIN IMPORTS
# from langchain_community.vectorstores import Weaviate
# from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain_core.messages import HumanMessage
# from langchain_core.tools import Tool, tool 

# from langchain_community.chat_models import ChatOpenAI
# from langchain.agents import AgentExecutor, Tool, initialize_agent
# from langchain.chains import LLMChain
# import weaviate

# load_dotenv()

# # --- 1. CONFIGURATION ---

# # --- 1. CONFIGURATION AND TOOL DEFINITION ---
# # Note: Defining the tools outside the class for decorator simplicity.

# @tool
# def get_weather_forecast(location: str) -> str:
#     """
#     Returns the simulated 7-day weather forecast for a farm location. 
#     Important for irrigation planning.
#     """
#     # In a real system, this would be an actual REST API call using the 'requests' library
#     if "Kolkata" in location:
#         return "Dry and sunny for the next 5 days. Highs near 35°C. Low chance of rain."
#     return "Mild weather, scattered clouds."

# class AgriBrainAgent:
#     """
#     A LangChain-based Agent system for the Agri Brain's core intelligence.
#     It combines sensor data, weather context, and expert knowledge (RAG)
#     to provide actionable farming advice.
#     """
#     def __init__(self, weaviate_index_name: str = "AgriculturalKnowledge"):
#         self.llm = ChatOpenAI(model="gpt-4-turbo-preview", temperature=0) 
        
#         # Initialize Weaviate Client
#         self.weaviate_client = weaviate.Client(
#             url=os.environ.get("WEAVIATE_URL"),
#             auth_client_secret=weaviate.AuthApiKey(os.environ.get("WEAVIATE_API_KEY")),
#         )

#         # Initialize the Vector Store (RAG Component)
#         self.vector_store = Weaviate(
#             client=self.weaviate_client,
#             index_name=weaviate_index_name,
#             text_key="text", # The property in your schema containing the text
#             attributes=["source", "crop_type"], # Metadata for better filtering
#         )
#         self.retriever = self.vector_store.as_retriever(search_kwargs={"k": 3})

#         # Define the tools accessible by the Agent
#         self.tools = self._get_tools()

#         # Create the specialized Agent
#         self.agent_executor = self._create_agent()

#     def _get_tools(self):
#         """Creates and returns the list of tools for the agent."""
#         # Tool 1: Knowledge Retrieval (RAG) for deep context
#         rag_tool = Tool(
#             name="Agricultural_Knowledge_Retriever",
#             func=self.retriever.invoke,
#             description="Use this tool to retrieve specific, expert-level advice on irrigation, crop requirements, and soil health based on the farmer's current crop and soil type."
#         )
        
#         # Tool 2: External Service (Weather) - uses the @tool function defined above
#         # NOTE: We pass the function name (get_weather_forecast) which is already a Tool object
        
#         return [rag_tool, get_weather_forecast]


#     def _create_agent(self):
#         """Creates a specialized LangChain Agent for recommendation synthesis."""

#         # Define the Agent's Tools (using self.tools which is defined in __init__)
#         tools = self.tools

#         # Define the Agent Prompt (Must include {agent_scratchpad} and MessagesPlaceholder)
#         prompt = ChatPromptTemplate.from_messages(
#             [
#                 # SYSTEM MESSAGE: Stays the same, giving the agent its identity and goal
#                 ("system", 
#                  "You are the AgriBrain Recommendation Synthesizer. Your goal is to provide **accurate, actionable, and personalized** farming advice. You must synthesize three pieces of information: 1) The real-time sensor data, 2) The current weather forecast (use the Weather_Forecaster tool), and 3) The expert agricultural knowledge (use the Agricultural_Knowledge_Retriever tool). Provide the recommendation in simple language suitable for a farmer, translated into the local language (Hindi/Marathi/Telugu etc. - keep it in English for this prototype) and ready for WhatsApp delivery.",
#                 ),
#                 MessagesPlaceholder(variable_name="chat_history"),
#                 ("human", "{input}"),
#                 # This placeholder is crucial for the agent's thought/action loop
#                 MessagesPlaceholder(variable_name="agent_scratchpad"), 
#             ]
#         )

#         # Create the Agent using initialize_agent with a prompt template
#         agent_executor = initialize_agent(
#             tools=tools,
#             llm=self.llm,
#             agent="zero-shot-react-description",
#             verbose=True,
#             handle_parsing_errors=True
#         )

#         return agent_executor


#     def generate_recommendation(self, farmer_context: dict, sensor_data: dict) -> str:
#         """
#         Runs the agent with the combined input data.
#         """
#         # Format the combined input for the Agent
#         user_input = (
#             f"FARMER CONTEXT: Farm Location: {farmer_context.get('location')}, "
#             f"Crop: {farmer_context.get('crop')}, Soil Type: {farmer_context.get('soil')}. "
#             f"REAL-TIME SENSOR DATA: Soil Moisture: {sensor_data.get('moisture')}%, "
#             f"Temperature: {sensor_data.get('temp')}°C, "
#             f"Nutrient Level (N): {sensor_data.get('nitrogen')}ppm. "
#             f"TASK: Generate a critical recommendation based on this data."
#         )

#         # Invoke the Agent
#         # NOTE: The agent relies on "chat_history" even if it's empty for the first turn
#         response = self.agent_executor.invoke({"input": user_input, "chat_history": []})

#         return response['output']


# # --- 2. USAGE EXAMPLE (SIMULATED INPUTS) ---

# if __name__ == "__main__":
#     try:
#         # ... (Your usage examples remain the same)
#         # Example 1: Critical Irrigation Need
#         farmer_data_1 = {
#             "location": "Kolkata, West Bengal",
#             "crop": "Paddy Rice (Pre-flowering Stage)",
#             "soil": "Clay Loam"
#         }
#         sensor_reading_1 = {
#             "moisture": 15, # Critically low for rice
#             "temp": 34,
#             "nitrogen": 45
#         }

#         # Example 2: Maintenance/No Action Needed
#         farmer_data_2 = {
#             "location": "Pune, Maharashtra",
#             "crop": "Cotton",
#             "soil": "Black Soil"
#         }
#         sensor_reading_2 = {
#             "moisture": 65, # Ideal range for cotton
#             "temp": 28,
#             "nitrogen": 70
#         }

#         # Initialize the Agent
#         agri_agent = AgriBrainAgent()

#         print("--- RUNNING CRITICAL IRRIGATION SCENARIO ---")
#         recommendation_1 = agri_agent.generate_recommendation(farmer_data_1, sensor_reading_1)
#         print("\n✅ Final WhatsApp Message:")
#         print(recommendation_1)
#         print("-" * 50)

#         print("--- RUNNING ROUTINE CHECK SCENARIO ---")
#         recommendation_2 = agri_agent.generate_recommendation(farmer_data_2, sensor_reading_2)
#         print("\n✅ Final WhatsApp Message:")
#         print(recommendation_2)
#         print("-" * 50)


#     except Exception as e:
#         print(f"\n❌ ERROR: Failed to run the AgriBrain Agent. Please check your API keys and Weaviate configuration.")
#         print(f"Details: {e}")
# agri_brain_agent.py

"""
Lightweight AgriBrainAgent without LangChain.

This version is designed to work with frontend_agri_brain.py and avoids
ImportError issues from `langchain.agents` in newer LangChain versions.
"""

from __future__ import annotations
from typing import Dict, Any


class AgriBrainAgent:
    """
    Simple rule-based agricultural advisor.

    Expects:
      - farmer_context: dict with keys like "location", "crop", "soil", etc.
      - sensor_data: dict with keys "moisture", "temp", "nitrogen".
    """

    def __init__(self):
        # You can later plug in real LLM / LangChain logic here if needed.
        self.name = "SimpleAgriBrainAgent"

    def generate_recommendation(
        self,
        farmer_context: Dict[str, Any],
        sensor_data: Dict[str, Any],
    ) -> str:
        location = farmer_context.get("location", "your farm")
        crop = farmer_context.get("crop", "the crop")
        soil = farmer_context.get("soil", "the soil")

        moisture = sensor_data.get("moisture", None)
        temp = sensor_data.get("temp", None)
        nitrogen = sensor_data.get("nitrogen", None)

        lines = []
        lines.append(f"📍 **Location:** {location}")
        lines.append(f"🌾 **Crop:** {crop}")
        lines.append(f"🧪 **Soil Type:** {soil}")
        lines.append("")

        # Moisture analysis
        if isinstance(moisture, (int, float)):
            if moisture < 30:
                lines.append(
                    f"💧 Soil moisture is **low** at ~{moisture:.1f}%. "
                    "Irrigation is recommended within the next few hours. "
                    "Use moderate watering for 20–30 minutes depending on your irrigation setup."
                )
            elif 30 <= moisture <= 70:
                lines.append(
                    f"💧 Soil moisture is **optimal** at ~{moisture:.1f}%. "
                    "No immediate irrigation is required; continue monitoring."
                )
            elif moisture > 70:
                lines.append(
                    f"💧 Soil moisture is **high** at ~{moisture:.1f}%. "
                    "Avoid additional watering and check for waterlogging. "
                    "Ensure proper drainage to protect root health."
                )
        else:
            lines.append("💧 Soil moisture data is not available. Please check the sensor or connection.")

        # Temperature analysis
        if isinstance(temp, (int, float)):
            if temp < 15:
                lines.append(
                    f"🌡️ Temperature is **low** at ~{temp:.1f}°C. "
                    "Seedling growth may be slow; consider protective covering if this persists."
                )
            elif 15 <= temp <= 32:
                lines.append(
                    f"🌡️ Temperature is **within a comfortable range** at ~{temp:.1f}°C "
                    "for most common crops. No special action needed."
                )
            else:
                lines.append(
                    f"🌡️ Temperature is **high** at ~{temp:.1f}°C. "
                    "Irrigate during early morning or late evening to reduce stress, "
                    "and consider mulching to conserve moisture."
                )
        else:
            lines.append("🌡️ Temperature data is not available. Please check the sensor or connection.")

        # Nitrogen / AQI analysis
        if isinstance(nitrogen, (int, float)):
            if nitrogen < 20:
                lines.append(
                    f"🧪 Nitrogen indicator is **low** (~{nitrogen:.1f}). "
                    "You may need a balanced NPK fertilizer after confirming with a soil test."
                )
            elif 20 <= nitrogen <= 50:
                lines.append(
                    f"🧪 Nitrogen indicator is **adequate** (~{nitrogen:.1f}). "
                    "Maintain current fertilization schedule and avoid overuse."
                )
            else:
                lines.append(
                    f"🧪 Nitrogen indicator seems **high** (~{nitrogen:.1f}). "
                    "Avoid additional nitrogen fertilization until levels stabilize."
                )
        else:
            lines.append("🧪 Nitrogen/AQI data is not available or not numeric.")

        # High-level recommendation
        lines.append("")
        lines.append("✅ **Action Summary:**")
        summary_points = []

        if isinstance(moisture, (int, float)) and moisture < 30:
            summary_points.append("Start irrigation soon to avoid crop stress.")
        if isinstance(moisture, (int, float)) and moisture > 70:
            summary_points.append("Improve drainage and pause watering.")
        if isinstance(temp, (int, float)) and temp > 35:
            summary_points.append("Avoid field work during peak afternoon heat and irrigate at cooler times.")
        if isinstance(nitrogen, (int, float)) and nitrogen < 20:
            summary_points.append("Plan a soil test and consider nitrogen fertilization.")
        if not summary_points:
            summary_points.append("Conditions look generally acceptable. Continue routine monitoring.")

        for i, point in enumerate(summary_points, start=1):
            lines.append(f"{i}. {point}")

        lines.append("")
        lines.append("ℹ️ Note: This is an approximate recommendation based on sensor data. "
                     "Always combine it with your field observation and local agronomy advice.")

        return "\n".join(lines)

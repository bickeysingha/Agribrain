import os
from dotenv import load_dotenv 

# CORE LANGCHAIN IMPORTS
from langchain_community.vectorstores import Weaviate
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage
from langchain_core.tools import Tool, tool 

from langchain_community.chat_models import ChatOpenAI
from langchain.agents import AgentExecutor, Tool, initialize_agent
from langchain.chains import LLMChain
import weaviate

load_dotenv()

# --- 1. CONFIGURATION ---

# --- 1. CONFIGURATION AND TOOL DEFINITION ---
# Note: Defining the tools outside the class for decorator simplicity.

@tool
def get_weather_forecast(location: str) -> str:
    """
    Returns the simulated 7-day weather forecast for a farm location. 
    Important for irrigation planning.
    """
    # In a real system, this would be an actual REST API call using the 'requests' library
    if "Kolkata" in location:
        return "Dry and sunny for the next 5 days. Highs near 35°C. Low chance of rain."
    return "Mild weather, scattered clouds."

class AgriBrainAgent:
    """
    A LangChain-based Agent system for the Agri Brain's core intelligence.
    It combines sensor data, weather context, and expert knowledge (RAG)
    to provide actionable farming advice.
    """
    def __init__(self, weaviate_index_name: str = "AgriculturalKnowledge"):
        self.llm = ChatOpenAI(model="gpt-4-turbo-preview", temperature=0) 
        
        # Initialize Weaviate Client
        self.weaviate_client = weaviate.Client(
            url=os.environ.get("WEAVIATE_URL"),
            auth_client_secret=weaviate.AuthApiKey(os.environ.get("WEAVIATE_API_KEY")),
        )

        # Initialize the Vector Store (RAG Component)
        self.vector_store = Weaviate(
            client=self.weaviate_client,
            index_name=weaviate_index_name,
            text_key="text", # The property in your schema containing the text
            attributes=["source", "crop_type"], # Metadata for better filtering
        )
        self.retriever = self.vector_store.as_retriever(search_kwargs={"k": 3})

        # Define the tools accessible by the Agent
        self.tools = self._get_tools()

        # Create the specialized Agent
        self.agent_executor = self._create_agent()

    def _get_tools(self):
        """Creates and returns the list of tools for the agent."""
        # Tool 1: Knowledge Retrieval (RAG) for deep context
        rag_tool = Tool(
            name="Agricultural_Knowledge_Retriever",
            func=self.retriever.invoke,
            description="Use this tool to retrieve specific, expert-level advice on irrigation, crop requirements, and soil health based on the farmer's current crop and soil type."
        )
        
        # Tool 2: External Service (Weather) - uses the @tool function defined above
        # NOTE: We pass the function name (get_weather_forecast) which is already a Tool object
        
        return [rag_tool, get_weather_forecast]


    def _create_agent(self):
        """Creates a specialized LangChain Agent for recommendation synthesis."""

        # Define the Agent's Tools (using self.tools which is defined in __init__)
        tools = self.tools

        # Define the Agent Prompt (Must include {agent_scratchpad} and MessagesPlaceholder)
        prompt = ChatPromptTemplate.from_messages(
            [
                # SYSTEM MESSAGE: Stays the same, giving the agent its identity and goal
                ("system", 
                 "You are the AgriBrain Recommendation Synthesizer. Your goal is to provide **accurate, actionable, and personalized** farming advice. You must synthesize three pieces of information: 1) The real-time sensor data, 2) The current weather forecast (use the Weather_Forecaster tool), and 3) The expert agricultural knowledge (use the Agricultural_Knowledge_Retriever tool). Provide the recommendation in simple language suitable for a farmer, translated into the local language (Hindi/Marathi/Telugu etc. - keep it in English for this prototype) and ready for WhatsApp delivery.",
                ),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{input}"),
                # This placeholder is crucial for the agent's thought/action loop
                MessagesPlaceholder(variable_name="agent_scratchpad"), 
            ]
        )

        # Create the Agent using initialize_agent with a prompt template
        agent_executor = initialize_agent(
            tools=tools,
            llm=self.llm,
            agent="zero-shot-react-description",
            verbose=True,
            handle_parsing_errors=True
        )

        return agent_executor


    def generate_recommendation(self, farmer_context: dict, sensor_data: dict) -> str:
        """
        Runs the agent with the combined input data.
        """
        # Format the combined input for the Agent
        user_input = (
            f"FARMER CONTEXT: Farm Location: {farmer_context.get('location')}, "
            f"Crop: {farmer_context.get('crop')}, Soil Type: {farmer_context.get('soil')}. "
            f"REAL-TIME SENSOR DATA: Soil Moisture: {sensor_data.get('moisture')}%, "
            f"Temperature: {sensor_data.get('temp')}°C, "
            f"Nutrient Level (N): {sensor_data.get('nitrogen')}ppm. "
            f"TASK: Generate a critical recommendation based on this data."
        )

        # Invoke the Agent
        # NOTE: The agent relies on "chat_history" even if it's empty for the first turn
        response = self.agent_executor.invoke({"input": user_input, "chat_history": []})

        return response['output']


# --- 2. USAGE EXAMPLE (SIMULATED INPUTS) ---

if __name__ == "__main__":
    try:
        # ... (Your usage examples remain the same)
        # Example 1: Critical Irrigation Need
        farmer_data_1 = {
            "location": "Kolkata, West Bengal",
            "crop": "Paddy Rice (Pre-flowering Stage)",
            "soil": "Clay Loam"
        }
        sensor_reading_1 = {
            "moisture": 15, # Critically low for rice
            "temp": 34,
            "nitrogen": 45
        }

        # Example 2: Maintenance/No Action Needed
        farmer_data_2 = {
            "location": "Pune, Maharashtra",
            "crop": "Cotton",
            "soil": "Black Soil"
        }
        sensor_reading_2 = {
            "moisture": 65, # Ideal range for cotton
            "temp": 28,
            "nitrogen": 70
        }

        # Initialize the Agent
        agri_agent = AgriBrainAgent()

        print("--- RUNNING CRITICAL IRRIGATION SCENARIO ---")
        recommendation_1 = agri_agent.generate_recommendation(farmer_data_1, sensor_reading_1)
        print("\n✅ Final WhatsApp Message:")
        print(recommendation_1)
        print("-" * 50)

        print("--- RUNNING ROUTINE CHECK SCENARIO ---")
        recommendation_2 = agri_agent.generate_recommendation(farmer_data_2, sensor_reading_2)
        print("\n✅ Final WhatsApp Message:")
        print(recommendation_2)
        print("-" * 50)


    except Exception as e:
        print(f"\n❌ ERROR: Failed to run the AgriBrain Agent. Please check your API keys and Weaviate configuration.")
        print(f"Details: {e}")
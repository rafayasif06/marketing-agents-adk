import os
try:
    from dotenv import load_dotenv
    load_dotenv()
    MODEL_NAME = os.environ.get("GOOGLE_GENAI_MODEL", "gemini-3.7-flash")
except ImportError:
    print("Warning: python-dotenv is not installed. Ensure API key is set")
    MODEL_NAME = "gemini-3.7-flash"

# Google Search grounding has its own quota. Set ENABLE_GOOGLE_SEARCH=true in
# .env once your API key has search quota (e.g. billing enabled).
ENABLE_GOOGLE_SEARCH = os.environ.get("ENABLE_GOOGLE_SEARCH", "false").strip().lower() == "true"


from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools import google_search

from marketing_campaign_agent.instructions import (
    MARKET_RESEARCH_INSTRUCTION,
    CAMPAIGN_ORCHESTRATOR_INSTRUCTION
)

research_instruction = MARKET_RESEARCH_INSTRUCTION
if not ENABLE_GOOGLE_SEARCH:
    research_instruction += (
        "\nNOTE: The Google Search tool is currently unavailable. Base your research "
        "on your own knowledge instead, and state at the top of the summary that it "
        "was produced without live web search.\n"
    )

market_research_agent = LlmAgent(
    name="MarketResearcher",
    model = MODEL_NAME,
    instruction=research_instruction,
    tools=[google_search] if ENABLE_GOOGLE_SEARCH else [],
    output_key="market_research_summary"

)

campaign_orchestrator = SequentialAgent(
    name = "MarketingCampaignAssistant",
    description=CAMPAIGN_ORCHESTRATOR_INSTRUCTION,
    sub_agents=[market_research_agent],
)
root_agent = campaign_orchestrator
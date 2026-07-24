import os
from dotenv import load_dotenv
from smolagents import CodeAgent, OpenAIServerModel, DuckDuckGoSearchTool

# <-- only this line changes
load_dotenv()

model_id = os.getenv("MODEL_ID")

model = OpenAIServerModel(
    model_id=model_id,
    api_base="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY"),
)

agent = CodeAgent(
    tools=[DuckDuckGoSearchTool()],
    model=model,
    max_steps=20,
    verbosity_level=2,
)

def run_agent(query: str):
    return agent.run(
        f"""
You are an AI music assistant.

Identify which song these lyrics belong to.

Lyrics:
{query}

Rules:
- Multiple websites may show the same song.
- Treat duplicate websites as ONE result.
- Return unique songs only.
- Rank by confidence.
- Mention the artist.
- If only one unique song exists, return only one answer.
"""
    )


run_agent("gandi si building mei rehta hu gandi si building mei hu mei")
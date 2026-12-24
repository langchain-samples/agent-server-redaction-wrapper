import os

from deepagents import create_deep_agent
from langchain_openai import ChatOpenAI

model = ChatOpenAI(
    model=os.environ.get("DEMO_MODEL", "gpt-6.1-sol"),
    timeout=30,
    max_retries=0,
    use_responses_api=False,
)
graph = create_deep_agent(
    model=model,
    system_prompt="Answer briefly. Do not infer or reconstruct redacted identifiers.",
)

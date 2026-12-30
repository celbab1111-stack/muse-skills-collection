import asyncio
from browser_use import Agent, Browser
from browser_use.llm import ChatOpenAI

async def main():
    llm = ChatOpenAI(model="openrouter/free", base_url="http://127.0.0.1:18787/v1", api_key="local")
    agent = Agent(task="Open https://example.com and report the exact page title and the main heading text.", llm=llm, browser=Browser(cdp_url="http://127.0.0.1:9223"))
    result = await agent.run(max_steps=5)
    print("FINAL:", result.final_result() if hasattr(result, "final_result") else result)

asyncio.run(main())

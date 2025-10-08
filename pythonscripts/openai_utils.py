from openai import OpenAI
import asyncio
import os
    


client = OpenAI(
       openai.api_key = os.getenv("OPENAI_API_KEY")
)


async def ai_answer(question: str) -> str | None:
    loop = asyncio.get_event_loop()

    def sync_call():
        try:
            response = client.responses.create(
                model="gpt-5-mini",
                input=question,
                max_output_tokens=300,
            )

            text_output = ""
            for item in response.output:
                if hasattr(item, "content") and item.content:
                    for c in item.content:
                        if getattr(c, "type", None) == "output_text":
                            text_output += getattr(c, "text", "")
            return text_output
        except Exception as e:
            return None

    return await loop.run_in_executor(None, sync_call)
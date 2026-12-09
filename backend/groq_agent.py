import json
import os

import httpx

SYSTEM_PROMPT = """Choose one tool and return only JSON.
Tools:
- calculator: mathematical expressions. Args must be a normal expression such as "200 * 0.25".
- get_time: current date and time. Args must be "".
- echo: repeat text. Args must be the text to repeat.
Return exactly {"tool":"calculator","args":"2+2"} or the matching get_time/echo JSON."""


async def run_ai_agent(prompt):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0,
                    "max_tokens": 150,
                },
            )
        if response.status_code != 200:
            return None
        result = json.loads(response.json()["choices"][0]["message"]["content"])
        if result.get("tool") not in {"calculator", "get_time", "echo"}:
            return None
        return {"tool": result["tool"], "args": str(result.get("args", "")), "confidence": "high"}
    except Exception:
        return None


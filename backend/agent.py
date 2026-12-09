import os
import re

from tools import execute_tool


def parse_user_intent(prompt):
    text = prompt.strip()
    lower = text.lower()

    percent_match = re.search(r"(\d+(?:\.\d+)?)\s*percent\s+of\s+(\d+(?:\.\d+)?)", lower)
    if percent_match:
        return {"tool": "calculator", "args": f"{percent_match.group(1)}% of {percent_match.group(2)}", "confidence": "high"}

    multi_step = re.search(
        r"add\s+(\d+(?:\.\d+)?)\s+and\s+(\d+(?:\.\d+)?).*?(multiply|divide|add|subtract)\s+(?:by\s+)?(\d+(?:\.\d+)?)",
        lower,
    )
    if multi_step:
        left, right, operation, operand = multi_step.groups()
        operation_map = {"multiply": "*", "divide": "/", "add": "+", "subtract": "-"}
        expression = f"({left}+{right}){operation_map[operation]}{operand}"
        return {"tool": "calculator", "args": expression, "confidence": "high"}

    if lower.startswith(("calc:", "calculate", "what is", "what's")):
        expression = text.lower()
        for prefix in ("calc:", "calculate", "what is", "what's"):
            if expression.startswith(prefix):
                expression = expression[len(prefix):].strip()
                break
        return {"tool": "calculator", "args": expression, "confidence": "high"}

    if re.fullmatch(r"[\d\s+\-*/().×÷x]+", text):
        return {"tool": "calculator", "args": text, "confidence": "medium"}

    if any(word in lower for word in ("time", "clock", "date")):
        return {"tool": "get_time", "args": "none", "confidence": "high"}

    for pattern in (r"^say\s+(.+)", r"^echo\s+(.+)", r"^repeat\s+(.+)"):
        match = re.search(pattern, lower)
        if match:
            return {"tool": "echo", "args": match.group(1), "confidence": "high"}

    return {"tool": "echo", "args": text, "confidence": "low"}


async def run_agent(prompt):
    ai_mode = os.getenv("USE_AI", "false").lower() == "true"
    intent = None
    if ai_mode:
        from groq_agent import run_ai_agent
        intent = await run_ai_agent(prompt)

    if intent is None:
        intent = parse_user_intent(prompt)
        ai_mode = False

    tool_result = execute_tool(intent["tool"], intent["args"])
    trace = [
        {
            "step": 1,
            "action": "parse_intent",
            "mode": "ai" if ai_mode else "rule-based",
            "tool_chosen": intent["tool"],
            "arguments": intent["args"],
            "confidence": intent.get("confidence", "unknown"),
        },
        {
            "step": 2,
            "action": "execute_tool",
            "tool": tool_result["tool"],
            "arguments": tool_result["args"],
            "success": tool_result["success"],
            "raw_result": tool_result["result"],
        },
    ]
    return {
        "success": tool_result["success"],
        "final_response": tool_result["result"] if tool_result["success"] else f"Sorry, I couldn't do that. {tool_result['result']}",
        "trace": trace,
        "tool_used": intent["tool"],
        "user_prompt": prompt,
        "ai_mode": ai_mode,
    }


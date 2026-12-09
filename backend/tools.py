import ast
import operator
import re
from datetime import datetime

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_calculate(expression):
    try:
        normalized = expression.replace("x", "*").replace("×", "*").replace("÷", "/")
        normalized = re.sub(r"\s+", "", normalized)
        match = re.fullmatch(r"(\d+(?:\.\d+)?)%of(\d+(?:\.\d+)?)", normalized, re.I)
        if match:
            normalized = f"({match.group(1)}*{match.group(2)}/100)"

        tree = ast.parse(normalized, mode="eval")

        def evaluate(node):
            if isinstance(node, ast.Expression):
                return evaluate(node.body)
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return node.value
            if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
                return OPERATORS[type(node.op)](evaluate(node.left), evaluate(node.right))
            if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
                return OPERATORS[type(node.op)](evaluate(node.operand))
            raise ValueError("Unsupported expression")

        result = evaluate(tree)
        if isinstance(result, float) and result.is_integer():
            result = int(result)
        return {"success": True, "result": str(result), "tool": "calculator", "args": expression}
    except ZeroDivisionError:
        return {"success": False, "result": "Error: Cannot divide by zero", "tool": "calculator", "args": expression}
    except Exception:
        return {"success": False, "result": f"Error: Could not calculate '{expression}'", "tool": "calculator", "args": expression}


def get_time():
    now = datetime.now()
    return {
        "success": True,
        "result": f"{now.strftime('%B %d, %Y')} at {now.strftime('%I:%M %p')}",
        "tool": "get_time",
        "args": "none",
    }


def echo(message):
    return {"success": True, "result": f"Echo: {message}", "tool": "echo", "args": message}


def execute_tool(tool_name, args):
    if tool_name == "calculator":
        return safe_calculate(args)
    if tool_name == "get_time":
        return get_time()
    if tool_name == "echo":
        return echo(args)
    return {"success": False, "result": f"Error: Unknown tool '{tool_name}'", "tool": tool_name, "args": args}


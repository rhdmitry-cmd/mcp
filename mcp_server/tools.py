import ast
import operator
from typing import Dict, Any, List
from db import get_all_products, find_products_by_name, add_product

# Безопасные операции для калькулятора
SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

def safe_eval(expression: str) -> float:
    """
    Безопасный калькулятор без использования eval.
    Использует AST для парсинга математических выражений.
    """
    try:
        # Парсим выражение в AST
        tree = ast.parse(expression, mode='eval')
        
        def eval_node(node):
            if isinstance(node, ast.Constant):
                return node.value
            elif isinstance(node, ast.Num):  # Для старых версий Python
                return node.n
            elif isinstance(node, ast.BinOp):
                left = eval_node(node.left)
                right = eval_node(node.right)
                op = SAFE_OPERATORS.get(type(node.op))
                if op is None:
                    raise ValueError(f"Неподдерживаемая операция: {type(node.op)}")
                return op(left, right)
            elif isinstance(node, ast.UnaryOp):
                operand = eval_node(node.operand)
                op = SAFE_OPERATORS.get(type(node.op))
                if op is None:
                    raise ValueError(f"Неподдерживаемая операция: {type(node.op)}")
                return op(operand)
            else:
                raise ValueError(f"Неподдерживаемый узел AST: {type(node)}")
        
        result = eval_node(tree.body)
        return float(result)
    except Exception as e:
        raise ValueError(f"Ошибка вычисления: {str(e)}")

def list_products() -> Dict[str, Any]:
    """Возвращает список всех товаров"""
    products = get_all_products()
    return {
        "success": True,
        "count": len(products),
        "products": products
    }

def find_product(name: str) -> Dict[str, Any]:
    """Ищет товары по совпадению имени"""
    if not name or not name.strip():
        return {
            "success": False,
            "error": "Имя товара не может быть пустым"
        }
    
    products = find_products_by_name(name.strip())
    return {
        "success": True,
        "count": len(products),
        "products": products
    }

def add_product_tool(name: str, category: str, price: float) -> Dict[str, Any]:
    """Добавляет новый товар"""
    if not name or not name.strip():
        return {
            "success": False,
            "error": "Имя товара не может быть пустым"
        }
    
    if not category or not category.strip():
        return {
            "success": False,
            "error": "Категория не может быть пустой"
        }
    
    try:
        price_float = float(price)
        if price_float < 0:
            return {
                "success": False,
                "error": "Цена не может быть отрицательной"
            }
    except (ValueError, TypeError):
        return {
            "success": False,
            "error": "Некорректная цена"
        }
    
    product = add_product(name.strip(), category.strip(), price_float)
    return {
        "success": True,
        "product": product
    }

def calculate(expression: str) -> Dict[str, Any]:
    """Безопасный калькулятор"""
    if not expression or not expression.strip():
        return {
            "success": False,
            "error": "Выражение не может быть пустым"
        }
    
    try:
        result = safe_eval(expression.strip())
        return {
            "success": True,
            "expression": expression,
            "result": result
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

# MCP инструменты в формате JSON Schema
MCP_TOOLS = [
    {
        "name": "list_products",
        "description": "Возвращает список всех товаров из базы данных",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "find_product",
        "description": "Ищет товары по совпадению имени (частичное совпадение)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Название товара для поиска"
                }
            },
            "required": ["name"]
        }
    },
    {
        "name": "add_product",
        "description": "Добавляет новый товар в базу данных",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Название товара"
                },
                "category": {
                    "type": "string",
                    "description": "Категория товара"
                },
                "price": {
                    "type": "number",
                    "description": "Цена товара"
                }
            },
            "required": ["name", "category", "price"]
        }
    },
    {
        "name": "calculate",
        "description": "Безопасный калькулятор для вычисления математических выражений",
        "inputSchema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Математическое выражение для вычисления (например: '2 + 2', '10 * 5', '100 / 4')"
                }
            },
            "required": ["expression"]
        }
    }
]

def execute_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Выполняет указанный инструмент с переданными аргументами"""
    if tool_name == "list_products":
        return list_products()
    elif tool_name == "find_product":
        return find_product(arguments.get("name", ""))
    elif tool_name == "add_product":
        return add_product_tool(
            arguments.get("name", ""),
            arguments.get("category", ""),
            arguments.get("price", 0)
        )
    elif tool_name == "calculate":
        return calculate(arguments.get("expression", ""))
    else:
        return {
            "success": False,
            "error": f"Неизвестный инструмент: {tool_name}"
        }

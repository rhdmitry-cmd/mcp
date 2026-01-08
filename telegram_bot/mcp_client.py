import requests
from typing import Dict, Any, List, Optional
from config import MCP_SERVER_URL

class MCPClient:
    """Клиент для взаимодействия с MCP сервером"""
    
    def __init__(self, base_url: str = MCP_SERVER_URL):
        self.base_url = base_url
    
    def health_check(self) -> bool:
        """Проверяет доступность MCP сервера"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """Получает список доступных инструментов"""
        try:
            response = requests.get(f"{self.base_url}/tools", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data.get("tools", [])
            return []
        except Exception as e:
            print(f"Ошибка при получении списка инструментов: {e}")
            return []
    
    def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Выполняет инструмент на MCP сервере"""
        try:
            response = requests.post(
                f"{self.base_url}/tools/execute",
                json={
                    "tool": tool_name,
                    "arguments": arguments
                },
                timeout=10
            )
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "success": False,
                    "error": f"Ошибка сервера: {response.status_code}"
                }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "error": f"Ошибка подключения к MCP серверу: {str(e)}"
            }
    
    def list_products(self) -> Dict[str, Any]:
        """Получает список всех товаров"""
        return self.execute_tool("list_products", {})
    
    def find_product(self, name: str) -> Dict[str, Any]:
        """Ищет товары по имени"""
        return self.execute_tool("find_product", {"name": name})
    
    def add_product(self, name: str, category: str, price: float) -> Dict[str, Any]:
        """Добавляет новый товар"""
        return self.execute_tool("add_product", {
            "name": name,
            "category": category,
            "price": price
        })
    
    def calculate(self, expression: str) -> Dict[str, Any]:
        """Выполняет математическое вычисление"""
        return self.execute_tool("calculate", {"expression": expression})

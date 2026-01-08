#!/usr/bin/env python3
"""
MCP Server для работы с базой данных товаров
Запуск: python server.py
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
from db import init_db, fill_test_data
from tools import MCP_TOOLS, execute_tool

app = Flask(__name__)
CORS(app)  # Разрешаем CORS для взаимодействия с ботом

@app.route('/health', methods=['GET'])
def health():
    """Проверка работоспособности сервера"""
    return jsonify({"status": "ok"})

@app.route('/tools', methods=['GET'])
def list_tools():
    """Возвращает список доступных MCP инструментов"""
    return jsonify({
        "tools": MCP_TOOLS
    })

@app.route('/tools/<tool_name>', methods=['POST'])
def call_tool(tool_name: str):
    """Выполняет указанный MCP инструмент"""
    try:
        data = request.get_json() or {}
        arguments = data.get("arguments", {})
        
        result = execute_tool(tool_name, arguments)
        return jsonify(result)
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/tools/execute', methods=['POST'])
def execute_tool_endpoint():
    """Универсальный endpoint для выполнения инструментов"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "error": "Отсутствуют данные запроса"
            }), 400
        
        tool_name = data.get("tool")
        if not tool_name:
            return jsonify({
                "success": False,
                "error": "Не указан инструмент"
            }), 400
        
        arguments = data.get("arguments", {})
        result = execute_tool(tool_name, arguments)
        return jsonify(result)
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

if __name__ == "__main__":
    print("Инициализация базы данных...")
    init_db()
    print("Заполнение тестовыми данными...")
    fill_test_data()
    print("MCP Server запущен на http://localhost:5000")
    print("Доступные endpoints:")
    print("  GET  /health - проверка работоспособности")
    print("  GET  /tools - список инструментов")
    print("  POST /tools/<tool_name> - выполнение инструмента")
    print("  POST /tools/execute - универсальный endpoint")
    
    app.run(host="0.0.0.0", port=5000, debug=False)

#!/usr/bin/env python3
"""
Telegram Bot с интеграцией MCP сервера и OpenAI
Запуск: python bot.py
"""

import asyncio
import json
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from openai import OpenAI
from config import TELEGRAM_API_TOKEN, OPENAI_API_KEY
from mcp_client import MCPClient

# Инициализация клиентов
openai_client = OpenAI(api_key=OPENAI_API_KEY)
mcp_client = MCPClient()

# Системный промпт для LLM
SYSTEM_PROMPT = """Ты - полезный ассистент, который помогает пользователям работать с базой данных товаров через Telegram бот.

Доступные инструменты (MCP tools):
1. list_products() - показать все товары
2. find_product(name: string) - найти товары по названию
3. add_product(name: string, category: string, price: float) - добавить новый товар
4. calculate(expression: string) - вычислить математическое выражение

ВАЖНО: Когда пользователь просит что-то сделать, определи, нужно ли вызвать инструмент. 
Если да, верни ТОЛЬКО валидный JSON без дополнительного текста в формате:
{"tool": "название_инструмента", "arguments": {"arg1": "value1", "arg2": "value2"}}

Если инструмент не нужен, просто ответь пользователю обычным текстом на русском языке.

Примеры правильных ответов:
- "покажи все товары" → {"tool": "list_products", "arguments": {}}
- "найди чай" → {"tool": "find_product", "arguments": {"name": "чай"}}
- "добавь товар яблоки 120 фрукт" → {"tool": "add_product", "arguments": {"name": "яблоки", "category": "фрукт", "price": 120}}
- "сколько будет 2+2" → {"tool": "calculate", "arguments": {"expression": "2+2"}}
- "привет" → Привет! Чем могу помочь?

Отвечай на русском языке. Будь дружелюбным и полезным."""

def format_products_response(result: dict) -> str:
    """Форматирует ответ со списком товаров"""
    if not result.get("success"):
        return f"❌ Ошибка: {result.get('error', 'Неизвестная ошибка')}"
    
    products = result.get("products", [])
    count = result.get("count", 0)
    
    if count == 0:
        return "📦 Товары не найдены"
    
    response = f"📦 Найдено товаров: {count}\n\n"
    
    # Показываем первые 20 товаров, чтобы не перегружать сообщение
    display_products = products[:20]
    for product in display_products:
        response += f"🛍️ {product['name']}\n"
        response += f"   Категория: {product['category']}\n"
        response += f"   Цена: {product['price']:.2f} ₽\n"
        response += f"   ID: {product['id']}\n\n"
    
    if count > 20:
        response += f"... и ещё {count - 20} товаров"
    
    return response

def format_add_product_response(result: dict) -> str:
    """Форматирует ответ при добавлении товара"""
    if not result.get("success"):
        return f"❌ Ошибка: {result.get('error', 'Неизвестная ошибка')}"
    
    product = result.get("product", {})
    return f"✅ Товар успешно добавлен!\n\n" \
           f"🛍️ {product.get('name')}\n" \
           f"📂 Категория: {product.get('category')}\n" \
           f"💰 Цена: {product.get('price', 0):.2f} ₽\n" \
           f"🆔 ID: {product.get('id')}"

def format_calculate_response(result: dict) -> str:
    """Форматирует ответ калькулятора"""
    if not result.get("success"):
        return f"❌ Ошибка вычисления: {result.get('error', 'Неизвестная ошибка')}"
    
    expression = result.get("expression", "")
    calc_result = result.get("result", 0)
    return f"🧮 {expression} = {calc_result}"

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает сообщения от пользователя"""
    user_message = update.message.text
    
    if not user_message:
        await update.message.reply_text("Пожалуйста, отправьте текстовое сообщение.")
        return
    
    # Отправляем сообщение в OpenAI
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        assistant_message = response.choices[0].message.content
        
        # Пытаемся распарсить JSON из ответа LLM
        tool_call = None
        try:
            # Ищем JSON в ответе (может быть в markdown коде или просто в тексте)
            json_str = assistant_message
            
            # Убираем markdown код блоки, если есть
            if "```json" in json_str:
                json_start = json_str.find("```json") + 7
                json_end = json_str.find("```", json_start)
                if json_end != -1:
                    json_str = json_str[json_start:json_end].strip()
            elif "```" in json_str:
                json_start = json_str.find("```") + 3
                json_end = json_str.find("```", json_start)
                if json_end != -1:
                    json_str = json_str[json_start:json_end].strip()
            
            # Ищем JSON объект
            if "{" in json_str and "}" in json_str:
                json_start = json_str.find("{")
                json_end = json_str.rfind("}") + 1
                json_str = json_str[json_start:json_end]
                tool_call = json.loads(json_str)
        except (json.JSONDecodeError, ValueError) as e:
            # Если не удалось распарсить JSON, продолжаем без вызова инструмента
            pass
        
        # Если найден вызов инструмента, выполняем его
        if tool_call and "tool" in tool_call:
            tool_name = tool_call["tool"]
            arguments = tool_call.get("arguments", {})
            
            # Выполняем инструмент через MCP клиент
            result = mcp_client.execute_tool(tool_name, arguments)
            
            # Форматируем ответ в зависимости от инструмента
            if tool_name == "list_products":
                response_text = format_products_response(result)
            elif tool_name == "find_product":
                response_text = format_products_response(result)
            elif tool_name == "add_product":
                response_text = format_add_product_response(result)
            elif tool_name == "calculate":
                response_text = format_calculate_response(result)
            else:
                response_text = f"Результат: {json.dumps(result, ensure_ascii=False, indent=2)}"
        else:
            # Если инструмент не нужен, используем ответ LLM
            response_text = assistant_message
        
        await update.message.reply_text(response_text)
        
    except Exception as e:
        error_msg = f"❌ Произошла ошибка: {str(e)}"
        await update.message.reply_text(error_msg)
        print(f"Ошибка при обработке сообщения: {e}")

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает команду /start"""
    welcome_message = """👋 Привет! Я бот для работы с базой данных товаров.

Я могу помочь вам:
📦 Показать все товары
🔍 Найти товары по названию
➕ Добавить новый товар
🧮 Выполнить математические вычисления

Просто напишите мне, что вы хотите сделать, например:
• "покажи все товары"
• "найди чай"
• "добавь товар яблоки 120 фрукт"
• "сколько будет 2+2"

Начнём! 🚀"""
    
    await update.message.reply_text(welcome_message)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает команду /help"""
    help_message = """📚 Справка по использованию бота:

Команды:
/start - начать работу с ботом
/help - показать эту справку
/status - проверить статус подключения к MCP серверу

Примеры запросов:
• "покажи все товары" - получить список всех товаров
• "найди чай" - найти товары, содержащие "чай" в названии
• "добавь товар яблоки 120 фрукт" - добавить товар "яблоки" ценой 120 в категорию "фрукт"
• "сколько будет 2+2" - вычислить математическое выражение

Вы можете писать запросы обычным языком, бот поймёт! 😊"""
    
    await update.message.reply_text(help_message)

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Проверяет статус подключения к MCP серверу"""
    is_healthy = mcp_client.health_check()
    
    if is_healthy:
        status_message = "✅ MCP сервер доступен и работает"
    else:
        status_message = "❌ MCP сервер недоступен. Убедитесь, что сервер запущен на http://localhost:5000"
    
    await update.message.reply_text(status_message)

def main():
    """Запускает Telegram бота"""
    # Проверяем подключение к MCP серверу
    if not mcp_client.health_check():
        print("⚠️  ВНИМАНИЕ: MCP сервер недоступен!")
        print("   Убедитесь, что сервер запущен: python mcp_server/server.py")
        print("   Бот будет работать, но инструменты могут не функционировать.")
    else:
        print("✅ MCP сервер доступен")
    
    # Создаём приложение
    application = Application.builder().token(TELEGRAM_API_TOKEN).build()
    
    # Регистрируем обработчики
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("status", status_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("🤖 Telegram бот запущен!")
    print("   Используйте Ctrl+C для остановки")
    
    # Запускаем бота
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()

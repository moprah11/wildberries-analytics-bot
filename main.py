import asyncio
import logging
import time
import requests
from datetime import datetime, timezone, timedelta

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command


TG_TOKEN = "8621611887:AAFVsMJkSZpMZtqrPoTDpQIf12vVU9qJ1IA"
WB_API_KEY = "eyJhbGciOiJFUzI1NiIsImtpZCI6IjIwMjYwMzAydjEiLCJ0eXAiOiJKV1QifQ.eyJhY2MiOjMsImVudCI6MSwiZXhwIjoxNzkyMTEyODcyLCJmb3IiOiJzZWxmIiwiaWQiOiIwMTlkOTY2Ny1iNjlhLTczM2ItYjkzOC1lMGEyOTgxY2RmZGEiLCJpaWQiOjU1ODY0MDMwLCJvaWQiOjEyOTAxODMsInMiOjgxNjYyLCJzaWQiOiIxMDcxOTBhZS04ZWE3LTQxYjctYjlmOS0wOWI2NGE2NTc4OGUiLCJ0IjpmYWxzZSwidWlkIjo1NTg2NDAzMH0.CW2y_wpDq4QBrrQ4Q1LK5a6z9dnZtf_ZbkccvR3HQLUcUDuA2hHDP4T3NmLnGgoPhl7u15X1oBlz0Mx3sUgZ0A"

bot = Bot(token=TG_TOKEN)
dp = Dispatcher()

BASE_URL = "https://statistics-api.wildberries.ru"
HEADERS = {"Authorization": WB_API_KEY}

logging.basicConfig(level=logging.INFO)

cache = {}
cache_ttl = 60

def get_data(endpoint, days):
    cache_key = f"{endpoint}_{days}"

    if cache_key in cache:
        data, ts = cache[cache_key]
        if time.time() - ts < cache_ttl:
            print("⚡ CACHE HIT:", endpoint)
            return data

    date_from = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT00:00:00")

    url = f"{BASE_URL}{endpoint}"

    print(f"\n🚀 REQUEST: {endpoint}")
    print(f"📅 FROM: {date_from}")

    try:
        r = requests.get(url, headers=HEADERS, params={"dateFrom": date_from}, timeout=20)

        print("STATUS:", r.status_code)

        if r.status_code == 429:
            print("⛔ RATE LIMIT")
            time.sleep(5)
            return []

        if not r.ok:
            print("ERROR:", r.text[:200])
            return []

        data = r.json()

        print("ITEMS:", len(data) if isinstance(data, list) else 0)

        cache[cache_key] = (data, time.time())

        return data

    except Exception as e:
        print("ERROR:", e)
        return []

def calc_sales(sales):
    revenue = sum(item.get("priceWithDisc", 0) for item in sales)
    count = len(sales)
    avg = revenue / count if count else 0
    return revenue, count, avg


def calc_estimated_returns(orders, sales):
    return max(0, len(orders) - len(sales))

def build_report(days):
    orders = get_data("/api/v1/supplier/orders", days)

    time.sleep(1)

    sales = get_data("/api/v1/supplier/sales", days)

    orders_count = len(orders)
    revenue, sales_count, avg = calc_sales(sales)

    returns_est = calc_estimated_returns(orders, sales)

    conversion = (sales_count / orders_count * 100) if orders_count else 0

    commission_rate = 0.25
    profit = revenue * (1 - commission_rate)

    return (
        f"📊 Финансы WB\n\n"
        f"📦 Заказы: {orders_count}\n"
        f"💰 Выкупы: {sales_count}\n"
        f"↩️ Возвраты (оценка): {returns_est}\n"
        f"📉 Конверсия: {conversion:.2f}%\n\n"
        f"💵 Выручка: {revenue:,.0f} ₽\n"
        f"💸 Примерная прибыль: {profit:,.0f} ₽\n"
        f"🧾 Средний чек: {avg:,.0f} ₽"
    )


# ---------- TELEGRAM ----------
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "🚀 WB финансы бот\n\n"
        "Команды:\n"
        "/today\n"
        "/week\n"
        "/month"
    )


@dp.message(Command("today"))
async def today(message: types.Message):
    await message.answer(build_report(1))


@dp.message(Command("week"))
async def week(message: types.Message):
    await message.answer(build_report(7))


@dp.message(Command("month"))
async def month(message: types.Message):
    await message.answer(build_report(30))

async def main():
    print("BOT STARTED 🚀")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
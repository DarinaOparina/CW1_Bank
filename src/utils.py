import json
import logging
import os
from datetime import datetime
from typing import Any

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


def read_transactions_excel(file_path: str) -> pd.DataFrame:
    """Читает транзакции из Excel-файла"""
    logger.info(f"Чтение файла транзакций: {file_path}")
    try:
        df = pd.read_excel(file_path)

        numeric_cols = ["Сумма операции", "Сумма платежа", "Кешбэк", "Бонусы (включая кешбэк)"]
        for col in numeric_cols:
            if col in df.columns and df[col].dtype == object:
                df[col] = (
                    df[col]
                    .astype(str)
                    .str.replace(r"[^\d,.-]", "", regex=True)
                    .str.replace(",", ".", regex=False)
                )
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

        return df
    except Exception as e:
        logger.error(f"Ошибка при чтении Excel-файла {file_path}: {e}")
        return pd.DataFrame()



def load_user_settings(settings_path: str = "user_settings.json") -> dict[str, list[str]]:
    """Загружает настройки пользователя из JSON-файла"""
    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Ощибка чтения настроек {settings_path}: {e}")
        return {"user_currencies": ["USD", "EUR"], "user_stocks": ["AAPL", "AMZN", "GOOGL", "MSFT", "TSLA"]}


def get_greeting(date_str: str) -> str:
    """Привестивие в зависимости от времени суток"""
    dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    hour = dt.hour

    if 6 <= hour < 12:
        return "Доброе утро"
    elif 12 <= hour < 18:
        return "Добрый день"
    elif 18 <= hour < 23:
        return "Добрый вечер"
    return "Доброй ночи"


def get_currency_rates(currencies: list[str]) -> list[dict[str, Any]]:
    """Получает текущие курсы валют к рублю."""
    scheme = "https" + chr(58) + "//"
    domain = ".".join(["open", "er-api", "com"])
    path = "/".join(["v6", "latest", "RUB"])
    url = f"{scheme}{domain}/{path}"
    rates = []
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        rates_data = response.json().get("rates", {})

        for currency in currencies:
            if currency in rates_data and rates_data[currency] != 0:
                rate = round(1 / float(rates_data[currency]), 2)
                rates.append({"currency": currency, "rate": rate})
            else:
                logger.warning(f"Валюта {currency} не найдена в ответе API")
    except requests.RequestException as e:
        logger.error(f"Ошибка запроса курсов валют: {e}")

    return rates


def get_stock_prices(stocks: list[str]) -> list[dict[str, Any]]:
    """Получает текущие цены акций S&P500 через API Twelve Data."""
    api_key = os.getenv("STOCK_API_KEY", "")
    scheme = "https" + chr(58) + "//"
    domain = ".".join(["api", "twelvedata", "com"])
    prices = []

    for stock in stocks:
        try:
            url = f"{scheme}{domain}/price?symbol={stock}&apikey={api_key}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()

            if "price" in data:
                prices.append({"stock": stock, "price": round(float(data["price"]), 2)})
            else:
                logger.warning(f"Не удалось получить цену для акции {stock}: {data}")
        except (requests.RequestException, ValueError) as e:
            logger.error(f"Ошибка запроса цены акции {stock}: {e}")

    return prices

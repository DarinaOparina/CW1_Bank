import json
import logging
from datetime import datetime
from typing import Any

import pandas as pd

from src.utils import get_currency_rates, get_greeting, get_stock_prices, load_user_settings

logger = logging.getLogger(__name__)


def filter_by_month_range(df: pd.DataFrame, target_dt: datetime) -> pd.DataFrame:
    """Фильтрует транзакции с начала месяца по target-dt включительно"""
    df = df.copy()
    df["dt_parsed"] = pd.to_datetime(df["Дата операции"], format="%d.%m.%Y %H:%M:%S", errors="coerce")
    start_of_month = target_dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    mask = (df["dt_parsed"] >= start_of_month) & (df["dt_parsed"] <= target_dt)
    if "Статус" in df.columns:
        mask = mask & (df["Статус"] == "OK")

    return df.loc[mask]


def get_cards_summary(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Рассчитывает общую сумму расходов и кэшбэк 1% по каждой карте"""
    if df.empty or "Номер карты" not in df.columns:
        return []


    expenses = df[df["Сумма платежа"] < 0].copy()
    expenses["last_digits"] = expenses["Номер карты"].astype(str).str.replace("*", "", regex=False).str.strip()
    expenses = expenses[expenses["last_digits"].str.isdigit()]

    cards_list = []
    grouped = expenses.groupby("last_digits")["Сумма платежа"].sum()

    for last_digits, total_negative in grouped.items():
        total_spent = round(abs(float(total_negative)), 2)
        cashback = round(total_spent / 100, 2)
        cards_list.append(
        {
            "last_digits": str(last_digits),
            "total_spent": total_spent,
            "cashback": cashback
        }
    )

    return cards_list


def get_top_transactions(df: pd.DataFrame, top_n: int = 5) -> list[dict[str, Any]]:
    """Возвращает топ-N транзакций, отсортированных по убыванию поля amount"""
    if df.empty:
        return []

    sorted_df = df.sort_values(by="Сумма платежа", ascending=False).head(top_n)
    top_list = []

    for _, row in sorted_df.iterrows():
        date_formatted = row["dt_parsed"].strftime("%d.%m.%Y") if pd.notna(row["dt_parsed"]) else ""
        top_list.append(
            {
                "date": date_formatted,
                "amount": round(float(row["Сумма платежа"]), 2),
                "category": str(row.get("Категория", "")),
                "description": str(row.get("Описание", "")),
            }
        )

    return top_list


def main_page_view(date_str: str, transactions_df: pd.DataFrame) -> str:
    """Принимает дату YYYY-MM-DD HH:MM:SS и df"""
    logger.info(f"Формирование данных для главной страницы на дату: {date_str}")
    target_dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    filtered_df = filter_by_month_range(transactions_df, target_dt)

    settings = load_user_settings()
    currencies = get_currency_rates(settings.get("user_currencies", []))
    stocks = get_stock_prices(settings.get("user_stocks", []))

    result = {
        "greeting": get_greeting(date_str),
        "cards": get_cards_summary(filtered_df),
        "top_transactions": get_top_transactions(filtered_df, top_n=5),
        "currency_rates": currencies,
        "stock_prices": stocks,
    }

    return json.dumps(result, ensure_ascii=False, indent=4)

import functools
import logging
from datetime import datetime
from typing import Any, Callable, Optional

import pandas as pd

logger = logging.getLogger(__name__)


def report_to_file(filename: Optional[Any] = None) -> Callable:
    """Декоратор для записи результата функции-отчета (df) в JSON-файл"""

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> pd.DataFrame:
            result_df = func(*args, **kwargs)

            # Определяем имя файла
            if isinstance(filename, str):
                out_file = filename
            else:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                out_file = f"report_{func.__name__}_{timestamp}.json"

            try:
                if isinstance(result_df, pd.DataFrame):
                    result_df.to_json(out_file, orient="records", force_ascii=False, indent=4, date_format="iso")
                else:
                    with open(out_file, "w", encoding="utf-8") as f:
                        f.write(str(result_df))
                logger.info(f"Отчет успешно сохранен в файл: {out_file}")
            except Exception as e:
                logger.error(f"Ошибка при сохранении отчета в {out_file}: {e}")

            return result_df

        return wrapper

    # Если декоратор вызван без скобок: @report_to_file
    if callable(filename):
        func_arg = filename
        filename = None
        return decorator(func_arg)

    return decorator


@report_to_file
def spending_by_category(transactions: pd.DataFrame, category: str, date: Optional[str] = None) -> pd.DataFrame:
    """Возвращает DataFrame с тратами по заданной категории за последние три месяца от переданной даты,
    если не передана — берется текущая дата."""
    logger.info(f"Формирование отчета по категории '{category}' на дату {date or 'текущую'}")

    if date is None:
        end_date = datetime.now()
    else:
        try:
            end_date = datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            end_date = datetime.strptime(date, "%d.%m.%Y")

    start_date = end_date - pd.DateOffset(months=3)

    df = transactions.copy()
    df["dt_parsed"] = pd.to_datetime(df["Дата операции"], format="%d.%m.%Y %H:%M:%S", errors="coerce")

    mask = (
        (df["dt_parsed"] >= start_date)
        & (df["dt_parsed"] <= end_date)
        & (df["Категория"].astype(str).str.lower() == category.strip().lower())
        & (df["Сумма платежа"] < 0)
    )

    if "Статус" in df.columns:
        mask = mask & (df["Статус"] == "OK")

    filtered_df = df.loc[mask].drop(columns=["dt_parsed"])
    return filtered_df

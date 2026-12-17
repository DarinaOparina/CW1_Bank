import pandas as pd

from src.reports import spending_by_category
from src.services import simple_search
from src.utils import read_transactions_excel
from src.views import main_page_view


def main() -> None:
    df = read_transactions_excel("data/operations.xls")
    if df.empty:
        return


    print("=== ГЛАВНАЯ СТРАНИЦА ===")
    print(main_page_view("2021-12-21 15:30:00", df))


    print("\n=== ПРОСТОЙ ПОИСК ===")
    records = df.where(pd.notnull(df), None).to_dict(orient="records")
    print(simple_search("Лента",records))


    print("\n=== ТРАТЫ ПО КАТЕГОРИИ ===")
    report_df = spending_by_category(df, "Супермаркеты", "2021-12-21")
    print(report_df[["Дата операции", "Категория", "Сумма платежа", "Описание"]].head())


if __name__ == "__main__":
    main()

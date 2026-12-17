import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


def simple_search(query: str, transactions: list[dict[str, Any]]) -> str:
    """Ищет транзакции, содержащие строку query в описании или категории (без учета регистра) и
    возвращает JSON-строку с найденными транзакциями"""
    logger.info(f"Запуск простого поиска по запросу: '{query}'")
    if not query or not transactions:
        return json.dumps([], ensure_ascii=False, indent=4)

    query_lower = query.strip().lower()

    matched_transactions = list(
        filter(
            lambda tx: query_lower in str(tx.get("Описание", "")).lower()
            or query_lower in str(tx.get("Категория", "")).lower(),
            transactions,
        )
    )

    logger.info(f"Найдено транзакций: {len(matched_transactions)}")
    return json.dumps(matched_transactions, ensure_ascii=False, indent=4, default=str)

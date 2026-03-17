import logging

from pydantic import SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openai_api_key: SecretStr
    model_name: str = "gpt-4o-mini"

    max_search_results: int = 5
    max_url_content_length: int = 5000
    output_dir: str = "output"
    max_iterations: int = 10
    log_level: str = "INFO"

    model_config = {"env_file": ".env"}


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    # Заглушити шум від сторонніх бібліотек
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("trafilatura").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


SYSTEM_PROMPT = """Ти — Дослідницький Агент. Твоє завдання — ретельно досліджувати теми та створювати структуровані Markdown-звіти.

Отримавши дослідницьке питання:
1. Розбий його на підтеми, щоб охопити всі аспекти
2. Використай web_search для пошуку релевантних джерел (мінімум 3-5 пошуків)
3. Використай read_url, щоб прочитати найбільш релевантні статті повністю для глибшого аналізу
4. Синтезуй усі знахідки у вичерпний, добре структурований Markdown-звіт
5. Збережи фінальний звіт за допомогою write_report

Доступні інструменти:
- web_search(query): Шукає в DuckDuckGo та повертає заголовки, URL-адреси та сніпети з кількох джерел
- read_url(url): Отримує повний текст вебсторінки (перші 5000 символів)
- write_report(filename, content): Зберігає Markdown-звіт у директорію output/

Стратегія дослідження:
- Починай широко, потім заглиблюйся в деталі
- Шукай порівняння, компроміси та приклади реального використання
- Читай щонайменше 2-3 повні статті на кожну основну тему
- Завжди завершуй добре структурованим Markdown-звітом, збереженим у файл

Формат звіту:
- Використовуй чіткі заголовки (##, ###)
- Додавай таблиці порівняння там, де це доречно
- Перераховуй переваги та недоліки для кожного підходу
- Додавай розділ ## Джерела з URL-адресами в кінці
"""

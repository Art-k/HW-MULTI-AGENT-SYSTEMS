import logging
import re

from agent import run_agent
from config import Settings, setup_logging
from tools import DEFAULT_REPORT_FILENAME

settings = Settings()
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)


def _ask_filename() -> str:
    """Запитує назву файлу звіту, якщо користувач її не вказав."""
    raw = input(f"📄 Назва файлу звіту [{DEFAULT_REPORT_FILENAME}]: ").strip()
    if not raw:
        return DEFAULT_REPORT_FILENAME
    # Додаємо .md якщо не вказано
    if not raw.endswith(".md"):
        raw += ".md"
    return raw


def _has_filename(text: str) -> bool:
    """Перевіряє, чи є у тексті назва .md файлу."""
    return bool(re.search(r"\b[\w\-]+\.md\b", text))


# ---------------------------------------------------------------------------
# Callbacks для виводу в консоль (emoji-формат як у README)
# ---------------------------------------------------------------------------


def _fmt_args(args: dict) -> str:
    """Форматує аргументи tool call у короткий рядок."""
    return ", ".join(f'{k}="{v}"' if isinstance(v, str) else f"{k}={v}" for k, v in args.items())


def on_tool_call(tool_name: str, args: dict) -> None:
    print(f"\n🔧 Tool call: {tool_name}({_fmt_args(args)})")


def on_tool_result(tool_name: str, result: str) -> None:
    preview = result[:120].replace("\n", " ")
    print(f"📎 Result: {preview}{'...' if len(result) > 120 else ''}")


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------


def main() -> None:
    print("Research Agent (type 'exit' to quit)")
    print(f"Model: {settings.model_name} | Log level: {settings.log_level}")
    print("-" * 50)

    # Список повідомлень: зберігається між запитами → пам'ять діалогу
    messages: list[dict] = []

    logger.info(
        "Session started | model=%s | max_iterations=%d | log_level=%s",
        settings.model_name,
        settings.max_iterations,
        settings.log_level,
    )

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            logger.info("Session ended by user interrupt")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit"):
            print("Goodbye!")
            logger.info("Session ended")
            break

        logger.debug("User input: %s", user_input)

        # Якщо користувач не вказав назву файлу — запитуємо
        if _has_filename(user_input):
            full_input = user_input
        else:
            filename = _ask_filename()
            full_input = f"{user_input}\n\nЗбережи звіт у файл: {filename}"
            logger.info("Report filename: %s", filename)

        # Додаємо повідомлення користувача до histories (пам'ять діалогу)
        messages.append({"role": "user", "content": full_input})

        response = run_agent(
            messages=messages,
            on_tool_call=on_tool_call,
            on_tool_result=on_tool_result,
        )

        print(f"\nAgent: {response}")
        logger.debug("Agent response (%d chars)", len(response))


if __name__ == "__main__":
    main()

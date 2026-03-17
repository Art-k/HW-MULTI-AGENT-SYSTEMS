import json
import logging
from typing import Callable

from openai import OpenAI

from config import SYSTEM_PROMPT, Settings
from tools import TOOLS_MAP, TOOLS_SCHEMA

settings = Settings()
logger = logging.getLogger(__name__)

client = OpenAI(api_key=settings.openai_api_key.get_secret_value())


def run_agent(
    messages: list[dict],
    on_tool_call: Callable[[str, dict], None] | None = None,
    on_tool_result: Callable[[str, str], None] | None = None,
) -> str:
    """
    Власний ReAct loop без create_react_agent / AgentExecutor.

    Параметри:
        messages       — список повідомлень діалогу (мутується: нові кроки додаються in-place)
        on_tool_call   — callback(tool_name, args) — викликається перед виконанням кожного tool
        on_tool_result — callback(tool_name, result) — викликається після отримання результату

    Повертає рядок з фінальною відповіддю агента.
    """
    for iteration in range(1, settings.max_iterations + 1):
        logger.info("ReAct iteration %d / %d", iteration, settings.max_iterations)

        # ── 1. Відправляємо запит до LLM ─────────────────────────────────────
        response = client.chat.completions.create(
            model=settings.model_name,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto",
        )

        msg = response.choices[0].message
        logger.debug("LLM response: finish_reason=%s", response.choices[0].finish_reason)

        # ── 2. Зберігаємо відповідь асистента у histories ────────────────────
        assistant_message: dict = {"role": "assistant", "content": msg.content or ""}
        if msg.tool_calls:
            assistant_message["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in msg.tool_calls
            ]
        messages.append(assistant_message)

        # ── 3. Якщо немає tool calls — повертаємо фінальну відповідь ─────────
        if not msg.tool_calls:
            final = msg.content or ""
            logger.info("Agent finished after %d iteration(s)", iteration)
            return final

        # ── 4. Виконуємо кожен tool call та додаємо результати ───────────────
        for tc in msg.tool_calls:
            tool_name = tc.function.name
            try:
                args = json.loads(tc.function.arguments)
            except json.JSONDecodeError as e:
                logger.error("Failed to parse tool arguments for '%s': %s", tool_name, e)
                args = {}

            logger.info("Calling tool: %s | args: %s", tool_name, args)

            # Викликаємо зовнішній callback (для виводу в консоль з emoji)
            if on_tool_call:
                on_tool_call(tool_name, args)

            # Виконуємо tool (помилки не крашать агента)
            func = TOOLS_MAP.get(tool_name)
            if func is None:
                result = f"Error: unknown tool '{tool_name}'"
                logger.error("Unknown tool requested: '%s'", tool_name)
            else:
                try:
                    result = func(**args)
                except Exception as e:
                    result = f"Tool error: {e}"
                    logger.error("Tool '%s' raised an exception: %s", tool_name, e)

            logger.debug("Tool '%s' result (first 200 chars): %s", tool_name, str(result)[:200])

            # Викликаємо зовнішній callback з результатом
            if on_tool_result:
                on_tool_result(tool_name, result)

            # Додаємо результат до messages
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                }
            )

    # ── 5. Ліміт ітерацій вичерпано ──────────────────────────────────────────
    logger.warning("Max iterations (%d) reached without final response", settings.max_iterations)
    return f"⚠️ Досягнуто ліміт ітерацій ({settings.max_iterations}). Спробуйте уточнити запит."

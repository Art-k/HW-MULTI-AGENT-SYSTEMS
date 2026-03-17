import logging
import uuid

from agent import agent, settings
from config import setup_logging

setup_logging(settings.log_level)
logger = logging.getLogger(__name__)


def main():
    print("Research Agent (type 'exit' to quit)")
    print("-" * 40)

    thread_id = str(uuid.uuid4())
    logger.info("Session started (thread_id=%s, model=%s, log_level=%s)",
                thread_id, settings.model_name, settings.log_level)

    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": settings.max_iterations * 3,
    }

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

        for chunk in agent.stream(
            {"messages": [("user", user_input)]},
            config=config,
        ):
            if "tools" in chunk:
                for msg in chunk["tools"].get("messages", []):
                    logger.debug("Tool result: %s", str(msg.content)[:200])

            if "agent" in chunk and "messages" in chunk["agent"]:
                for msg in chunk["agent"]["messages"]:
                    if hasattr(msg, "tool_calls") and msg.tool_calls:
                        for tc in msg.tool_calls:
                            logger.info(
                                "Agent calling tool: %s(%s)",
                                tc["name"],
                                ", ".join(f"{k}={repr(v)[:60]}" for k, v in tc["args"].items()),
                            )
                    if hasattr(msg, "content") and msg.content:
                        print(f"\nAgent: {msg.content}")
                        logger.debug("Agent final response (%d chars)", len(msg.content))


if __name__ == "__main__":
    main()

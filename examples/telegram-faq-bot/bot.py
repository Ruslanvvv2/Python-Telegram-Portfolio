import os
import logging

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

FAQ = {
    "цена": "Стоимость зависит от задачи. Напишите, что именно вам нужно.",
    "сроки": "Сроки согласовываются после обсуждения требований.",
    "заказ": "Опишите задачу, необходимые функции и желаемый результат.",
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Здравствуйте! Я демонстрационный бот поддержки.\n"
        "Напишите вопрос или используйте /help."
    )


async def help_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    await update.message.reply_text(
        "Я могу ответить на вопросы о цене, сроках и оформлении заказа.\n"
        "Например: «Какая цена?»"
    )


async def answer_question(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    message = update.message.text.lower()

    for keyword, answer in FAQ.items():
        if keyword in message:
            await update.message.reply_text(answer)
            return

    await update.message.reply_text(
        "Пока не нашёл ответ на этот вопрос. "
        "Оставьте сообщение, и менеджер сможет вам ответить."
    )


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError(
            "Укажите токен в переменной окружения TELEGRAM_BOT_TOKEN."
        )

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer_question))
    app.run_polling()


if __name__ == "__main__":
    main()

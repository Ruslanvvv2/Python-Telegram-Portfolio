import logging
import os
from uuid import uuid4

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Update,
)
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    PreCheckoutQueryHandler,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Цены указаны в Telegram Stars (XTR), а не в рублях.
PRODUCTS = {
    "guide": {"name": "Цифровой гайд", "description": "Демонстрационный цифровой материал", "stars": 25},
    "template": {"name": "Набор шаблонов", "description": "Демонстрационный набор файлов", "stars": 50},
}


def catalog_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            f"{item['name']} — {item['stars']} ⭐",
            callback_data=f"buy:{product_id}",
        )]
        for product_id, item in PRODUCTS.items()
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Привет! Это пример Telegram-бота с оплатой цифровых товаров через Telegram Stars.\n"
        "Выберите товар:",
        reply_markup=catalog_keyboard(),
    )


async def buy_product(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    product_id = (query.data or "").split(":", 1)[-1]
    product = PRODUCTS.get(product_id)
    if not product:
        await query.edit_message_text("Товар не найден. Отправьте /start.")
        return

    payload = f"stars-order:{uuid4().hex}"
    context.user_data["pending_payload"] = payload
    context.user_data["pending_product"] = product_id

    await context.bot.send_invoice(
        chat_id=query.message.chat_id,
        title=product["name"],
        description=product["description"],
        payload=payload,
        provider_token="",  # Для Telegram Stars оставляется пустым.
        currency="XTR",
        prices=[LabeledPrice(label=product["name"], amount=product["stars"])],
    )


async def precheckout(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.pre_checkout_query
    expected_payload = context.user_data.get("pending_payload")
    product_id = context.user_data.get("pending_product")
    product = PRODUCTS.get(product_id)

    valid = (
        product is not None
        and expected_payload == query.invoice_payload
        and query.currency == "XTR"
        and query.total_amount == product["stars"]
    )
    await query.answer(
        ok=valid,
        error_message=None if valid else "Не удалось проверить заказ. Попробуйте оформить его заново.",
    )


async def successful_payment(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    payment = update.message.successful_payment
    product_id = context.user_data.get("pending_product")
    product = PRODUCTS.get(product_id)

    # Дополнительная проверка платежа перед выдачей цифрового товара.
    if (
        not product
        or payment.invoice_payload != context.user_data.get("pending_payload")
        or payment.currency != "XTR"
        or payment.total_amount != product["stars"]
    ):
        logger.error("Получен платёж с неожиданными параметрами: %s", payment)
        await update.message.reply_text(
            "Платёж получен, но заказ требует проверки администратором."
        )
        return

    order_id = uuid4().hex[:8].upper()
    await update.message.reply_text(
        f"✅ Оплата прошла успешно!\n"
        f"Заказ: {order_id}\n"
        f"Товар: {product['name']}\n"
        f"Сумма: {payment.total_amount} ⭐\n\n"
        "Это демонстрационный проект: автоматическая выдача товара не подключена."
    )

    admin_chat_id = os.getenv("ADMIN_CHAT_ID")
    if admin_chat_id:
        try:
            await context.bot.send_message(
                chat_id=int(admin_chat_id),
                message_thread_id=(int(os.getenv("ADMIN_TOPIC_ID")) if os.getenv("ADMIN_TOPIC_ID") else None),
                text=(
                    f"Новая оплата Stars! Заказ {order_id}\n"
                    f"Товар: {product['name']}\n"
                    f"Сумма: {payment.total_amount} ⭐\n"
                    f"Покупатель ID: {update.effective_user.id}\n"
                    f"Telegram charge ID: {payment.telegram_payment_charge_id}"
                ),
            )
        except (ValueError, Exception):
            logger.exception("Не удалось отправить уведомление администратору")

    context.user_data.pop("pending_payload", None)
    context.user_data.pop("pending_product", None)


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("Укажите TELEGRAM_BOT_TOKEN в переменных окружения.")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buy_product, pattern=r"^buy:"))
    app.add_handler(PreCheckoutQueryHandler(precheckout))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment))
    app.run_polling()


if __name__ == "__main__":
    main()

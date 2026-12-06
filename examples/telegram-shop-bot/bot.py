import logging
import os
from collections import defaultdict
from uuid import uuid4

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Демонстрационные товары и цены. Замените их на товары своего магазина.
PRODUCTS = {
    "mug": {"name": "Кружка", "price": 450, "description": "Керамическая кружка"},
    "tshirt": {"name": "Футболка", "price": 1200, "description": "Хлопковая футболка"},
    "notebook": {"name": "Блокнот", "price": 300, "description": "Блокнот в линейку"},
}


def money(amount: int) -> str:
    return f"{amount:,}".replace(",", " ") + " ₽"


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛍 Каталог", callback_data="catalog")],
        [InlineKeyboardButton("🧺 Корзина", callback_data="cart")],
    ])


def catalog_keyboard() -> InlineKeyboardMarkup:
    rows = []
    for product_id, product in PRODUCTS.items():
        rows.append([
            InlineKeyboardButton(
                f"{product['name']} — {money(product['price'])}",
                callback_data=f"add:{product_id}",
            )
        ])
    rows.append([InlineKeyboardButton("🧺 Открыть корзину", callback_data="cart")])
    rows.append([InlineKeyboardButton("⬅️ В меню", callback_data="menu")])
    return InlineKeyboardMarkup(rows)


def cart_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Оформить заказ", callback_data="checkout")],
        [InlineKeyboardButton("🗑 Очистить корзину", callback_data="clear")],
        [InlineKeyboardButton("🛍 Продолжить покупки", callback_data="catalog")],
        [InlineKeyboardButton("⬅️ В меню", callback_data="menu")],
    ])


def get_cart(context: ContextTypes.DEFAULT_TYPE) -> dict:
    return context.user_data.setdefault("cart", defaultdict(int))


def render_cart(cart: dict) -> tuple[str, int]:
    lines = ["🧺 Ваша корзина:"]
    total = 0

    for product_id, quantity in cart.items():
        product = PRODUCTS.get(product_id)
        if not product or quantity <= 0:
            continue
        subtotal = product["price"] * quantity
        total += subtotal
        lines.append(
            f"• {product['name']} × {quantity} — {money(subtotal)}"
        )

    if total == 0:
        lines.append("Корзина пока пустая.")
    else:
        lines.append(f"\nИтого: {money(total)}")

    return "\n".join(lines), total


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Добро пожаловать в демонстрационный магазин!\n"
        "Выберите действие:",
        reply_markup=main_keyboard(),
    )


async def handle_button(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data or ""

    if data == "menu":
        await query.edit_message_text(
            "Главное меню:", reply_markup=main_keyboard()
        )
        return

    if data == "catalog":
        description = ["🛍 Каталог товаров:\n"]
        for product in PRODUCTS.values():
            description.append(
                f"**{product['name']}** — {money(product['price'])}\n"
                f"{product['description']}\n"
            )
        await query.edit_message_text(
            "\n".join(description),
            parse_mode="Markdown",
            reply_markup=catalog_keyboard(),
        )
        return

    if data.startswith("add:"):
        product_id = data.split(":", 1)[1]
        if product_id not in PRODUCTS:
            await query.edit_message_text("Товар не найден.")
            return
        cart = get_cart(context)
        cart[product_id] += 1
        await query.edit_message_text(
            f"Добавлено в корзину: {PRODUCTS[product_id]['name']}.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🧺 Перейти в корзину", callback_data="cart")],
                [InlineKeyboardButton("🛍 Вернуться в каталог", callback_data="catalog")],
            ]),
        )
        return

    if data == "cart":
        cart_text, _ = render_cart(get_cart(context))
        await query.edit_message_text(cart_text, reply_markup=cart_keyboard())
        return

    if data == "clear":
        context.user_data["cart"] = defaultdict(int)
        await query.edit_message_text(
            "Корзина очищена.", reply_markup=main_keyboard()
        )
        return

    if data == "checkout":
        cart = get_cart(context)
        cart_text, total = render_cart(cart)
        if total <= 0:
            await query.edit_message_text(
                "Корзина пуста. Сначала добавьте товары.",
                reply_markup=main_keyboard(),
            )
            return

        order_id = uuid4().hex[:8].upper()
        user = query.from_user
        username = f"@{user.username}" if user.username else "не указан"
        order_text = (
            f"🆕 Демонстрационный заказ №{order_id}\n"
            f"Покупатель: {user.full_name}\n"
            f"Telegram: {username}\n"
            f"ID: {user.id}\n\n"
            f"{cart_text}"
        )

        admin_chat_id = os.getenv("ADMIN_CHAT_ID")
        if admin_chat_id:
            try:
                await context.bot.send_message(
                    chat_id=int(admin_chat_id), text=order_text
                )
            except (ValueError, Exception):
                logger.exception("Не удалось отправить уведомление администратору")

        context.user_data["cart"] = defaultdict(int)
        await query.edit_message_text(
            f"✅ Заказ №{order_id} сформирован!\n"
            "Это демонстрационный пример: реальная оплата и доставка "
            "не подключены. Для завершения покупки свяжитесь с менеджером.",
            reply_markup=main_keyboard(),
        )
        return


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError(
            "Укажите токен в переменной окружения TELEGRAM_BOT_TOKEN."
        )

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_button))
    app.run_polling()


if __name__ == "__main__":
    main()

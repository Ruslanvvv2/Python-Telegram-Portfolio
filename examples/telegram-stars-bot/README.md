# Telegram-бот с оплатой через Telegram Stars

Демонстрационный пример оплаты цифровых товаров через Telegram Stars (валюта платежей `XTR`).

## Возможности

- Каталог цифровых товаров с ценами в Stars.
- Выставление счёта через Telegram Bot API.
- Проверка заказа в обработчике предварительной оплаты.
- Подтверждение успешного платежа.
- Уведомление администратора (необязательно), в том числе в выбранную тему Telegram-группы (Topics).

## Требования

- Python 3.10+
- Токен бота от [@BotFather](https://t.me/BotFather)
- Актуальная версия библиотеки python-telegram-bot

## Установка и запуск

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

Linux/macOS:
```bash
export TELEGRAM_BOT_TOKEN="ваш_токен"
export ADMIN_CHAT_ID="ваш_chat_id"  # необязательно\nexport ADMIN_TOPIC_ID="id_темы"  # необязательно, для группы с темами
python bot.py
```

Windows PowerShell:
```powershell
$env:TELEGRAM_BOT_TOKEN="ваш_токен"
$env:ADMIN_CHAT_ID="ваш_chat_id"  # необязательно\n$env:ADMIN_TOPIC_ID="id_темы"  # необязательно, для группы с темами
python bot.py
```

## Важно

- Для Telegram Stars используется валюта `XTR` и пустой `provider_token`.
- Цены в примере условные, указаны в Stars.
- Пример подтверждает оплату и отправляет уведомление, но **не выдаёт цифровой товар автоматически**.
- Для реального магазина необходимо добавить хранение заказов в базе данных, надёжную привязку платежа к заказу, механизм выдачи товара и обработку возвратов через Telegram Bot API.
- Не храните токен бота в исходном коде и не публикуйте его.

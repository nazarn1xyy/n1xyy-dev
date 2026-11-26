"""
Telegram рассылка по группам через Pyrogram (userbot).
Вход через QR-код — без номера телефона и кодов.

Установка: pip install pyrogram qrcode
Запуск:    python bot.py
"""

import asyncio
import base64
import os
import random
import time

# Python 3.14: нужно создать event loop до импорта Pyrogram
try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

from pyrogram import Client
from pyrogram.raw.functions.auth import ExportLoginToken
from pyrogram.raw.types.auth import LoginToken, LoginTokenMigrateTo, LoginTokenSuccess
from pyrogram.errors import (
    FloodWait,
    ChatWriteForbidden,
    ChannelPrivate,
    PeerIdInvalid,
    SlowmodeWait,
    UserBannedInChannel,
    SessionPasswordNeeded,
)

# ─────────────────────────────────────────────
#  НАСТРОЙКИ
# ─────────────────────────────────────────────

API_ID   = 28262165
API_HASH = "4a6f26e6b4afa8136a05f59a682c099c"

SESSION_NAME = "broadcast_session"

# Задержка между сообщениями (чтобы не забанили за флуд)
DELAY_MIN = 3
DELAY_MAX = 6

# Пауза по умолчанию для групп, которых нет в GROUP_LIMITS (сек)
DEFAULT_LIMIT = 20  # 20 секунд

# ─────────────────────────────────────────────
#  ТЕКСТ РАССЫЛКИ
# ─────────────────────────────────────────────

MESSAGE = """#WTS 
Ищу проекты по веб и мобайл разработке. Делаю под ключ:

— Лендинги
— Мобильные приложения
— Сайты-визитки
— Интернет-магазины

Есть опыт с реальными клиентами, небольшие сроки и цены. Есть задача? Расскажите — предложу решение. Есть портфолио."""

# ─────────────────────────────────────────────
#  СПИСОК ГРУПП
# ─────────────────────────────────────────────

GROUPS = [
    "@otc_service_ban",
    "@ERRORverification",
    "@tvrn_otc",
    "@JaredAdminchat2",
    "@JaredAdminChat",
    -1001971294278,
    "@garant_chatik",
    "@otcukraine",
    "@uaotc",
    "@otc_market_ukraine",
    "@otcmarketua",
    "@otcinthewrld",
    "@otc_alexandrio",
]

# Индивидуальные лимиты (в секундах)
GROUP_LIMITS = {
    "@otc_service_ban": 60 * 60,  # 60 минут
    "@ERRORverification": 60 * 60,  # 60 минут
    -1001971294278: 15 * 60,  # 15 минут
    "@JaredAdminchat2": 20,   # 20 секунд
    "@JaredAdminChat": 20,    # 20 секунд
    "@garant_chatik": 20,     # 20 секунд
}


# ─────────────────────────────────────────────
#  QR-ВХОД
# ─────────────────────────────────────────────

async def qr_login() -> bool:
    """Авторизация через QR-код в терминале."""
    try:
        import qrcode
    except ImportError:
        print("❌ Установи qrcode: pip install qrcode")
        return False

    app = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH)
    await app.connect()

    print()
    print("═" * 50)
    print("  📱 QR-ВХОД В TELEGRAM")
    print("═" * 50)
    print("  1. Откройте Telegram на телефоне")
    print("  2. Настройки → Устройства → Подключить устройство")
    print("  3. Наведите камеру на QR-код ниже")
    print("═" * 50)
    print()

    while True:
        try:
            r = await app.invoke(
                ExportLoginToken(
                    api_id=API_ID,
                    api_hash=API_HASH,
                    except_ids=[]
                )
            )
        except Exception as e:
            print(f"⚠️  Ошибка запроса токена: {e}")
            await asyncio.sleep(3)
            continue

        # Успешный вход
        if isinstance(r, LoginTokenSuccess):
            user = r.authorization.user
            await app.storage.user_id(user.id)
            await app.storage.is_bot(False)
            print(f"\n✅ Вход выполнен: {user.first_name}")
            await app.disconnect()
            return True

        # Миграция DC (редкий случай)
        if isinstance(r, LoginTokenMigrateTo):
            print("⚠️  Требуется миграция DC — попробуйте ещё раз")
            await app.disconnect()
            return False

        # Получен токен — показываем QR
        if isinstance(r, LoginToken):
            token_b64 = base64.urlsafe_b64encode(r.token).decode().rstrip("=")
            url = f"tg://login?token={token_b64}"

            # Очистить терминал и показать QR
            os.system("clear" if os.name != "nt" else "cls")

            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=1,
                border=2,
            )
            qr.add_data(url)
            qr.make(fit=True)
            qr.print_ascii(invert=True)

            print()
            print("📱 Отсканируйте QR-код в Telegram:")
            print("   Настройки → Устройства → Подключить устройство")
            print("   ⏳ Жду сканирования...\n")

            # Поллим каждые 2 секунды до истечения токена
            expires_in = max(r.expires - int(time.time()), 10)
            polls = expires_in // 2

            for _ in range(polls):
                await asyncio.sleep(2)
                try:
                    r2 = await app.invoke(
                        ExportLoginToken(
                            api_id=API_ID,
                            api_hash=API_HASH,
                            except_ids=[]
                        )
                    )
                    if isinstance(r2, LoginTokenSuccess):
                        user = r2.authorization.user
                        await app.storage.user_id(user.id)
                        await app.storage.is_bot(False)
                        print(f"\n✅ Вход выполнен: {user.first_name}")
                        await app.disconnect()
                        return True
                except SessionPasswordNeeded:
                    print("\n🔒 Аккаунт защищен двухэтапной аутентификацией (2FA).")
                    pwd = input("🔑 Введите пароль 2FA: ").strip()
                    try:
                        await app.check_password(pwd)
                        me = await app.get_me()
                        print(f"\n✅ Вход выполнен: {me.first_name}")
                        await app.disconnect()
                        return True
                    except Exception as e:
                        print(f"❌ Ошибка пароля: {e}")
                        await app.disconnect()
                        return False
                except Exception:
                    pass

            # Токен истёк — генерируем новый (цикл продолжится)
            print("🔄 Токен истёк, генерирую новый QR...")
            continue


# ─────────────────────────────────────────────
#  РАССЫЛКА
# ─────────────────────────────────────────────

async def send_to_group(client: Client, group: str, index: int, total: int) -> bool:
    try:
        target = group
        
        # Если это пригласительная ссылка
        if group.startswith("https://t.me/+") or group.startswith("https://t.me/joinchat/"):
            try:
                chat = await client.join_chat(group)
                target = chat.id
            except Exception as e:
                if "USER_ALREADY_PARTICIPANT" in str(e):
                    # Если уже участник, попробуем достать хэш и поискать
                    pass
                else:
                    print(f"[{index}/{total}] ❌ Не удалось зайти по ссылке {group}: {e}")
                    return False

        await client.send_message(target, MESSAGE)
        print(f"[{index}/{total}] ✅ Отправлено → {group}")
        return True

    except FloodWait as e:
        print(f"[{index}/{total}] ⏳ FloodWait {e.value}s → жду...")
        await asyncio.sleep(e.value + 5)
        try:
            await client.send_message(group, MESSAGE)
            print(f"[{index}/{total}] ✅ Отправлено (retry) → {group}")
            return True
        except Exception as retry_err:
            print(f"[{index}/{total}] ❌ Retry провалился → {group}: {retry_err}")
            return False

    except SlowmodeWait as e:
        print(f"[{index}/{total}] 🐢 SlowMode {e.value}s → пропускаю {group}")
        return False

    except ChatWriteForbidden:
        print(f"[{index}/{total}] 🚫 Нет прав писать → {group}")
        return False

    except UserBannedInChannel:
        print(f"[{index}/{total}] 🔨 Забанен → {group}")
        return False

    except ChannelPrivate:
        print(f"[{index}/{total}] 🔒 Приватная группа → {group}")
        return False

    except PeerIdInvalid:
        print(f"[{index}/{total}] ❓ Неверный ID/username → {group}")
        return False

    except Exception as e:
        print(f"[{index}/{total}] ⚠️  Ошибка → {group}: {e}")
        return False


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────

async def main():
    if not GROUPS:
        print("❌ Список GROUPS пуст — добавь группы!")
        return

    session_file = f"{SESSION_NAME}.session"

    # Если сессии нет — QR-вход
    if not os.path.exists(session_file):
        ok = await qr_login()
        if not ok:
            return

    # Запускаем клиент с сохранённой сессией
    app = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH)
    await app.start()

    me = await app.get_me()
    print()
    print("═" * 50)
    print("  📡 OTC Auto-Broadcast")
    print("═" * 50)
    print(f"  Аккаунт: {me.first_name} (@{me.username or me.id})")
    print(f"  Групп:   {len(GROUPS)}")
    print("═" * 50)
    print()

    print("  🚀 Рассылка запущена в асинхронном режиме.")
    print("  Для остановки нажми Ctrl+C")
    print("═" * 50)
    print()

    total = len(GROUPS)
    last_sent_time = {g: 0 for g in GROUPS}

    while True:
        sent_any = False
        
        for i, group in enumerate(GROUPS, start=1):
            now = time.time()
            limit = GROUP_LIMITS.get(group, DEFAULT_LIMIT)
            
            if now - last_sent_time[group] >= limit:
                ok = await send_to_group(app, group, i, total)
                
                # Обновляем время даже при ошибке, чтобы не спамить попытками
                last_sent_time[group] = time.time()
                sent_any = True

                # Пауза между ЛЮБЫМИ отправками, чтобы телеграм не дал флуд-бан
                delay = random.randint(DELAY_MIN, DELAY_MAX)
                print(f"   ⏱  Остываю {delay}s...\n")
                await asyncio.sleep(delay)

        if not sent_any:
            # Если никому писать не надо, просто спим 1 секунду и проверяем заново
            await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
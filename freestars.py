import telebot
import json
import os
import time
from telebot import types

# ===== НАСТРОЙКИ =====
TOKEN = "8290453625:AAGH3AVWhvIvj882OTPwBw78z980Cn83Fgw"
ADMIN_ID = 7994514495
INVITE_REWARD = 10
STAR_PRICE = 100
STAR_VALUE = 15
DATA_FILE = "users.json"

CHANNEL_1 = "@xackerauctions"
CHANNEL_2 = "@Lion_Gifts"

OWNER_USERNAME = "@xacker_019"  # сюда вставь username владельца
SUPPORT_ADMIN_USERNAME = "@oldarsi"  # сюда вставь username админа

bot = telebot.TeleBot(TOKEN)

# ===== ДАННЫЕ =====
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r") as f:
        users = json.load(f)
else:
    users = {}

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(users, f)

# ===== ПРОВЕРКА ПОДПИСКИ =====
def is_subscribed(user_id):
    try:
        sub1 = bot.get_chat_member(CHANNEL_1, user_id)
        sub2 = bot.get_chat_member(CHANNEL_2, user_id)
        return (sub1.status in ["member", "administrator", "creator"]) and \
               (sub2.status in ["member", "administrator", "creator"])
    except:
        return False

# ===== СОЗДАНИЕ ПОЛЬЗОВАТЕЛЯ =====
def ensure_user(uid, name):
    if uid not in users:
        users[uid] = {
            "balance": 0,
            "invited": [],       # список словарей {"id": "...", "active": True/False}
            "name": name,
            "pending_ref": None
        }
        save_data()

# ===== ПРОВЕРКА РЕФЕРАЛОВ НА СТАТУС =====
def check_referrals(uid):
    changed = False
    for ref in users[uid]["invited"]:
        ref_id = ref["id"]
        sub = is_subscribed(int(ref_id))
        if ref["active"] and not sub:
            ref["active"] = False
            users[uid]["balance"] -= INVITE_REWARD
            bot.send_message(uid, f"⚠️ Ваш реферал {users[ref_id]['name']} отписался от каналов. -{INVITE_REWARD} монет.")
            changed = True
        elif not ref["active"] and sub:
            ref["active"] = True
            users[uid]["balance"] += INVITE_REWARD
            bot.send_message(uid, f"✅ Ваш реферал {users[ref_id]['name']} снова подписался! +{INVITE_REWARD} монет.")
            changed = True
    if changed:
        save_data()

# ===== МЕНЮ =====
def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("💎 Мой баланс", "🤝 Пригласить друзей")
    markup.add("⭐ Обменять монеты", "🎁 Получить подарок")
    markup.add("📞 Поддержка")
    return markup

def subscription_buttons():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📢 Канал новостей", url=f"https://t.me/{CHANNEL_1.replace('@', '')}"))
    markup.add(types.InlineKeyboardButton("📢 Канал подарков", url=f"https://t.me/{CHANNEL_2.replace('@', '')}"))
    markup.add(types.InlineKeyboardButton("✅ Проверить подписку", callback_data="check_sub"))
    return markup

# ===== СТАРТ =====
@bot.message_handler(commands=['start'])
def start(message):
    uid = str(message.from_user.id)
    args = message.text.split()
    ensure_user(uid, message.from_user.first_name)

    if len(args) > 1:
        referrer = args[1]
        if referrer != uid and referrer in users:
            users[uid]["pending_ref"] = referrer
            save_data()

    if not is_subscribed(message.from_user.id):
        bot.send_message(message.chat.id,
            "💫 Добро пожаловать!\n\nПодпишись на оба канала, чтобы начать:",
            reply_markup=subscription_buttons()
        )
        return

    bot.send_message(message.chat.id,
        f"✨ Привет, {message.from_user.first_name}!\n"
        "Приглашай друзей, копи монеты и получай подарки 🎁",
        reply_markup=main_menu()
    )

# ===== ПРОВЕРКА ПОДПИСКИ =====
@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def check_sub(call):
    uid = str(call.from_user.id)
    ensure_user(uid, call.from_user.first_name)

    if is_subscribed(call.from_user.id):
        if users[uid]["pending_ref"]:
            referrer = users[uid]["pending_ref"]
            if not any(r["id"] == uid for r in users[referrer]["invited"]):
                users[referrer]["invited"].append({"id": uid, "active": True})
                users[referrer]["balance"] += INVITE_REWARD
                bot.send_message(int(referrer),
                    f"🎉 {users[uid]['name']} подписался на каналы!\n+{INVITE_REWARD} монет 💎"
                )
            users[uid]["pending_ref"] = None
            save_data()

        bot.send_message(call.message.chat.id,
            "✅ Подписка подтверждена!\nДобро пожаловать 💫",
            reply_markup=main_menu()
        )
    else:
        bot.send_message(call.message.chat.id,
            "⚠️ Подпишись на оба канала, чтобы продолжить:",
            reply_markup=subscription_buttons()
        )

# ===== ОБРАБОТКА КНОПОК =====
@bot.message_handler(func=lambda m: True)
def menu_handler(message):
    uid = str(message.from_user.id)
    ensure_user(uid, message.from_user.first_name)

    if not is_subscribed(message.from_user.id):
        bot.send_message(message.chat.id,
            "⚠️ Для продолжения подпишись на каналы:",
            reply_markup=subscription_buttons()
        )
        return

    check_referrals(uid)

    if message.text == "💎 Мой баланс":
        bal = users[uid]["balance"]
        inv_count = len([r for r in users[uid]["invited"] if r["active"]])
        bot.send_message(message.chat.id,
            f"💎 Баланс: {bal} монет\n"
            f"🤝 Активных друзей: {inv_count}"
        )

    elif message.text == "🤝 Пригласить друзей":
        link = f"https://t.me/{bot.get_me().username}?start={uid}"
        bot.send_message(message.chat.id,
            f"🔗 Твоя реферальная ссылка:\n{link}\n\n"
            f"За каждого друга: +{INVITE_REWARD} монет 💎"
        )

    elif message.text == "⭐ Обменять монеты":
        if users[uid]["balance"] >= STAR_PRICE:
            users[uid]["balance"] -= STAR_PRICE
            save_data()
            bot.send_message(message.chat.id,
                f"✨ Ты обменял {STAR_PRICE} монет на {STAR_VALUE} Stars ⭐"
            )
        else:
            bot.send_message(message.chat.id,
                f"⚠️ Нужно {STAR_PRICE} монет, чтобы получить {STAR_VALUE} Stars"
            )

    elif message.text == "🎁 Получить подарок":
        if users[uid]["balance"] < STAR_PRICE:
            bot.send_message(message.chat.id,
                f"⚠️ Для получения подарка нужно минимум {STAR_PRICE} монет."
            )
        else:
            users[uid]["balance"] -= STAR_PRICE
            save_data()
            bot.send_message(message.chat.id,
                f"🎁 Ты обменял {STAR_PRICE} монет на {STAR_VALUE} Stars.\n"
                "Заявка отправлена админу. Ожидай ответа 💫"
            )

            username = f"@{message.from_user.username}" if message.from_user.username else "(нет username)"
            bot.send_message(ADMIN_ID,
                f"🎁 Заявка на подарок!\n"
                f"👤 Пользователь: {users[uid]['name']} {username}\n"
                f"🆔 ID: {uid}\n"
                f"💰 Баланс после списания: {users[uid]['balance']} монет"
            )

    elif message.text == "📞 Поддержка":
        bot.send_message(message.chat.id,
            f"📞 Поддержка проекта:\n"
            f"👑 Владелец: {OWNER_USERNAME}\n"
            f"🛠 Админ: {SUPPORT_ADMIN_USERNAME}"
        )

# ===== ЗАПУСК =====
while True:
    try:
        print("Бот запущен... 🚀")
        bot.polling(none_stop=True, interval=1)
    except Exception as e:
        print("Ошибка:", e)
        time.sleep(5)
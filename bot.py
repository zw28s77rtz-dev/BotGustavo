import os
import random
import json
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

# ================== CONFIG ==================
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 8133423814
SITE_URL = "https://gustavoeuro.com"
CONTACT_URL = "https://t.me/m/MjKqpW1LMzlh"
# ============================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

user_lang = {}
user_captcha = {}
user_state = {}
# admin_id -> target_user_id (dopo click su "Rispondi")
admin_reply_to = {}
# message_id del messaggio inviato all'admin -> user_id (per reply nativa Telegram)
msg_to_user = {}
USERS_FILE = "users.json"

TEXTS = {
    "it": {
        "choose_lang": "🌍 *Scegli la lingua*\n\nSelect your language:",
        "captcha": "🔐 *Verifica di sicurezza*\n\nQuanto fa *{a} − {b}* ?\n\nTocca la risposta corretta:",
        "wrong": "❌ Risposta sbagliata.\n\nQuanto fa *{a} − {b}* ?",
        "ok": "✅ *Verifica completata!*\n\nBenvenuto. Scegli un'opzione:",
        "menu_site": "🌐 Sito per ordinare",
        "menu_contact": "📩 Contatto ufficiale",
        "menu_limited": "⚠️ Se sei limitato scrivimi qui",
        "limited_msg": "⚠️ *Sei limitato?*\n\nScrivi qui sotto il tuo messaggio.\nTi risponderemo il prima possibile.\n\nPuoi continuare a scrivere finché non torni al menu.",
        "sent": "✅ Messaggio inviato. Ti risponderemo presto.\n\nPuoi scrivere un altro messaggio oppure tornare al menu.",
        "back": "⬅️ Menu",
        "expired": "⏳ Sessione scaduta. Scrivi /start",
        "reply_from_admin": "📩 *GustavoEuro:*\n\n{text}",
    },
    "en": {
        "choose_lang": "🌍 *Choose language*\n\nSelect your language:",
        "captcha": "🔐 *Security check*\n\nWhat is *{a} − {b}* ?\n\nTap the correct answer:",
        "wrong": "❌ Wrong answer.\n\nWhat is *{a} − {b}* ?",
        "ok": "✅ *Verified!*\n\nWelcome. Choose an option:",
        "menu_site": "🌐 Order website",
        "menu_contact": "📩 Official contact",
        "menu_limited": "⚠️ If you're limited, write here",
        "limited_msg": "⚠️ *Are you limited?*\n\nWrite your message below.\nWe'll reply as soon as possible.\n\nYou can keep writing until you go back to the menu.",
        "sent": "✅ Message sent. We'll reply soon.\n\nYou can write another message or go back to the menu.",
        "back": "⬅️ Menu",
        "expired": "⏳ Session expired. Type /start",
        "reply_from_admin": "📩 *GustavoEuro:*\n\n{text}",
    },
    "fr": {
        "choose_lang": "🌍 *Choisissez la langue*\n\nSelect your language:",
        "captcha": "🔐 *Vérification*\n\nCombien font *{a} − {b}* ?\n\nTouchez la bonne réponse :",
        "wrong": "❌ Mauvaise réponse.\n\nCombien font *{a} − {b}* ?",
        "ok": "✅ *Vérifié !*\n\nBienvenue. Choisissez une option :",
        "menu_site": "🌐 Site de commande",
        "menu_contact": "📩 Contact officiel",
        "menu_limited": "⚠️ Si vous êtes limité, écrivez ici",
        "limited_msg": "⚠️ *Vous êtes limité ?*\n\nÉcrivez votre message ci-dessous.\nNous répondrons dès que possible.",
        "sent": "✅ Message envoyé. Nous répondrons bientôt.",
        "back": "⬅️ Menu",
        "expired": "⏳ Session expirée. Tapez /start",
        "reply_from_admin": "📩 *GustavoEuro:*\n\n{text}",
    },
    "de": {
        "choose_lang": "🌍 *Sprache wählen*\n\nSelect your language:",
        "captcha": "🔐 *Sicherheitsprüfung*\n\nWas ist *{a} − {b}* ?\n\nTippe die richtige Antwort:",
        "wrong": "❌ Falsche Antwort.\n\nWas ist *{a} − {b}* ?",
        "ok": "✅ *Bestätigt!*\n\nWillkommen. Wähle eine Option:",
        "menu_site": "🌐 Bestell-Website",
        "menu_contact": "📩 Offizieller Kontakt",
        "menu_limited": "⚠️ Wenn du eingeschränkt bist, schreib hier",
        "limited_msg": "⚠️ *Eingeschränkt?*\n\nSchreibe deine Nachricht hier.\nWir antworten so schnell wie möglich.",
        "sent": "✅ Nachricht gesendet. Wir antworten bald.",
        "back": "⬅️ Menü",
        "expired": "⏳ Sitzung abgelaufen. Tippe /start",
        "reply_from_admin": "📩 *GustavoEuro:*\n\n{text}",
    },
}


def load_users():
    try:
        with open(USERS_FILE, "r") as f:
            return set(json.load(f))
    except Exception:
        return set()


def save_users(users_set):
    try:
        with open(USERS_FILE, "w") as f:
            json.dump(list(users_set), f)
    except Exception as e:
        logger.error("save_users: %s", e)


users = load_users()


def t(uid, key):
    lang = user_lang.get(uid, "it")
    return TEXTS.get(lang, TEXTS["it"]).get(key, key)


def gen_captcha():
    a = random.randint(12, 25)
    b = random.randint(3, 9)
    correct = a - b
    wrong = set()
    while len(wrong) < 2:
        w = correct + random.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5])
        if w > 0 and w != correct:
            wrong.add(w)
    opts = [correct] + list(wrong)
    random.shuffle(opts)
    return a, b, correct, opts


def main_menu(uid):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(uid, "menu_site"), url=SITE_URL)],
        [InlineKeyboardButton(t(uid, "menu_contact"), url=CONTACT_URL)],
        [InlineKeyboardButton(t(uid, "menu_limited"), callback_data="limited")],
    ])


def lang_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🇮🇹 Italiano", callback_data="lang_it"),
            InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"),
        ],
        [
            InlineKeyboardButton("🇫🇷 Français", callback_data="lang_fr"),
            InlineKeyboardButton("🇩🇪 Deutsch", callback_data="lang_de"),
        ],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user_state.pop(uid, None)
    user_captcha.pop(uid, None)
    # non cancellare la lingua se già scelta: più comodo
    await update.message.reply_text(
        TEXTS["it"]["choose_lang"],
        parse_mode="Markdown",
        reply_markup=lang_keyboard(),
    )


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data or ""
    uid = q.from_user.id

    # Language
    if data.startswith("lang_"):
        lang = data.split("_", 1)[1]
        user_lang[uid] = lang
        a, b, correct, opts = gen_captcha()
        user_captcha[uid] = correct
        kb = [[InlineKeyboardButton(str(o), callback_data=f"cap_{o}") for o in opts]]
        await q.edit_message_text(
            t(uid, "captcha").format(a=a, b=b),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(kb),
        )
        return

    # CAPTCHA
    if data.startswith("cap_"):
        if uid not in user_captcha:
            await q.edit_message_text(t(uid, "expired"))
            return
        ans = int(data.split("_", 1)[1])
        if ans == user_captcha[uid]:
            del user_captcha[uid]
            users.add(uid)
            save_users(users)
            await q.edit_message_text(
                t(uid, "ok"),
                parse_mode="Markdown",
                reply_markup=main_menu(uid),
            )
        else:
            a, b, correct, opts = gen_captcha()
            user_captcha[uid] = correct
            kb = [[InlineKeyboardButton(str(o), callback_data=f"cap_{o}") for o in opts]]
            await q.edit_message_text(
                t(uid, "wrong").format(a=a, b=b),
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(kb),
            )
        return

    # Limited support
    if data == "limited":
        user_state[uid] = "support"
        await q.edit_message_text(
            t(uid, "limited_msg"),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(t(uid, "back"), callback_data="home")]
            ]),
        )
        return

    if data == "home":
        user_state.pop(uid, None)
        await q.edit_message_text(
            t(uid, "ok"),
            parse_mode="Markdown",
            reply_markup=main_menu(uid),
        )
        return

    # Admin: bottone Rispondi
    if data.startswith("reply_") and uid == ADMIN_ID:
        try:
            target = int(data.split("_", 1)[1])
        except ValueError:
            await q.message.reply_text("❌ ID non valido.")
            return
        admin_reply_to[ADMIN_ID] = target
        await q.message.reply_text(
            f"✍️ *Modalità risposta attiva*\n\n"
            f"Prossimo messaggio che scrivi verrà inviato a:\n"
            f"`{target}`\n\n"
            f"Scrivi ora la risposta.\n"
            f"(Oppure rispondi direttamente al messaggio dell'utente con la freccia di Telegram)",
            parse_mode="Markdown",
        )
        return


async def deliver_admin_reply(context, target_uid: int, text: str, admin_message):
    """Invia la risposta dell'admin all'utente e conferma all'admin."""
    try:
        await context.bot.send_message(
            target_uid,
            f"📩 *GustavoEuro:*\n\n{text}",
            parse_mode="Markdown",
        )
        await admin_message.reply_text(f"✅ Risposta inviata a `{target_uid}`", parse_mode="Markdown")
        return True
    except Exception as e:
        logger.exception("deliver_admin_reply")
        await admin_message.reply_text(f"❌ Errore invio: {e}")
        return False


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    user = update.effective_user
    uid = user.id
    text = update.message.text.strip()
    if not text:
        return

    # ---------- ADMIN ----------
    if uid == ADMIN_ID:
        # 1) Reply nativa Telegram (swipe / reply al messaggio del bot)
        if update.message.reply_to_message:
            replied = update.message.reply_to_message
            target = msg_to_user.get(replied.message_id)
            # fallback: cerca id nel testo del messaggio quotato
            if target is None and replied.text:
                for line in replied.text.splitlines():
                    if line.strip().startswith("ID:"):
                        try:
                            target = int(line.split("ID:")[1].strip().replace("`", ""))
                        except Exception:
                            pass
            if target:
                await deliver_admin_reply(context, target, text, update.message)
                return

        # 2) Modalità dopo click su "💬 Rispondi"
        if ADMIN_ID in admin_reply_to:
            target = admin_reply_to.pop(ADMIN_ID)
            await deliver_admin_reply(context, target, text, update.message)
            return

        # Admin ha scritto senza target
        await update.message.reply_text(
            "ℹ️ Per rispondere a un utente:\n"
            "1️⃣ Tocca *💬 Rispondi* sotto il messaggio, poi scrivi\n"
            "2️⃣ Oppure fai *swipe/rispondi* sul messaggio dell'utente e scrivi",
            parse_mode="Markdown",
        )
        return

    # ---------- UTENTE IN SUPPORT ----------
    if user_state.get(uid) == "support":
        uname = f"@{user.username}" if user.username else "nessuno"
        name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "—"
        lang = user_lang.get(uid, "it")

        body = (
            f"📨 *Nuovo messaggio – limitato*\n\n"
            f"👤 {name}\n"
            f"🔗 {uname}\n"
            f"ID: `{uid}`\n"
            f"🌍 {lang}\n\n"
            f"💬 {text}\n\n"
            f"_Rispondi con il pulsante oppure rispondi a questo messaggio_"
        )
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("💬 Rispondi", callback_data=f"reply_{uid}")
        ]])
        try:
            sent = await context.bot.send_message(
                ADMIN_ID,
                body,
                parse_mode="Markdown",
                reply_markup=kb,
            )
            msg_to_user[sent.message_id] = uid
            await update.message.reply_text(
                t(uid, "sent"),
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton(t(uid, "back"), callback_data="home")]
                ]),
            )
            # resta in support: può scrivere altri messaggi
        except Exception as e:
            logger.exception("forward to admin")
            await update.message.reply_text(f"❌ Errore: riprova. ({e})")
        return

    # Altro testo senza stato
    await update.message.reply_text(
        "Scrivi /start per aprire il menu.",
    )


async def on_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Inoltra foto se l'utente è in support o se admin risponde con foto."""
    user = update.effective_user
    uid = user.id
    caption = (update.message.caption or "").strip()

    if uid == ADMIN_ID:
        target = None
        if update.message.reply_to_message:
            target = msg_to_user.get(update.message.reply_to_message.message_id)
        if target is None and ADMIN_ID in admin_reply_to:
            target = admin_reply_to.pop(ADMIN_ID)
        if target:
            try:
                await context.bot.send_photo(
                    target,
                    update.message.photo[-1].file_id,
                    caption=f"📩 GustavoEuro:\n{caption}" if caption else "📩 GustavoEuro",
                )
                await update.message.reply_text(f"✅ Foto inviata a `{target}`", parse_mode="Markdown")
            except Exception as e:
                await update.message.reply_text(f"❌ {e}")
        else:
            await update.message.reply_text("ℹ️ Usa Rispondi / reply prima di inviare la foto.")
        return

    if user_state.get(uid) == "support":
        uname = f"@{user.username}" if user.username else "nessuno"
        try:
            sent = await context.bot.send_photo(
                ADMIN_ID,
                update.message.photo[-1].file_id,
                caption=(
                    f"📨 Foto da limitato\n"
                    f"👤 {user.first_name or ''}\n"
                    f"🔗 {uname}\n"
                    f"ID: `{uid}`\n"
                    f"{caption}"
                ),
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("💬 Rispondi", callback_data=f"reply_{uid}")
                ]]),
            )
            msg_to_user[sent.message_id] = uid
            await update.message.reply_text(t(uid, "sent"))
        except Exception as e:
            await update.message.reply_text(f"❌ {e}")


def main():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN non impostato")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    print("✅ GustavoLimitatiBot avviato (reply fix)")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()

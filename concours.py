import os
import sqlite3
from dotenv import load_dotenv
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, ConversationHandler, ContextTypes, filters
)

# ===============================
# CONFIGURATION
# ===============================
load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
ADMIN_ID = 7290919368  # Remplace par ton ID Telegram

# Connexion SQLite
conn = sqlite3.connect('concours.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS concours (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT,
    categorie TEXT,
    date_lancement TEXT,
    date_cloture DATE,
    description TEXT,
    lien_arrete TEXT
)
""")
conn.commit()

# ===============================
# CONSTANTES D'ÉTATS
# ===============================
(
    NOM,
    CATEGORIE,
    DATE_LANCEMENT,
    DATE_CLOTURE,
    DESCRIPTION,
    LIEN,
    CONFIRMATION
) = range(7)

# ===============================
# COMMANDES DE BASE
# ===============================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id == ADMIN_ID:
        keyboard = [
            [InlineKeyboardButton("➕ Ajouter un concours", callback_data='admin_ajouter')],
            [InlineKeyboardButton("👀 Voir les concours", callback_data='voir_concours')],
        ]
        await update.message.reply_text(
            "👋 Bienvenue administrateur !\nQue souhaitez-vous faire ?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        await update.message.reply_text("👋 Bienvenue ! Tapez /concours pour voir les concours disponibles.")

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != ADMIN_ID:
        await update.message.reply_text("⛔ Accès refusé. Commande réservée à l'administrateur.")
        return

    keyboard = [
        [InlineKeyboardButton("➕ Ajouter un concours", callback_data='admin_ajouter')],
        [InlineKeyboardButton("👀 Voir les concours", callback_data='voir_concours')],
    ]
    await update.message.reply_text(
        "🧩 Menu administrateur :",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ===============================
# AFFICHER LES CONCOURS
# ===============================
async def voir_concours(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()

    cursor.execute("SELECT nom, categorie, date_lancement, date_cloture, description, lien_arrete FROM concours")
    concours = cursor.fetchall()

    if not concours:
        text = "📭 Aucun concours disponible pour le moment."
    else:
        text = "📋 *Liste des concours disponibles :*\n\n"
        for c in concours:
            text += (
                f"🏷️ *{c[0]}*\n"
                f"📂 Catégorie : {c[1]}\n"
                f"🗓️ Lancement : {c[2]}\n"
                f"📅 Clôture : {c[3]}\n"
                f"📝 {c[4]}\n"
                f"🔗 {c[5]}\n\n"
                "──────────────\n"
            )

    if query:
        await query.edit_message_text(text, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, parse_mode="Markdown")

# ===============================
# AJOUT DE CONCOURS PAR ADMIN
# ===============================
async def admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    action = query.data

    if action == 'admin_ajouter':
        await query.edit_message_text("📝 Entrez le *nom du concours* :", parse_mode="Markdown")
        return NOM
    elif action == 'voir_concours':
        await voir_concours(update, context)
        return ConversationHandler.END

async def ajouter_nom(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["nom"] = update.message.text
    await update.message.reply_text("📂 Entrez la *catégorie* du concours :", parse_mode="Markdown")
    return CATEGORIE

async def ajouter_categorie(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["categorie"] = update.message.text
    await update.message.reply_text("🗓️ Entrez la *date de lancement* (ex: 2025-10-12) :", parse_mode="Markdown")
    return DATE_LANCEMENT

async def ajouter_date_lancement(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["date_lancement"] = update.message.text
    await update.message.reply_text("📅 Entrez la *date de clôture* :", parse_mode="Markdown")
    return DATE_CLOTURE

async def ajouter_date_cloture(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["date_cloture"] = update.message.text
    await update.message.reply_text("📝 Entrez la *description* du concours :", parse_mode="Markdown")
    return DESCRIPTION

async def ajouter_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["description"] = update.message.text
    await update.message.reply_text("🔗 Entrez le *lien du document (URL)* :", parse_mode="Markdown")
    return LIEN

async def ajouter_lien(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["lien_arrete"] = update.message.text  # corrigé pour correspondre à la BD

    recap = (
        "🧾 *Vérifie les informations saisies :*\n\n"
        f"🏷️ *Nom* : {context.user_data['nom']}\n"
        f"📂 *Catégorie* : {context.user_data['categorie']}\n"
        f"🗓️ *Date de lancement* : {context.user_data['date_lancement']}\n"
        f"📅 *Date de clôture* : {context.user_data['date_cloture']}\n\n"
        f"📝 *Description* :\n{context.user_data['description']}\n\n"
        f"🔗 *Lien* : {context.user_data['lien_arrete']}\n\n"
        "✅ Confirmer pour enregistrer ou ❌ annuler."
    )

    keyboard = [
        [InlineKeyboardButton("✅ Confirmer", callback_data="confirmer_ajout")],
        [InlineKeyboardButton("❌ Annuler", callback_data="annuler_ajout")]
    ]
    await update.message.reply_text(recap, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    return CONFIRMATION

async def confirmation_ajout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    cursor.execute("""
        INSERT INTO concours (nom, categorie, date_lancement, date_cloture, description, lien_arrete)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        context.user_data["nom"],
        context.user_data["categorie"],
        context.user_data["date_lancement"],
        context.user_data["date_cloture"],
        context.user_data["description"],
        context.user_data["lien_arrete"]
    ))
    conn.commit()

    await query.edit_message_text(
        "✅ *Concours ajouté avec succès !*\n\n💡 Tapez /admin pour revenir au menu.",
        parse_mode="Markdown"
    )
    return ConversationHandler.END

async def annuler_ajout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "❌ Ajout annulé.\n\n💡 Tapez /admin pour revenir au menu."
    )
    return ConversationHandler.END

# ===============================
# CONVERSATION HANDLER
# ===============================
def get_conv_handler():
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_action, pattern="^(admin_ajouter|voir_concours)$")],
        states={
            NOM: [MessageHandler(filters.TEXT & ~filters.COMMAND, ajouter_nom)],
            CATEGORIE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ajouter_categorie)],
            DATE_LANCEMENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, ajouter_date_lancement)],
            DATE_CLOTURE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ajouter_date_cloture)],
            DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, ajouter_description)],
            LIEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, ajouter_lien)],
            CONFIRMATION: [
                CallbackQueryHandler(confirmation_ajout, pattern="^confirmer_ajout$"),
                CallbackQueryHandler(annuler_ajout, pattern="^annuler_ajout$")
            ],
        },
        fallbacks=[],
    )

# ===============================
# MAIN
# ===============================
def main():
    app = ApplicationBuilder().token(TOKEN).read_timeout(30).write_timeout(30).connect_timeout(30).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("concours", voir_concours))
    app.add_handler(get_conv_handler())
    print("🤖 Bot en cours d’exécution...")
    app.run_polling()

if __name__ == "__main__":
    main()

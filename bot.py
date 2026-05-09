import os
from dotenv import load_dotenv

from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

from agents.orchestrator import (
    get_session,
    reset_session,
    format_status,
    run_plan,
    run_research,
    run_email_draft,
)
from tools.email import send_email
from llm_backend import health_check

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")

DURATION, AUDIENCE, LANGUAGE, EMAIL_ADDR = range(4)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 *Welcome to the Teaching Assistant Bot!*\n\n"
        "I turn lecture slides into a full teaching package:\n"
        "•  Timed lesson plan with exercises\n"
        "•  Supporting web resources\n"
        "•  Professional email ready to send\n\n"
        "To get started:\n"
        "1️⃣ Upload your lecture slides as a PDF\n"
        "2️⃣ Run /plan to generate your teaching package\n\n"
        "Type /help to see all commands.",
        parse_mode="Markdown",
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        " *Commands*\n\n"
        "/start — Welcome message\n"
        "/help — This message\n"
        "/plan — Generate a teaching package from your slides\n"
        "/research — Find supporting web resources\n"
        "/status — Show current progress\n"
        "/send — Send the approved plan by email\n"
        "/reset — Clear everything and start fresh\n\n"
        " *Limitations*\n"
        "• PDF slides only\n"
        "• Planning takes 1-3 min\n",
        parse_mode="Markdown",
    )


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await update.message.reply_text(
        format_status(user_id),
        parse_mode="Markdown",
    )


async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    reset_session(user_id)
    await update.message.reply_text(
        "🔄 Session cleared. Upload a new PDF to start fresh."
    )

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    doc = update.message.document

    if not doc.file_name.lower().endswith(".pdf"):
        await update.message.reply_text(
            "⚠️ Please upload a *PDF* file.",
            parse_mode="Markdown",
        )
        return

    await update.message.reply_text("⬇️ Downloading your slides...")

    file = await context.bot.get_file(doc.file_id)
    os.makedirs("downloads", exist_ok=True)
    file_path = f"downloads/{user_id}_{doc.file_name}"
    await file.download_to_drive(file_path)

    session = get_session(user_id)
    session["uploaded_file"] = file_path

    await update.message.reply_text(
        f"✅ *{doc.file_name}* uploaded!\n\nNow run /plan to generate your teaching package.",
        parse_mode="Markdown",
    )


async def plan_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    session = get_session(user_id)

    if not session.get("uploaded_file"):
        await update.message.reply_text(
            "⚠️ No slides uploaded yet. Please send a PDF file first."
        )
        return ConversationHandler.END

    await update.message.reply_text(
        "Let's set up your lesson.\n\n"
        "⏱ *How long is the lecture?*\n"
        "Example: 45 minutes, 90 minutes, 2 hours",
        parse_mode="Markdown",
    )
    return DURATION


async def plan_duration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    get_session(user_id)["duration"] = update.message.text.strip()
    await update.message.reply_text(
        "👥 *Who is the target audience?*\n"
        "Example: undergraduate CS students, high school students",
        parse_mode="Markdown",
    )
    return AUDIENCE


async def plan_audience(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    get_session(user_id)["audience"] = update.message.text.strip()

    keyboard = [["English", "Armenian", "Russian"]]
    await update.message.reply_text(
        "🌐 *Output language?*",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True),
        parse_mode="Markdown",
    )
    return LANGUAGE


async def plan_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    get_session(user_id)["language"] = update.message.text.strip()

    await update.message.reply_text(
        "📧 *Recipient email address?*\n"
        "The plan will be sent here after your approval.",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="Markdown",
    )
    return EMAIL_ADDR


async def plan_email_addr(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    email = update.message.text.strip()

    if "@" not in email:
        await update.message.reply_text(
            "⚠️ That doesn't look like a valid email. Try again."
        )
        return EMAIL_ADDR

    get_session(user_id)["recipient_email"] = email

    async def send_msg(text):
        await update.message.reply_text(text, parse_mode="Markdown")

    try:
        plan = await run_plan(user_id, send_msg)
        await update.message.reply_text(
            f"✅ *Teaching Plan:*\n\n{plan[:3500]}",
            parse_mode="Markdown",
        )

        research = await run_research(user_id, send_msg)
        await update.message.reply_text(
            f"🔎 *Supporting Resources:*\n\n{research}",
            parse_mode="Markdown",
        )

        draft = await run_email_draft(user_id, send_msg)
        await update.message.reply_text(
            f"✉️ Email Draft Preview:\n\n{draft}\n\n"
            f"--- Supporting Resources ---\n{research}\n\n"
            "─────────────────\n"
            "Type /send to email it, or /reset to start over.",
        )

    except RuntimeError as e:
        await update.message.reply_text(f"❌ *Error:* {e}", parse_mode="Markdown")
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}", parse_mode="Markdown")

    return ConversationHandler.END


async def plan_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❌ Cancelled.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ConversationHandler.END


async def research_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    async def send_msg(text):
        await update.message.reply_text(text)

    try:
        results = await run_research(user_id, send_msg)
        await update.message.reply_text(
            f"🔎 *Web Resources:*\n\n{results}",
            parse_mode="Markdown",
        )
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}")


async def send_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    session = get_session(user_id)

    if not session.get("email_draft"):
        await update.message.reply_text(
            "⚠️ No email draft found. Run /plan first."
        )
        return

    if not session.get("recipient_email"):
        await update.message.reply_text(
            "⚠️ No recipient email set. Run /plan again."
        )
        return

    await update.message.reply_text("📤 Sending email...")

    try:
        lines = session["email_draft"].split("\n")
        subject = "Teaching Plan Package"
        body_start = 0
        for i, line in enumerate(lines):
            if line.lower().startswith("subject:"):
                subject = line.split(":", 1)[1].strip()
                body_start = i + 1
                break

        body = "\n".join(lines[body_start:]).strip()

        if session.get("research"):
            body += f"\n\n---\nSupporting Resources:\n{session['research']}"

        send_email(session["recipient_email"], subject, body)

        await update.message.reply_text(
            f"✅ Email sent to *{session['recipient_email']}*!",
            parse_mode="Markdown",
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to send email: {e}")

async def unknown_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❓ Unknown command. Available commands:\n\n"
        "/start — Welcome message\n"
        "/help — List all commands\n"
        "/plan — Generate teaching package\n"
        "/research — Find web resources\n"
        "/status — Show current progress\n"
        "/send — Send email\n"
        "/reset — Start fresh"
    )

def main():
    if not TOKEN:
        print("ERROR: TELEGRAM_BOT_TOKEN not set in .env")
        return

    print("🤖 Starting Teaching Assistant Bot...")
    llm_status = "✅ online" if health_check() else "❌ offline (start llama.cpp first)"
    print(f"🧠 LLM backend: {llm_status}")

    app = Application.builder().token(TOKEN).build()

    plan_conv = ConversationHandler(
        entry_points=[CommandHandler("plan", plan_start)],
        states={
            DURATION:   [MessageHandler(filters.TEXT & ~filters.COMMAND, plan_duration)],
            AUDIENCE:   [MessageHandler(filters.TEXT & ~filters.COMMAND, plan_audience)],
            LANGUAGE:   [MessageHandler(filters.TEXT & ~filters.COMMAND, plan_language)],
            EMAIL_ADDR: [MessageHandler(filters.TEXT & ~filters.COMMAND, plan_email_addr)],
        },
        fallbacks=[CommandHandler("cancel", plan_cancel)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status_command))
    app.add_handler(CommandHandler("reset", reset_command))
    app.add_handler(CommandHandler("research", research_command))
    app.add_handler(CommandHandler("send", send_command))
    app.add_handler(plan_conv)
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(filters.COMMAND, unknown_command))

    print("✅ Bot is running. Press Ctrl+C to stop.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
import os
from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Updater, CommandHandler, CallbackQueryHandler, MessageHandler, Filters
from faster_whisper import WhisperModel
from keep_alive import keep_alive
import subprocess

keep_alive()

# ================== CONFIG ==================
BOT_TOKEN = os.getenv("8608868752:AAGK1czHSJ2lm_STCgsLqwGaIgSVUHdtXR4")
CHANNEL_USERNAME = os.getenv("@Lopezmods")
CHANNEL_LINK = os.getenv("https://t.me/Lopezmods")
OWNER_LINK = os.getenv("https://t.me/Ravanchaudhary1")

model = WhisperModel("tiny")

# ================== JOIN CHECK ==================
def is_user_joined(update, context):
    user_id = update.effective_user.id
    try:
        member = context.bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False

# ================== BUTTONS ==================
def join_buttons():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Join Channel", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ I Joined", callback_data="check_join")]
    ])

def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🌍 Language", callback_data="language")],
        [InlineKeyboardButton("👤 Owner", url=OWNER_LINK)]
    ])

def language_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🇮🇳 Hindi", callback_data="lang_hi"),
         InlineKeyboardButton("🇺🇸 English", callback_data="lang_en")],
        [InlineKeyboardButton("🔙 Back", callback_data="back")]
    ])

def quality_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("144p", callback_data="q_144"),
         InlineKeyboardButton("240p", callback_data="q_240")],
        [InlineKeyboardButton("360p", callback_data="q_360"),
         InlineKeyboardButton("480p", callback_data="q_480")],
        [InlineKeyboardButton("720p50 🔥", callback_data="q_720")]
    ])

# ================== START ==================
def start(update, context):
    if not is_user_joined(update, context):
        update.message.reply_text("🚫 पहले चैनल join करो!", reply_markup=join_buttons())
        return

    update.message.reply_text("🎬 Video भेजो", reply_markup=main_menu())

# ================== CALLBACK ==================
def button_handler(update, context):
    query = update.callback_query
    query.answer()

    if query.data == "check_join":
        if is_user_joined(update, context):
            query.edit_message_text("✅ Verified!", reply_markup=main_menu())
        else:
            query.answer("❌ Join नहीं किया!", show_alert=True)

    elif query.data == "language":
        query.edit_message_text("🌍 Language select:", reply_markup=language_menu())

    elif query.data.startswith("lang_"):
        context.user_data["lang"] = query.data.split("_")[1]
        query.edit_message_text("✅ Language Set", reply_markup=main_menu())

    elif query.data == "back":
        query.edit_message_text("🔙 Menu", reply_markup=main_menu())

    elif query.data.startswith("q_"):
        quality = query.data.split("_")[1]
        video_path = context.user_data.get("video")
        lang = context.user_data.get("lang", None)

        query.edit_message_text("⏳ Processing...")

        srt = generate_subtitles(video_path, lang)
        final_video = process_video(video_path, quality, srt)

        context.bot.send_video(chat_id=query.message.chat_id,
                               video=open(final_video, "rb"),
                               caption=f"✅ Done ({quality}p)",
                               reply_markup=main_menu())

# ================== SUBTITLE ==================
def generate_subtitles(video_path, lang=None):
    segments, _ = model.transcribe(video_path)

    srt_file = "subtitles.srt"
    with open(srt_file, "w") as f:
        for i, seg in enumerate(segments):
            f.write(f"{i+1}\n")
            f.write(f"{seg.start:.2f} --> {seg.end:.2f}\n")
            f.write(f"{seg.text}\n\n")

    return srt_file

def process_video(video, quality, srt):
    output = "output.mp4"

    if quality == "144":
        scale, fps = "256:144", 24
    elif quality == "240":
        scale, fps = "426:240", 24
    elif quality == "360":
        scale, fps = "640:360", 30
    elif quality == "480":
        scale, fps = "854:480", 30
    else:
        scale, fps = "1280:720", 50

    cmd = f'ffmpeg -i {video} -vf "scale={scale},subtitles={srt}" -r {fps} {output}'
    subprocess.call(cmd, shell=True)

    return output

# ================== VIDEO ==================
def handle_video(update, context):
    if not is_user_joined(update, context):
        update.message.reply_text("🚫 पहले join करो", reply_markup=join_buttons())
        return

    file = update.message.video.get_file()
    video_path = "video.mp4"
    file.download(video_path)

    context.user_data["video"] = video_path
    update.message.reply_text("🎥 Quality select करो:", reply_markup=quality_menu())

# ================== MAIN ==================
def main():
    updater = Updater(BOT_TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CallbackQueryHandler(button_handler))
    dp.add_handler(MessageHandler(Filters.video, handle_video))

    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
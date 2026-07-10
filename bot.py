import os
import logging
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder

import config
import database
import gemini_agent
import tts_handler
import video_creator
import instagram_publisher

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Validate configuration before starting
if not config.validate_config():
    logger.error("Configuration validation failed. Exiting...")
    exit(1)

# Initialize Bot and Dispatcher
bot = Bot(token=config.TELEGRAM_BOT_TOKEN)
dp = Dispatcher()

def is_admin(user_id: int) -> bool:
    return user_id in config.ALLOWED_ADMIN_IDS

def get_action_keyboard(draft_id: int):
    """
    Creates Inline Keyboard with Publish, Recreate, and Cancel buttons.
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="Instagram'ga yuklash 🚀", callback_data=f"publish:{draft_id}")
    builder.button(text="Qayta yaratish 🔄", callback_data=f"recreate:{draft_id}")
    builder.button(text="Bekor qilish ❌", callback_data=f"cancel:{draft_id}")
    builder.adjust(1, 2) # First row: Publish (wide), Second row: Recreate + Cancel
    return builder.as_markup()

# Helper to clean up files
def safe_cleanup(*file_paths):
    for path in file_paths:
        if path and os.path.exists(path):
            try:
                os.remove(path)
                logger.info(f"Cleaned up file: {path}")
            except Exception as e:
                logger.warning(f"Failed to clean up file {path}: {e}")

@dp.message(Command("start"))
async def cmd_start(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Siz ushbu botning admini emassiz! ❌ (Ruxsat etilmagan foydalanuvchi)")
        return
        
    welcome_text = (
        "👋 **Salom! Instagram Reels AI Agent boshqaruv paneliga xush kelibsiz!**\n\n"
        "Men sizga Instagram uchun o'zbekcha Reels videolarini tayyorlashda yordam beraman.\n\n"
        "**Mavjud buyruqlar:**\n"
        "👉 `/reel [Mavzu]` - Yangi Reels ssenariysi, rasmi, ovozi va videosini yaratish.\n"
        "👉 `/clear` - Suhbat xotirasini tozalash.\n\n"
        "Siz istalgan mavzuda menga oddiy xabar yuborib savol-javob qilishingiz yoki rasm yuborib uni tahlil qilishni so'rashingiz ham mumkin! 🤖"
    )
    await message.answer(welcome_text, parse_mode="Markdown")

@dp.message(Command("clear"))
async def cmd_clear(message: Message):
    if not is_admin(message.from_user.id):
        return
    database.clear_chat_history(message.from_user.id)
    await message.answer("Suhbat xotirasi muvaffaqiyatli tozalandi! 🧹")

@dp.message(Command("reel"))
async def cmd_reel(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Siz ushbu botning admini emassiz! ❌")
        return
        
    topic = message.text[5:].strip() # Extract topic after '/reel '
    if not topic:
        await message.answer("Iltimos, mavzuni kiriting.\nMasalan: `/reel Sun'iy intellektning rivojlanishi`", parse_mode="Markdown")
        return
        
    status_msg = await message.answer(f"⏳ **Reels tayyorlanmoqda...**\nGemini API orqali ssenariy va rasm prompti yaratilmoqda...")
    
    try:
        # 1. Generate text and image prompts using Gemini
        reels_data = await gemini_agent.generate_reels_content(topic)
        script = reels_data["script"]
        image_prompt = reels_data["image_prompt"]
        caption = reels_data["caption"]
        
        # Save draft details to DB first
        database.save_draft(
            user_id=message.from_user.id,
            topic=topic,
            script=script,
            image_prompt=image_prompt,
            caption=caption
        )
        
        draft = database.get_latest_draft(message.from_user.id)
        draft_id = draft["id"]
        
        await status_msg.edit_text(f"🎙️ **Matn o'zbekcha nutqqa o'girilmoqda...**\n(Ovoz: edge-tts uz-UZ-MadinaNeural)")
        
        # File paths
        audio_filename = f"audio_{draft_id}.mp3"
        video_filename = f"video_{draft_id}.mp4"
        audio_path = os.path.join(config.TEMP_DIR, audio_filename)
        video_path = os.path.join(config.TEMP_DIR, video_filename)
        
        # 2. Generate speech audio
        await tts_handler.generate_speech(script, audio_path)
        
        await status_msg.edit_text(f"🎨 **Rasm generatsiya qilinib, video yig'ilmoqda...**\nBu biroz vaqt olishi mumkin (MoviePy render)...")
        
        # 3. Download image and compile MP4 video
        await video_creator.compile_reels_video(
            image_prompt=image_prompt,
            script=script,
            audio_path=audio_path,
            output_video_path=video_path
        )
        
        # 4. Update draft in database with actual file paths
        database.update_draft_media(draft_id, audio_path, "", video_path)
        
        await status_msg.delete()
        
        # 5. Send video to admin
        video_file = FSInputFile(video_path)
        
        await message.answer_video(
            video=video_file,
            caption=f"🎥 **Tayyor bo'lgan Reels Videosini ko'ring:**\n\n📌 **Mavzu:** {topic}\n\n🤖 **Ssenariy:**\n_{script}_",
            parse_mode="Markdown"
        )
        
        # Send caption as separate message (to easily copy or review)
        await message.answer(
            text=f"📝 **Instagram Caption (Izoh):**\n\n{caption}",
            reply_markup=get_action_keyboard(draft_id)
        )
        
    except Exception as e:
        logger.exception("Error creating Reel")
        await status_msg.edit_text(f"❌ **Reels yaratishda xatolik yuz berdi:**\n`{str(e)}`", parse_mode="Markdown")

@dp.callback_query(F.data.startswith("publish:"))
async def cb_publish(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Ruxsat berilmagan! ❌", show_alert=True)
        return
        
    draft_id = int(callback.data.split(":")[1])
    
    # Get draft from database
    # In SQLite, we get the specific draft if we want, or just get it via draft_id
    conn = database.sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT video_path, caption, topic FROM reels_drafts WHERE id = ?", (draft_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        await callback.answer("Kechirasiz, ushbu video loyihasi topilmadi! ❌", show_alert=True)
        return
        
    video_path, caption, topic = row
    
    await callback.message.edit_text(f"📤 **Instagram'ga yuklanmoqda...**\nAkkaunt: {config.INSTAGRAM_USERNAME}\nIltimos, kuting (bu 30-60 soniya olishi mumkin)...")
    
    # Perform upload in background/thread to prevent blocking the async loop
    try:
        # Run synchronous Instagram upload in an executor
        loop = asyncio.get_running_loop()
        media_id = await loop.run_in_executor(
            None, 
            instagram_publisher.upload_instagram_reel, 
            video_path, 
            caption
        )
        
        await callback.message.edit_text(f"✅ **Muvaffaqiyatli yuklandi!** 🎉\n\n📌 **Mavzu:** {topic}\n🔗 **Media ID:** `{media_id}`", parse_mode="Markdown")
        
        # Cleanup video and audio files to save space
        audio_path = os.path.join(config.TEMP_DIR, f"audio_{draft_id}.mp3")
        safe_cleanup(video_path, audio_path)
        
    except Exception as e:
        logger.error(f"Error publishing: {e}")
        await callback.message.edit_text(f"❌ **Instagram'ga yuklashda xatolik yuz berdi:**\n`{str(e)}`", parse_mode="Markdown")

@dp.callback_query(F.data.startswith("recreate:"))
async def cb_recreate(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
        
    draft_id = int(callback.data.split(":")[1])
    
    conn = database.sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT topic FROM reels_drafts WHERE id = ?", (draft_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        await callback.answer("Loyihani topib bo'lmadi! ❌", show_alert=True)
        return
        
    topic = row[0]
    await callback.message.delete()
    
    # We trigger the command again by creating a simulated message object
    simulated_message = callback.message
    simulated_message.text = f"/reel {topic}"
    await cmd_reel(simulated_message)

@dp.callback_query(F.data.startswith("cancel:"))
async def cb_cancel(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
        
    draft_id = int(callback.data.split(":")[1])
    
    # Cleanup files associated with this draft
    audio_path = os.path.join(config.TEMP_DIR, f"audio_{draft_id}.mp3")
    video_path = os.path.join(config.TEMP_DIR, f"video_{draft_id}.mp4")
    safe_cleanup(video_path, audio_path)
    
    await callback.message.edit_text("❌ **Reels loyihasi bekor qilindi va vaqtinchalik fayllar o'chirildi.**")

# Multimodal Chat handler (Handles conversational AI chats)
@dp.message()
async def handle_chat(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("Siz ushbu botning admini emassiz! ❌")
        return
        
    # Check if message is a photo
    photo_bytes = None
    user_text = message.text or message.caption or ""
    
    if message.photo:
        # Get the largest photo size
        photo = message.photo[-1]
        # Download photo to memory
        file_info = await bot.get_file(photo.file_id)
        # Download file using API
        downloaded_file = await bot.download_file(file_info.file_path)
        photo_bytes = downloaded_file.read()
        
        if not user_text:
            user_text = "Ushbu rasmni tahlil qilib bering."
            
    if not user_text:
        # If empty text and no photo (e.g. sticker or document other than image)
        return
        
    # Tell user the agent is typing
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    
    try:
        reply_text = await gemini_agent.chat_with_agent(
            user_id=message.from_user.id,
            user_message=user_text,
            photo_bytes=photo_bytes
        )
        await message.answer(reply_text)
    except Exception as e:
        logger.exception("Error in chat handler")
        await message.answer(f"❌ Xatolik yuz berdi: {str(e)}")

async def main():
    logger.info("Starting Telegram Bot...")
    # Delete webhook if set, to make sure long polling works
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

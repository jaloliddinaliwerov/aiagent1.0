import os
import json
import logging
import google.generativeai as genai
from config import GEMINI_API_KEY
import database

logger = logging.getLogger(__name__)

# Configure Gemini API
genai.configure(api_key=GEMINI_API_KEY)

# We use gemini-1.5-flash since it is fast, stable, supports JSON schema and multimodal inputs
MODEL_NAME = "gemini-1.5-flash"

async def generate_reels_content(topic: str) -> dict:
    """
    Generates a script, image prompt, and caption for Instagram Reels using Gemini.
    """
    logger.info(f"Requesting Gemini to generate content for topic: '{topic}'")
    
    prompt = f"""
    Siz Instagram Reels ijodkorisiz. Foydalanuvchi taqdim etgan mavzu bo'yicha Reels uchun kontent yaratishingiz kerak.
    
    Mavzu: {topic}
    
    Quyidagi 3 ta narsani yaratib bering va faqat JSON formatda qaytaring:
    1. "script": Reels'da aytiladigan o'zbek tilidagi qiziqarli, qisqa va ta'sirchan nutq matni. 
       - Matn uzunligi 60-120 so'z atrofida bo'lsin.
       - Tili o'ta rasmiy emas, balki jonli va tomoshabinni jalb qiladigan bo'lsin.
       - Subtitr sifatida ekranda chiqishi uchun gaplar aniq va ixcham bo'lsin.
    2. "image_prompt": Ushbu Reels videosining orqa foni (fon rasmi) uchun ingliz tilidagi batafsil va sifatli tasvirlash (prompt).
       - Bu prompt tasvir yaratuvchi AI (masalan, Pollinations) uchun yuboriladi.
       - Prompt 9:16 vertical formatga mos bo'lishi kerak. 
       - Sifat va vizual jihatdan chiroyli ko'rsatiladigan elementlarni kiriting (masalan: "high quality, photorealistic, 4k, vertical 9:16 aspect ratio, dramatic lighting").
    3. "caption": Instagram postining o'zbek tilidagi sarlavhasi (caption) va teglari (hashtags).
       - Foydalanuvchini izoh yozishga undaydigan savol va chiroyli emojilar bilan bezatilgan bo'lsin.
       - Tegishli va ommabop hashtaglar (kamida 5-10 ta) bo'lishi kerak.

    Javobni quyidagi JSON formatida qaytaring:
    {{
        "script": "o'zbekcha ssenariy matni",
        "image_prompt": "English detailed prompt for vertical image generation",
        "caption": "Instagram caption text with emojis and #hashtags"
    }}
    """
    
    model = genai.GenerativeModel(
        model_name=MODEL_NAME,
        generation_config={"response_mime_type": "application/json"}
    )
    
    response = model.generate_content(prompt)
    try:
        data = json.loads(response.text)
        logger.info("Successfully generated Reels content from Gemini")
        return data
    except Exception as e:
        logger.error(f"Error parsing Gemini response as JSON: {e}. Raw response: {response.text}")
        # Return fallback layout if parsing fails
        return {
            "script": f"Salom do'stlar! Bugun biz {topic} haqida gaplashamiz. Bu juda ajoyib va qiziqarli mavzu.",
            "image_prompt": f"A high quality creative digital artwork illustrating {topic}, 9:16 vertical orientation, highly detailed",
            "caption": f"Bugun {topic} haqida gaplashamiz! Siz bu haqda nima deb o'ylaysiz? Izohlarda qoldiring! 👇 #reels #{topic.replace(' ', '')}"
        }

async def chat_with_agent(user_id: int, user_message: str, photo_bytes: bytes = None) -> str:
    """
    Continues a chat conversation with the user, incorporating history and optional multimodal (photo) input.
    """
    # 1. Fetch history from database
    history_rows = database.get_chat_history(user_id, limit=15)
    
    # 2. Convert to Gemini SDK format
    contents = []
    for h in history_rows:
        role = "user" if h["role"] == "user" else "model"
        contents.append({
            "role": role,
            "parts": [h["content"]]
        })
    
    # 3. Add current message
    current_parts = [user_message]
    
    # If photo is provided, append it to the current message parts
    if photo_bytes:
        # Wrap bytes in Gemini format
        image_part = {
            "mime_type": "image/jpeg",
            "data": photo_bytes
        }
        current_parts.append(image_part)
        
    contents.append({
        "role": "user",
        "parts": current_parts
    })
    
    # Set system instruction
    system_instruction = """
    Siz aqlli, yordam berishga tayyor va xushmuomala AI agentsiz.
    Sizning ismingiz - Instagram Reels AI Agent.
    Siz foydalanuvchilarga qiziqarli mavzularda Instagram Reels videolari tayyorlashda yordam berasiz.
    Faqat O'zbek tilida gapiring va muloqotda chiroyli emojilardan foydalaning.
    Siz foydalanuvchilar yuborgan rasmlarni ko'ra olasiz va ularni tahlil qila olasiz.
    """
    
    model = genai.GenerativeModel(
        model_name=MODEL_NAME,
        system_instruction=system_instruction
    )
    
    # Generate content using history
    response = model.generate_content(contents)
    response_text = response.text
    
    # 4. Save interactions to db (we save text content)
    database.add_chat_message(user_id, "user", user_message)
    database.add_chat_message(user_id, "model", response_text)
    
    return response_text

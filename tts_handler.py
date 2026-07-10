import re
import edge_tts
import logging

logger = logging.getLogger(__name__)

def clean_text_for_speech(text: str) -> str:
    """
    Cleans text for Text-to-Speech:
    - Removes hashtags (#something)
    - Removes hyperlinks
    - Removes emojis and special punctuation that might cause weird speech behavior
    - Retains letters, numbers, spaces, and basic punctuation
    """
    # Remove URL links
    text = re.sub(r'http\S+', '', text)
    # Remove hashtags
    text = re.sub(r'#\w+', '', text)
    # Keep only letters, numbers, spaces and common punctuation (. , ! ? -)
    # We allow Uzbek letters like o', g', sh, ch (we clean special quotes if necessary, but edge-tts handles them fine)
    # Emojis removal:
    # A simple regex for non-printable/emoji characters
    text = re.sub(r'[^\w\s\.,!\?\-\'\ʻ\ʼ\’]', '', text)
    
    # Clean up double spaces or lines
    text = re.sub(r'\s+', ' ', text).strip()
    return text

async def generate_speech(text: str, output_path: str, voice: str = "uz-UZ-MadinaNeural"):
    """
    Generates an MP3 audio file from text using edge-tts.
    Default voice is uz-UZ-MadinaNeural (Uzbek Female).
    """
    cleaned_text = clean_text_for_speech(text)
    if not cleaned_text:
        cleaned_text = "Salom" # Fallback if text becomes empty after cleaning
        
    logger.info(f"Generating speech with voice '{voice}' for text: '{cleaned_text[:50]}...'")
    
    communicate = edge_tts.Communicate(cleaned_text, voice)
    await communicate.save(output_path)
    logger.info(f"Audio file saved to {output_path}")
    return output_path

import os
import re
import urllib.parse
import urllib.request
import aiohttp
import textwrap
import logging
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
from config import TEMP_DIR

logger = logging.getLogger(__name__)

FONT_URL = "https://github.com/google/fonts/raw/main/ofl/roboto/Roboto-Bold.ttf"
FONT_PATH = os.path.join(TEMP_DIR, "Roboto-Bold.ttf")

def download_font_if_missing():
    """
    Downloads Roboto-Bold.ttf font if not present locally.
    """
    if not os.path.exists(FONT_PATH):
        logger.info("Roboto-Bold font not found. Downloading from Google Fonts...")
        try:
            urllib.request.urlretrieve(FONT_URL, FONT_PATH)
            logger.info("Font downloaded successfully.")
        except Exception as e:
            logger.error(f"Error downloading font: {e}. Falling back to default font.")

async def download_image_from_pollinations(prompt: str, output_path: str, width: int = 720, height: int = 1280):
    """
    Downloads an image from Pollinations AI based on the prompt.
    """
    encoded_prompt = urllib.parse.quote(prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={width}&height={height}&nologo=true"
    
    logger.info(f"Downloading image from Pollinations AI for prompt: '{prompt[:50]}...'")
    
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            if response.status == 200:
                with open(output_path, "wb") as f:
                    f.write(await response.read())
                logger.info(f"Image successfully downloaded and saved to {output_path}")
                return output_path
            else:
                logger.error(f"Failed to download image from Pollinations. Status code: {response.status}")
                raise Exception(f"Failed to download image, status: {response.status}")

def split_text_into_subtitles(text: str, words_per_chunk: int = 6) -> list:
    """
    Splits the script into smaller chunks suitable for subtitles.
    """
    # Clean text first
    clean_text = re.sub(r'\s+', ' ', text).strip()
    words = clean_text.split(' ')
    
    chunks = []
    current_chunk = []
    
    for word in words:
        current_chunk.append(word)
        # Split when we reach limit or if word ends with terminal punctuation
        if len(current_chunk) >= words_per_chunk or (word and word[-1] in ['.', '!', '?']):
            chunks.append(" ".join(current_chunk))
            current_chunk = []
            
    if current_chunk:
        chunks.append(" ".join(current_chunk))
        
    return chunks

def draw_subtitles_on_image(image_path: str, subtitle_text: str, output_path: str, width: int = 720, height: int = 1280):
    """
    Draws text wrapped inside a semi-transparent black rectangle on the lower part of the image.
    """
    download_font_if_missing()
    
    # Open image
    img = Image.open(image_path).convert("RGBA")
    
    # Create overlay for transparent rectangle
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    # Set Font
    try:
        font = ImageFont.truetype(FONT_PATH, 34)
    except Exception as e:
        logger.warning(f"Could not load custom font, using default: {e}")
        font = ImageFont.load_default()
        
    # Wrap text to fit screen
    # For a 720px wide image, about 25-30 characters per line is safe
    wrapped_lines = textwrap.wrap(subtitle_text, width=28)
    wrapped_text = "\n".join(wrapped_lines)
    
    # Get text size
    # In newer Pillow versions, draw.multiline_textbbox is used
    if hasattr(draw, "multiline_textbbox"):
        bbox = draw.multiline_textbbox((0, 0), wrapped_text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
    else:
        # Fallback for older Pillow
        text_w, text_h = draw.multiline_textsize(wrapped_text, font=font)
        
    # Rectangle margins and positions (draw in lower third)
    rect_padding = 20
    rect_w = text_w + (rect_padding * 2)
    rect_h = text_h + (rect_padding * 2)
    
    rect_x1 = (width - rect_w) // 2
    rect_y1 = int(height * 0.8) - (rect_h // 2)
    rect_x2 = rect_x1 + rect_w
    rect_y2 = rect_y1 + rect_h
    
    # Draw semi-transparent rectangle (alpha 140)
    draw.rectangle([rect_x1, rect_y1, rect_x2, rect_y2], fill=(0, 0, 0, 150), outline=None)
    
    # Combine original image with the overlay
    img_combined = Image.alpha_composite(img, overlay)
    
    # Draw text on combined image
    draw_text = ImageDraw.Draw(img_combined)
    # Center coordinates for text drawing
    text_x = width // 2
    text_y = rect_y1 + rect_padding + (text_h // 2)
    
    # Draw multiline text centered
    draw_text.multiline_text(
        (text_x, text_y), 
        wrapped_text, 
        font=font, 
        fill=(255, 255, 255, 255), 
        anchor="mm", 
        align="center"
    )
    
    # Convert back to RGB and save
    final_img = img_combined.convert("RGB")
    final_img.save(output_path, "JPEG")
    return output_path

async def compile_reels_video(image_prompt: str, script: str, audio_path: str, output_video_path: str) -> str:
    """
    1. Downloads background image.
    2. Splits script into subtitle chunks.
    3. Creates image frames with subtitles drawn on them.
    4. Combines everything with audio into an MP4 video.
    """
    logger.info("Starting Reels video compilation...")
    
    # Temporary files
    bg_image_path = os.path.join(TEMP_DIR, "bg_temp.jpg")
    
    # 1. Download image
    await download_image_from_pollinations(image_prompt, bg_image_path)
    
    # 2. Get audio duration
    audio_clip = AudioFileClip(audio_path)
    duration = audio_clip.duration
    logger.info(f"Audio duration: {duration} seconds")
    
    # 3. Split script into subtitles
    sub_chunks = split_text_into_subtitles(script)
    num_chunks = len(sub_chunks)
    logger.info(f"Split script into {num_chunks} subtitle chunks: {sub_chunks}")
    
    if num_chunks == 0:
        sub_chunks = ["..."]
        num_chunks = 1
        
    chunk_duration = duration / num_chunks
    
    # 4. Generate subtitle frames
    clips = []
    for idx, chunk in enumerate(sub_chunks):
        frame_path = os.path.join(TEMP_DIR, f"frame_{idx}.jpg")
        # Draw subtitles on the background image copy
        draw_subtitles_on_image(bg_image_path, chunk, frame_path)
        
        # Create image clip
        img_clip = ImageClip(frame_path).set_duration(chunk_duration)
        clips.append(img_clip)
        
    # 5. Concatenate video clips and set audio
    video_clip = concatenate_videoclips(clips, method="compose")
    video_clip = video_clip.set_audio(audio_clip)
    
    # 6. Write final video file
    logger.info(f"Rendering video to {output_video_path}...")
    video_clip.write_videofile(
        output_video_path,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        temp_audiofile=os.path.join(TEMP_DIR, "temp-audio.m4a"),
        remove_temp=True,
        logger=None # Suppress verbose progress output
    )
    
    # Close clips to release files
    video_clip.close()
    audio_clip.close()
    
    # Cleanup temporary frame files
    for idx in range(num_chunks):
        frame_path = os.path.join(TEMP_DIR, f"frame_{idx}.jpg")
        if os.path.exists(frame_path):
            try:
                os.remove(frame_path)
            except Exception as e:
                logger.warning(f"Could not remove temp file {frame_path}: {e}")
                
    if os.path.exists(bg_image_path):
        try:
            os.remove(bg_image_path)
        except Exception:
            pass
            
    logger.info("Video compilation finished successfully!")
    return output_video_path

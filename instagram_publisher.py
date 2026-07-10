import os
import logging
from instagrapi import Client
import config

logger = logging.getLogger(__name__)
SESSION_PATH = os.path.join(config.BASE_DIR, "instagram_session.json")

def get_instagram_client() -> Client:
    """
    Initializes and returns an instagrapi Client.
    Uses proxy if set in the environment variables.
    """
    cl = Client()
    if config.INSTAGRAM_PROXY:
        logger.info(f"Setting Instagram proxy: {config.INSTAGRAM_PROXY}")
        cl.set_proxy(config.INSTAGRAM_PROXY)
    return cl

def login_to_instagram(cl: Client) -> bool:
    """
    Handles logging in to Instagram. 
    Uses saved session if available to avoid suspicious activity flags from Meta.
    """
    username = config.INSTAGRAM_USERNAME
    password = config.INSTAGRAM_PASSWORD
    
    if not username or not password:
        logger.error("Instagram username or password not configured in config/env")
        return False
        
    try:
        # Check if we have a saved session
        if os.path.exists(SESSION_PATH):
            logger.info("Loading saved Instagram session...")
            try:
                cl.load_settings(SESSION_PATH)
                # Test login using loaded settings
                cl.login(username, password)
                logger.info("Instagram login successful via saved session.")
                return True
            except Exception as e:
                logger.warning(f"Saved session expired or invalid: {e}. Attempting fresh login...")
                # Delete invalid session file
                try:
                    os.remove(SESSION_PATH)
                except Exception:
                    pass
        
        # Fresh login
        logger.info(f"Performing fresh Instagram login for user '{username}'...")
        cl.login(username, password)
        # Save session settings for future use
        cl.dump_settings(SESSION_PATH)
        logger.info("Instagram login successful. Session saved to disk.")
        return True
        
    except Exception as e:
        logger.error(f"Failed to log in to Instagram: {e}")
        return False

def upload_instagram_reel(video_path: str, caption: str) -> str:
    """
    Logs in to Instagram and uploads the specified video file as a Reel.
    Returns the media primary key (ID) of the uploaded Reel if successful, else raises Exception.
    """
    logger.info(f"Preparing to upload Reel: {video_path}")
    
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")
        
    cl = get_instagram_client()
    
    if not login_to_instagram(cl):
        raise Exception("Instagram Authentication failed.")
        
    try:
        logger.info("Uploading Reel clip to Instagram (this might take a few moments)...")
        # clip_upload uploads a video to Reels
        media = cl.clip_upload(
            path=video_path,
            caption=caption
        )
        logger.info(f"Reel successfully uploaded! Media ID: {media.pk}")
        return str(media.pk)
    except Exception as e:
        logger.error(f"Error during Instagram Reel upload: {e}")
        raise e

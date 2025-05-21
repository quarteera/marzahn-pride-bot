from PIL import Image
import os
from mylogger import logger

# Cache for storing loaded frames
FRAME_CACHE = {}


class UnsupportedImageError(Exception):
    """
    Exception raised when an image format is not supported.

    This exception is raised when the bot tries to process an image
    with an unsupported format or when the image file is corrupted.
    """
    def __init__(self, *args, **kwargs):
        pass


class ImageSizeError(Exception):
    """
    Exception raised when an image size is not suitable for processing.

    This exception is raised when the image is too small or not square enough
    to apply the frame properly.
    """
    def __init__(self, *args, **kwargs):
        pass


def add_custom_frame(image_path, lang_code, output_path=None, min_size=200):
    """
    Add a custom frame to an image based on the language code.

    Uses an in-memory cache to store frames by language and size to improve performance
    when processing multiple images with the same frame.

    Args:
        image_path (str): Path to the input image
        lang_code (str): Language code to determine which frame to use
        output_path (str, optional): Path for the output image. If None, a default path is generated.
        min_size (int, optional): Minimum size for the image. Default is 200px.

    Returns:
        str: Path to the output image with the frame applied

    Raises:
        FileNotFoundError: If the input image or frame is not found
        UnsupportedImageError: If the image format is not supported
        ImageSizeError: If the image is too small or not square
    """
    # Check if the input file exists
    if not os.path.isfile(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    # Open the main image
    try:
        img = Image.open(image_path).convert("RGBA")
    except Exception as e:
        raise UnsupportedImageError(f"Failed to open image: {e}")

    size_diff = abs(img.width - img.height) / img.width * 100
    # Check dimensions
    if img.width < min_size or size_diff > 1:
        raise ImageSizeError(
            f"Image is too small (min: {min_size}x{min_size} px) or it's not square: {img.height}x{img.width}")

    # Load frame image - check cache first
    frame_key = f"frame_{lang_code.lower()}"

    if frame_key in FRAME_CACHE:
        # Use cached frame
        frame = FRAME_CACHE[frame_key]
        logger.debug(f"Using cached frame for language '{lang_code}'")
    else:
        # Load frame from disk
        frame_path = os.path.join("resources/frames", f"frame_{lang_code.lower()}.png")
        if not os.path.isfile(frame_path):
            raise FileNotFoundError(f"No frame available for language code '{lang_code}'")

        logger.debug(f"Loading frame from disk for language '{lang_code}' with size {img.width}x{img.height}")
        frame = Image.open(frame_path).convert("RGBA")
        frame = frame.resize(img.size)  # Resize frame to match image

        # Store in cache
        FRAME_CACHE[frame_key] = frame
        logger.debug(f"Added frame to cache for key '{frame_key}'. Cache now has {len(FRAME_CACHE)} frames.")

    # Composite the frame on top of the image
    combined = Image.alpha_composite(img, frame)

    # Set the output path
    if output_path is None:
        base, ext = os.path.splitext(image_path)
        output_path = f"{base}_framed.png"

    combined.save(output_path)
    return output_path


def clear_frame_cache():
    """
    Clear the frame cache to free memory.

    This function removes all cached frames from memory, which can be useful
    for maintenance or if there are memory concerns.

    Returns:
        int: The number of frames that were removed from the cache
    """
    global FRAME_CACHE
    cache_size = len(FRAME_CACHE)
    FRAME_CACHE = {}
    logger.info(f"Frame cache cleared. Removed {cache_size} cached frames.")
    return cache_size

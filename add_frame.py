from PIL import Image
import os


class UnsupportedImageError(Exception):
    def __init__(self, *args, **kwargs):
        pass

class ImageSizeError(Exception):
    def __init__(self, *args, **kwargs):
        pass

def add_custom_frame(image_path, lang_code, output_path=None, min_size=200):
    # Check if the input file exists
    if not os.path.isfile(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    # Open the main image
    try:
        img = Image.open(image_path).convert("RGBA")
    except Exception as e:
        raise UnsupportedImageError(f"Failed to open image: {e}")

    # Check dimensions
    if img.width < min_size or img.height != img.width:
        raise ImageSizeError(f"Image is too small (min: {min_size}x{min_size} px) or it's not square: {img.height}x{img.width}")

    # Load frame image
    frame_path = os.path.join("resources/frames", f"frame_{lang_code.lower()}.png")
    if not os.path.isfile(frame_path):
        raise FileNotFoundError(f"No frame available for language code '{lang_code}'")

    frame = Image.open(frame_path).convert("RGBA")
    frame = frame.resize(img.size)  # Resize frame to match image

    # Composite the frame on top of the image
    combined = Image.alpha_composite(img, frame)

    # Set the output path
    if output_path is None:
        base, ext = os.path.splitext(image_path)
        output_path = f"{base}_framed.png"

    combined.save(output_path)
    return output_path

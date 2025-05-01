from PIL import Image
import os


class UnsupportedImageError(Exception):
    pass


def add_custom_frame(image_path, lang_code, output_path=None, min_size=(200, 200)):
    # Check if input file exists
    if not os.path.isfile(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    # Open the main image
    try:
        img = Image.open(image_path).convert("RGBA")
    except Exception as e:
        raise UnsupportedImageError(f"Failed to open image: {e}")

    # Check dimensions
    if img.width < min_size[0] or img.height < min_size[1]:
        raise UnsupportedImageError(f"Image is too small (min: {min_size[0]}x{min_size[1]} px)")

    # Load frame image
    frame_path = os.path.join("frames", f"frame_{lang_code.lower()}.png")
    if not os.path.isfile(frame_path):
        raise FileNotFoundError(f"No frame available for language code '{lang_code}'")

    frame = Image.open(frame_path).convert("RGBA")
    frame = frame.resize(img.size)  # Resize frame to match image

    # Composite the frame on top of the image
    combined = Image.alpha_composite(img, frame)

    # Set output path
    if output_path is None:
        base, ext = os.path.splitext(image_path)
        output_path = f"{base}_framed.png"

    combined.save(output_path)
    return output_path

add_custom_frame("./resources/logo.jpg","en")

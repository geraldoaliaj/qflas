import base64
from PIL import Image
import io
from fastapi import UploadFile
from pathlib import Path

resize_to=(50,50)
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

async def load_image(file: UploadFile) -> str | None:
    try:
    
        contents = await file.read()

        if len(contents) > MAX_FILE_SIZE:
            return None
        
        if not contents:
            DEFAULT_IMAGE_PATH = Path("templates/images/default_avatar.png")
            with open(DEFAULT_IMAGE_PATH, "rb") as f:
                contents = f.read()
        try:  
            image = Image.open(io.BytesIO(contents))
            image.verify()
        except Exception as e:
            return None
        
        image = Image.open(io.BytesIO(contents))
        image = image.resize(resize_to, Image.LANCZOS)
        output_buffer = io.BytesIO()
        image.save(output_buffer, format="WEBP", quality=80)
        output_buffer.seek(0)
        base64_image = base64.b64encode(output_buffer.read()).decode("utf-8")
        return base64_image
    except Exception as e:
        return None

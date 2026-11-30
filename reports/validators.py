import os
from django.core.exceptions import ValidationError

ALLOWED_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp']
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


def validate_report_file(file):
    # Check file size
    if file.size > MAX_FILE_SIZE:
        raise ValidationError(f"File size cannot exceed 5 MB. Current size is {file.size / (1024 * 1024):.1f} MB.")

    # Check extension
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file extension '{ext}'. Only {', '.join(ALLOWED_IMAGE_EXTENSIONS)} images are accepted."
        )

    # Check magic header bytes
    try:
        initial_pos = file.tell()
        file.seek(0)
        header = file.read(32)
        file.seek(initial_pos)

        is_valid_image = False
        if header.startswith(b'\xff\xd8\xff'):  # JPEG
            is_valid_image = True
        elif header.startswith(b'\x89PNG\r\n\x1a\n'):  # PNG
            is_valid_image = True
        elif header.startswith(b'RIFF') and header[8:12] == b'WEBP':  # WebP
            is_valid_image = True

        if not is_valid_image:
            raise ValidationError("Invalid image content. The uploaded file is not a valid JPEG, PNG, or WebP image.")
    except Exception as e:
        if isinstance(e, ValidationError):
            raise
        raise ValidationError("Could not verify file integrity.")

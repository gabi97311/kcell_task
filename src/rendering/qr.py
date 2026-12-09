import io

import qrcode
from qrcode.constants import ERROR_CORRECT_M
from reportlab.lib.utils import ImageReader


def generate_qr_png_bytes(data: str, box_size: int = 10, border: int = 1) -> bytes:
    """Generate a QR code PNG image in memory (no temporary disk files)."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def generate_qr_image_reader(data: str) -> ImageReader:
    """Build a ReportLab ImageReader directly from in-memory QR PNG bytes."""
    png_bytes = generate_qr_png_bytes(data)
    return ImageReader(io.BytesIO(png_bytes))

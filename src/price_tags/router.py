from fastapi import APIRouter, Query, Response

from src.price_tags.scheme import GeneratePdfRequest
from src.utils.dependencies import CurrentUserDep, ServiceDep

router = APIRouter(prefix="/price-tags", tags=["Price Tags"])


@router.post("/pdf")
async def generate_price_tags_pdf(
    payload: GeneratePdfRequest,
    service: ServiceDep,
    _user: CurrentUserDep,
) -> Response:
    pdf_bytes = await service.price_tag.generate_pdf(payload)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="price_tags.pdf"'
        },
    )


@router.get("/qr")
async def generate_qr_code(
    service: ServiceDep,
    _user: CurrentUserDep,
    data: str = Query(min_length=1, max_length=512),
) -> Response:
    png_bytes = await service.price_tag.generate_qr_png(data)
    return Response(content=png_bytes, media_type="image/png")

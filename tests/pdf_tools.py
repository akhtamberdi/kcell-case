"""Разбор готового PDF в тестах: текст страниц, размер листа и QR-коды."""
from io import BytesIO

import pypdf
import pypdfium2
import zxingcpp


def page_texts(pdf: bytes) -> list[str]:
    return [page.extract_text() for page in pypdf.PdfReader(BytesIO(pdf)).pages]


def page_sizes_mm(pdf: bytes) -> list[tuple[float, float]]:
    pt_to_mm = 25.4 / 72
    return [
        (round(float(page.mediabox.width) * pt_to_mm), round(float(page.mediabox.height) * pt_to_mm))
        for page in pypdf.PdfReader(BytesIO(pdf)).pages
    ]


def read_qr_codes(pdf: bytes, page: int = 0) -> list[str]:
    """Отрисовывает страницу в картинку и распознаёт QR-коды, как это сделал бы сканер."""
    image = pypdfium2.PdfDocument(pdf)[page].render(scale=4).to_pil()
    return [result.text for result in zxingcpp.read_barcodes(image)]

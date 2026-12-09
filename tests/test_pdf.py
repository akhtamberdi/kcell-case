import pytest

from app.pdf import build_pdf, grid_positions
from app.renderer import FONT, split_lines
from app.templates import Template
from tests.conftest import count_pages


def make_template(**fields) -> Template:
    return Template.model_validate({"id": "t", "name": "t", "width": 50, "height": 30, "page_margin": 10, **fields})


def test_grid_size():
    # A4 = 210 x 297 мм, поля 10 мм: (190 // 50) x (277 // 30) = 3 x 9
    assert len(grid_positions(make_template())) == 27


def test_gap_reduces_grid():
    # (190 + 5) // (50 + 5) = 3, (277 + 5) // (30 + 5) = 8
    assert len(grid_positions(make_template(gap=5))) == 24


def test_cm_and_mm_are_equal():
    in_mm = grid_positions(make_template(unit="mm", width=50, height=30, page_margin=10))
    in_cm = grid_positions(make_template(unit="cm", width=5, height=3, page_margin=1))
    assert len(in_mm) == len(in_cm)
    for (x1, y1), (x2, y2) in zip(in_mm, in_cm):
        assert (x1, y1) == pytest.approx((x2, y2))


def test_tag_too_big_for_a4():
    with pytest.raises(ValueError, match="does not fit"):
        grid_positions(make_template(width=300))


@pytest.mark.parametrize(("tags", "pages"), [(1, 1), (27, 1), (28, 2), (100, 4)])
def test_page_breaks(tags, pages):
    pdf = build_pdf(make_template(), [{}] * tags)
    assert count_pages(pdf) == pages


def test_split_lines_by_width_and_newline():
    assert split_lines("Тарифпен\nС тарифом", FONT, 5, 1000) == ["Тарифпен", "С тарифом"]
    assert len(split_lines("Apple AirPods 5 with Wireless Charging Case White", FONT, 10, 100)) > 1

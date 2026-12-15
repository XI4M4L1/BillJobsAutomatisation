from src.vision import parse_ocr_words


def test_parse_ocr_words_keeps_only_fca_and_fcv_rows():
    data = {
        "text": ["FcA", "35421", "Cmd", "102623", "FcV", "23016"],
        "left": [780, 820, 780, 820, 780, 820],
        "top": [100, 100, 125, 125, 150, 150],
        "width": [25, 40, 30, 45, 25, 40],
        "height": [15, 15, 15, 15, 15, 15],
        "page_num": [1] * 6,
        "block_num": [1] * 6,
        "line_num": [1, 1, 2, 2, 3, 3],
    }

    rows = parse_ocr_words(data)

    assert [(row.kind, row.number) for row in rows] == [
        ("FcA", "35421"),
        ("FcV", "23016"),
    ]
    assert [row.center_y for row in rows] == [107, 157]

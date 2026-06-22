from src.etl.pipeline import chunk_text, clean_text


def test_clean_text_normalizes_whitespace():
    assert clean_text(" Công ty\n  Việt Nam ") == "Công ty Việt Nam"


def test_chunks_preserve_overlap():
    chunks = chunk_text("abcdefghij", size=6, overlap=2)
    assert chunks == ["abcdef", "efghij", "ij"]


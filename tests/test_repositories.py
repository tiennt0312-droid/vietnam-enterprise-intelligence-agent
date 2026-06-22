from src.repositories.company import normalize_name


def test_normalize_vietnamese_company_name():
    assert normalize_name("Công ty Cổ phần Sữa Việt Nam") == "cong ty co phan sua viet nam"


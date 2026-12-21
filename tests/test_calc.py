from decimal import Decimal

import pytest

from gov_artifact_mcp.calc import FormulaError, evaluate


def test_eval_keywords_rejected():
    with pytest.raises(FormulaError):
        evaluate("__import__('os').system('x')", {})
    with pytest.raises(FormulaError):
        evaluate("3.01 ** 2", {"3.01": Decimal("2")})


def test_decimal_division():
    value = evaluate("3.05 / 3.01", {"3.05": Decimal("16000000"), "3.01": Decimal("80000000")})
    assert value == Decimal("0.2")

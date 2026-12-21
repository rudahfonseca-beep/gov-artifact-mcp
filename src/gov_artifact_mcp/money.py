from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN

TWOPLACES = Decimal("0.01")


def parse_amount(raw: object) -> Decimal:
    if isinstance(raw, float):
        raise ValueError("valores float são rejeitados")
    if isinstance(raw, Decimal):
        value = raw
    elif isinstance(raw, int) and not isinstance(raw, bool):
        value = Decimal(raw)
    elif isinstance(raw, str):
        text = raw.strip()
        if not text:
            raise ValueError("valor vazio")
        try:
            value = Decimal(text)
        except InvalidOperation as exc:
            raise ValueError("valor decimal inválido") from exc
    else:
        raise ValueError("o valor deve ser uma string decimal")
    if not value.is_finite():
        raise ValueError("valor não finito")
    return value


def canonical(value: Decimal) -> str:
    normalized = value.normalize()
    text = format(normalized, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def money_text(value: Decimal) -> str:
    quantized = value.quantize(TWOPLACES, rounding=ROUND_HALF_EVEN)
    return format(quantized, "f")


def scale_factor(escala_moeda: str) -> Decimal:
    key = escala_moeda.strip().upper()
    if key == "MIL":
        return Decimal("1000")
    if key == "UNIDADE":
        return Decimal("1")
    raise ValueError(f"ESCALA_MOEDA não suportada: {escala_moeda}")

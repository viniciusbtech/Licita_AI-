"""Utilitários de CSV seguros para planilhas."""


def seguro_csv(valor: object) -> str:
    """Neutraliza injeção de fórmulas: texto iniciado por = + - @ vira texto literal."""
    s = "" if valor is None else str(valor)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s

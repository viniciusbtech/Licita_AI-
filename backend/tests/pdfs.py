"""Gera PDFs mínimos (texto selecionável) para os testes, sem depender de arquivos externos."""

import re


def _esc(t: str) -> str:
    return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def fazer_pdf(paginas: list[str]) -> bytes:
    """Uma string por página; "" gera página sem texto (como um PDF escaneado)."""
    objs: list[bytes] = []
    n = len(paginas)
    ids_pagina = [4 + 2 * i for i in range(n)]
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{i} 0 R" for i in ids_pagina)
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {n} >>".encode())
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
                b"/Encoding /WinAnsiEncoding >>")
    for i, texto in enumerate(paginas):
        pid = ids_pagina[i]
        linhas = [t for t in re.split(r"\n", texto)] if texto else []
        ops = ["BT", "/F1 11 Tf", "50 750 Td", "14 TL"]
        for linha in linhas:
            ops.append(f"({_esc(linha)}) Tj T*")
        ops.append("ET")
        fluxo = "\n".join(ops).encode("latin-1")
        objs.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {pid + 1} 0 R >>".encode()
        )
        objs.append(b"<< /Length %d >>\nstream\n" % len(fluxo) + fluxo + b"\nendstream")
    saida = bytearray(b"%PDF-1.4\n")
    offsets = []
    for num, corpo in enumerate(objs, start=1):
        offsets.append(len(saida))
        saida += f"{num} 0 obj\n".encode() + corpo + b"\nendobj\n"
    xref = len(saida)
    saida += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        saida += f"{off:010d} 00000 n \n".encode()
    saida += (f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
              .encode())
    return bytes(saida)


def palavras_de(texto: str) -> list[str]:
    return re.findall(r"\w{3,}", texto.lower())


def vetor_falso(texto: str, dim: int = 768) -> list[float]:
    """Embedding de teste: saco de palavras com hash estável, normalizado (cosseno útil)."""
    import hashlib
    import math

    v = [0.0] * dim
    for p in palavras_de(texto):
        v[int(hashlib.md5(p.encode()).hexdigest(), 16) % dim] += 1.0
    norma = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norma for x in v]


def embedder_falso(textos: list[str]) -> list[list[float]]:
    return [vetor_falso(t) for t in textos]

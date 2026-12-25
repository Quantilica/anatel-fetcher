"""Pytest configuration and fixtures for anatel-fetcher.

``FakeAnatel`` é um servidor HTTP local que imita os ZIPs do painel da Anatel: ``HEAD``
e
``GET`` com ``ETag`` (no estilo do IIS, ``"<hex>:<hex>"``), ``Last-Modified`` e
``Content-Length``, ``Range`` com ``If-Range``, ``If-None-Match`` (304) e uma falha
programável no meio do corpo (a conexão cai depois de N bytes). Os testes não usam a
rede.

As fixtures de ``tests/fixtures/<coleção>/*.csv`` são **recortes reais**: o cabeçalho e
12
linhas sorteadas (semente fixa) de cada membro dos ZIPs publicados em dezembro/2026, com
os
bytes originais (BOM, CRLF, ``;``, vírgula decimal). ``montar_zip`` os empacota com os
nomes
de membro da fonte, mais os membros que o conversor deixa de fora de propósito.
"""

from __future__ import annotations

import datetime as dt
import email.utils
import io
import re
import threading
import zipfile
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"

#: Membros de cada coleção (nome na fonte), todos com fixture em ``fixtures/<coleção>``.
MEMBROS: dict[str, tuple[str, ...]] = {
    "acessos-banda-larga": (
        "Acessos_Banda_Larga_Fixa_2007-2010.csv",
        "Acessos_Banda_Larga_Fixa_2019-2020.csv",
        "Acessos_Banda_Larga_Fixa_2021.csv",
        "Densidade_Banda_Larga_Fixa.csv",
    ),
    "acessos-movel": (
        "Acessos_Telefonia_Movel_2005-2018_Modalidade.csv",
        "Acessos_Telefonia_Movel_2005-2018_Tecnologia.csv",
        "Acessos_Telefonia_Movel_2019_1S.csv",
        "Densidade_Telefonia_Movel.csv",
    ),
    "acessos-fixa": (
        "Acessos_Telefonia_Fixa_Autorizadas.csv",
        "Acessos_Telefonia_Fixa_Concessionarias.csv",
        "Densidade_Telefonia_Fixa.csv",
    ),
    "acessos-tv": (
        "Acessos_TV_Assinatura.csv",
        "Densidade_TV_Assinatura.csv",
    ),
}

#: Membros que a fonte põe no ZIP e o conversor ignora de propósito.
BOM = b"\xef\xbb\xbf"
EXTRAS: dict[str, bytes] = {
    "Acessos_Banda_Larga_Fixa_Total.csv": BOM
    + b"Ano;M\xc3\xaas;Acessos\r\n2026;10;1\r\n",
    "Acessos_Banda_Larga_Fixa_2026_Colunas.csv": BOM + b"CNPJ;2026-01\r\n1;3\r\n",
    "Densidades.pdf": b"%PDF-1.4 sintetico\n",
}


def http_date(year: int, month: int, day: int) -> str:
    """``Last-Modified`` de meio-dia UTC no formato HTTP."""
    moment = dt.datetime(year, month, day, 12, 0, tzinfo=dt.UTC)
    return email.utils.format_datetime(moment, usegmt=True)


def _escrever(zf: zipfile.ZipFile, nome: str, conteudo: bytes) -> None:
    """Membro com data fixa: dois ``montar_zip`` seguidos dão os mesmos bytes."""
    info = zipfile.ZipInfo(nome, date_time=(2026, 12, 2, 10, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    zf.writestr(info, conteudo)


def montar_zip(
    colecao: str = "acessos-banda-larga",
    *,
    ignorar: tuple[str, ...] = (),
    extras: dict[str, bytes] | None = None,
) -> bytes:
    """O ZIP de teste de uma coleção: os membros com fixture mais os ``EXTRAS``."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for membro in MEMBROS[colecao]:
            if membro in ignorar:
                continue
            _escrever(zf, membro, (FIXTURES / colecao / membro).read_bytes())
        for nome, conteudo in {**EXTRAS, **(extras or {})}.items():
            _escrever(zf, nome, conteudo)
    return buffer.getvalue()


@dataclass
class Served:
    """Um arquivo servido: corpo, ``ETag`` e ``Last-Modified``."""

    body: bytes
    etag: str
    last_modified: str


@dataclass
class FakeAnatel:
    """Estado do servidor falso (mutável entre as chamadas do teste)."""

    files: dict[str, Served] = field(default_factory=dict)
    requests: Counter[tuple[str, str]] = field(default_factory=Counter)
    #: Cabeçalhos ``Range`` recebidos por caminho, na ordem.
    ranges: dict[str, list[str]] = field(default_factory=dict)
    #: ``If-Range`` recebidos por caminho, na ordem (``""`` quando ausente).
    if_ranges: dict[str, list[str]] = field(default_factory=dict)
    #: Respostas 304 dadas a um ``If-None-Match`` igual ao ``ETag``.
    nao_modificado: Counter[str] = field(default_factory=Counter)
    #: Caminho -> bytes a enviar na primeira resposta ``GET`` completa antes de derrubar
    #: a
    #: conexão (uma vez só: a retomada passa).
    cortar_em: dict[str, int] = field(default_factory=dict)
    base: str = ""

    def count(self, method: str, path: str) -> int:
        """Quantas requisições ``method`` chegaram a ``path``."""
        return self.requests[(method, path)]


_RANGE = re.compile(r"bytes=(\d*)-(\d*)")


def _make_handler(state: FakeAnatel) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args: object) -> None:  # silencia o stderr
            return

        def _send(
            self, status: int, body: bytes, headers: dict[str, str], *, cortar: int = -1
        ) -> None:
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command == "HEAD":
                return
            if cortar >= 0:
                self.wfile.write(body[:cortar])
                self.wfile.flush()
                self.close_connection = True
                self.connection.shutdown(2)
                return
            self.wfile.write(body)

        def _serve(self) -> None:
            path = self.path.split("?", 1)[0]
            state.requests[(self.command, path)] += 1
            served = state.files.get(path)
            if served is None:
                self._send(404, b"not found", {"Content-Type": "text/plain"})
                return
            headers = {
                "Content-Type": "application/x-zip-compressed",
                "ETag": served.etag,
                "Last-Modified": served.last_modified,
                "Accept-Ranges": "bytes",
            }
            pedido = self.headers.get("If-None-Match")
            if pedido is not None and pedido == served.etag:
                state.nao_modificado[path] += 1
                self.send_response(304)
                self.send_header("ETag", served.etag)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            body, status = served.body, 200
            achado = _RANGE.fullmatch(self.headers.get("Range", ""))
            if self.command == "GET":
                state.ranges.setdefault(path, []).append(self.headers.get("Range", ""))
                state.if_ranges.setdefault(path, []).append(
                    self.headers.get("If-Range", "")
                )
            validador = self.headers.get("If-Range")
            range_vale = validador is None or validador == served.etag
            if achado and self.command == "GET" and range_vale:
                ini, fim = achado.groups()
                inicio = int(ini) if ini else max(len(body) - int(fim), 0)
                ultimo = int(fim) if ini and fim else len(body) - 1
                headers["Content-Range"] = f"bytes {inicio}-{ultimo}/{len(body)}"
                body, status = body[inicio : ultimo + 1], 206
            cortar = -1
            if self.command == "GET" and status == 200 and path in state.cortar_em:
                cortar = state.cortar_em.pop(path)
            self._send(status, body, headers, cortar=cortar)

        def do_GET(self) -> None:  # noqa: N802
            self._serve()

        def do_HEAD(self) -> None:  # noqa: N802
            self._serve()

    return Handler


@pytest.fixture
def fake_anatel() -> Iterator[FakeAnatel]:
    """Servidor falso da Anatel, em ``127.0.0.1`` numa porta livre."""
    state = FakeAnatel()
    server = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(state))
    state.base = f"http://127.0.0.1:{server.server_address[1]}"
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
    )
    thread.start()
    try:
        yield state
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture
def escrever_zip(tmp_path: Path) -> Callable[..., Path]:
    """Grava o ZIP de uma coleção como bruto e devolve a raiz do bruto.

    O arquivo segue a convenção do ``DataRepository``:
    ``<coleção>/<coleção>@<AAAAMMDD>.zip``.
    """

    def escrever(
        colecao: str, conteudo: bytes | None = None, *, carimbo: str = "20261202"
    ) -> Path:
        raiz = tmp_path / "raw"
        pasta = raiz / colecao
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / f"{colecao}@{carimbo}.zip").write_bytes(
            conteudo if conteudo is not None else montar_zip(colecao)
        )
        return raiz

    return escrever

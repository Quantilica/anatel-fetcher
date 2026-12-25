"""Sync dos ZIPs com servidor falso: frescor por ETag, versões novas e retomada por
Range.

Os ZIPs da Anatel pesam de 95 MB a 3,3 GB: a regra de ouro é não baixar de novo o que
não
mudou (``HEAD`` com ``ETag``; o servidor responde 304 a ``If-None-Match``), baixar o ZIP
inteiro como versão nova quando muda, e retomar por ``Range`` o download que a conexão
derrubou, sem recomeçar do zero.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from conftest import MEMBROS, FakeAnatel, Served, http_date, montar_zip
from quantilica.core.http import (
    HostPolicy,
    HttpClient,
    HttpStatusError,
    remote_zip_members,
)
from quantilica.core.manifests import read_manifest_sidecar

from anatel_fetcher import catalog
from anatel_fetcher.catalog import list_datasets
from anatel_fetcher.plugin import fetcher

GRUPO = "acessos-banda-larga"
PATH = "/dadosabertos/paineis_de_dados/acessos/acessos_banda_larga_fixa.zip"


def serve(fake: FakeAnatel, etag: str, dia: int, *, corpo: bytes | None = None) -> None:
    fake.files[PATH] = Served(
        corpo if corpo is not None else montar_zip(GRUPO),
        etag,
        http_date(2026, 12, dia),
    )


@pytest.fixture
def app(fake_anatel: FakeAnatel, monkeypatch: pytest.MonkeyPatch):
    """O ``fetcher`` do pacote apontado para o servidor falso."""
    entrada = {**list_datasets(GRUPO)[0], "url": fake_anatel.base + PATH}
    monkeypatch.setitem(catalog.GROUPS[GRUPO], "entries", [entrada])
    client = HttpClient(
        emulate_browser=True, attempts=3, retry_base_delay=0.0, jitter=0.0
    )
    client.host_policies["127.0.0.1"] = HostPolicy(min_interval=0.0)
    monkeypatch.setattr(fetcher, "client", client)
    return fetcher


def sync(app, out: Path):
    entradas = list_datasets(GRUPO)
    assert len(entradas) == 1
    resultado = app.download_datasets(entradas, out, workers=1)
    return resultado, app.last_download_stats.transferred


def zips(out: Path) -> list[str]:
    return sorted(p.name for p in out.rglob("*.zip"))


def test_catalogo_baixa_o_zip_em_pasta_da_colecao(
    app, fake_anatel: FakeAnatel, tmp_path: Path
) -> None:
    out = tmp_path / "raw"
    serve(fake_anatel, '"a:1"', 2)

    (baixados, total, erros), transferidos = sync(app, out)

    assert (baixados, total, erros, transferidos) == (1, 1, [], 1)
    assert zips(out) == [f"{GRUPO}@20261202.zip"]
    arquivo = out / GRUPO / f"{GRUPO}@20261202.zip"
    manifesto = read_manifest_sidecar(arquivo)
    assert manifesto is not None
    assert manifesto.url.endswith(PATH)
    assert arquivo.read_bytes() == montar_zip(GRUPO)
    assert fake_anatel.count("GET", PATH) == 1


def test_nao_mudou_nao_baixa_de_novo(
    app, fake_anatel: FakeAnatel, tmp_path: Path
) -> None:
    out = tmp_path / "raw"
    serve(fake_anatel, '"a:1"', 2)
    sync(app, out)
    assert fake_anatel.count("GET", PATH) == 1

    (_, _, erros), transferidos = sync(app, out)  # mesmo ETag, mesmo carimbo

    assert erros == []
    assert zips(out) == [f"{GRUPO}@20261202.zip"]
    assert fake_anatel.count("GET", PATH) == 1  # nenhum GET novo
    assert fake_anatel.count("HEAD", PATH) >= 1  # a decisão veio do HEAD
    assert transferidos == 0  # a entrada foi conferida, não transferida


def test_etag_gravado_no_manifesto_da_304_na_condicional(
    app, fake_anatel: FakeAnatel, tmp_path: Path
) -> None:
    """O ``ETag`` do sidecar é o que a fonte aceita em ``If-None-Match`` (304)."""
    out = tmp_path / "raw"
    serve(fake_anatel, '"a:1"', 2)
    sync(app, out)
    manifesto = read_manifest_sidecar(out / GRUPO / f"{GRUPO}@20261202.zip")
    assert manifesto is not None
    etag = manifesto.source_meta.etag if manifesto.source_meta else None
    assert etag == '"a:1"'

    with pytest.raises(HttpStatusError) as exc:
        app.client.get(
            fake_anatel.base + PATH, headers={"If-None-Match": etag}
        )  # o cliente do core trata 304 como status de erro

    assert exc.value.status_code == 304
    assert fake_anatel.nao_modificado[PATH] == 1


def test_etag_novo_baixa_o_zip_inteiro_como_versao_nova(
    app, fake_anatel: FakeAnatel, tmp_path: Path
) -> None:
    out = tmp_path / "raw"
    serve(fake_anatel, '"a:1"', 2)
    sync(app, out)

    # Mês novo: o ZIP todo é regerado.
    serve(
        fake_anatel,
        '"b:2"',
        9,
        corpo=montar_zip(GRUPO, ignorar=("Densidade_Banda_Larga_Fixa.csv",)),
    )
    (baixados, _, erros), transferidos = sync(app, out)

    assert (baixados, erros, transferidos) == (1, [], 1)
    assert zips(out) == [
        f"{GRUPO}@20261202.zip",
        f"{GRUPO}@20261209.zip",
    ]  # nada se apaga
    assert fake_anatel.count("GET", PATH) == 2
    assert (out / GRUPO / f"{GRUPO}@20261202.zip").read_bytes() == montar_zip(GRUPO)


def test_download_interrompido_retoma_por_range(
    app, fake_anatel: FakeAnatel, tmp_path: Path
) -> None:
    """A conexão cai no meio do corpo: o cliente pede o resto por ``Range`` (com
    ``If-Range`` do ``ETag``), sem recomeçar, e o arquivo final é idêntico ao ZIP."""
    out = tmp_path / "raw"
    # Um ZIP de uns 3 MB (o PDF de metodologia, incompressível, engorda o corpo): com o
    # corpo de poucos KB a conexão cairia antes de o cliente ter o que retomar.
    pesado = b"".join(hashlib.sha256(str(i).encode()).digest() for i in range(1 << 16))
    corpo = montar_zip(GRUPO, extras={"Densidades.pdf": pesado})
    serve(fake_anatel, '"a:1"', 2, corpo=corpo)
    corte = len(corpo) // 2
    fake_anatel.cortar_em[PATH] = corte

    (baixados, _, erros), _ = sync(app, out)

    assert (baixados, erros) == (1, [])
    arquivo = out / GRUPO / f"{GRUPO}@20261202.zip"
    assert arquivo.read_bytes() == corpo
    pedidos = fake_anatel.ranges[PATH]
    assert len(pedidos) >= 2  # o GET cortado e a retomada
    assert pedidos[-1].startswith("bytes=") and pedidos[-1] != ""
    inicio = int(pedidos[-1].removeprefix("bytes=").split("-")[0])
    assert 0 < inicio <= corte  # retomou de onde parou, não do zero
    assert fake_anatel.if_ranges[PATH][-1] == '"a:1"'
    assert list(arquivo.parent.glob(".*tmp")) == []  # nada pela metade fica para trás


def test_membros_do_zip_se_leem_pela_cauda_com_range(
    app, fake_anatel: FakeAnatel
) -> None:
    """A fonte aceita ``Range``: o diretório central do ZIP se lê sem baixá-lo."""
    serve(fake_anatel, '"a:1"', 2)

    membros = remote_zip_members(app.client, fake_anatel.base + PATH)

    nomes = {m.name for m in membros}
    assert set(MEMBROS[GRUPO]) <= nomes
    assert "Acessos_Banda_Larga_Fixa_Total.csv" in nomes
    assert all(m.crc and m.size for m in membros)

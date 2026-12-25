"""Conversor do lake: coleções, membros, partições, inventário e falhas."""

from __future__ import annotations

import io
import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import FIXTURES, MEMBROS, montar_zip
from quantilica.core import identifiers
from quantilica.core.lake import converter_inventory

from anatel_fetcher.catalog import list_datasets
from anatel_fetcher.lake import (
    COLECOES,
    IGNORADOS,
    SOURCE_ID,
    SPECS,
    TABELAS,
    _glob_exato,
    converter,
)

R1 = [
    "acessos-banda-larga",
    "acessos-banda-larga-densidade",
    "acessos-movel",
    "acessos-movel-historico-modalidade",
    "acessos-movel-historico-tecnologia",
    "acessos-movel-densidade",
    "acessos-fixa-autorizadas",
    "acessos-fixa-concessionarias",
    "acessos-fixa-densidade",
    "acessos-tv",
    "acessos-tv-densidade",
]

BrutoEscrito = Callable[..., Path]


def _gravados(lake: Path) -> list[str]:
    return sorted(p.name for p in (lake / SOURCE_ID).iterdir() if p.is_dir())


def _tudo(tmp_path: Path, escrever: BrutoEscrito) -> Path:
    """O bruto com os quatro ZIPs de fixture."""
    for colecao in MEMBROS:
        escrever(colecao)
    return tmp_path / "raw"


def test_converter_metadata() -> None:
    """Verify converter source_id and dataset list."""
    assert converter.source_id == "anatel" == SOURCE_ID
    assert converter.datasets() == list(SPECS) == [t.dataset_id for t in TABELAS] == R1


def test_converter_empty_dir(tmp_path: Path) -> None:
    """Test convert with empty input directory."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(raw_dir, lake_dir)
    assert res.converted == 0
    assert res.skipped == 0
    assert not res.errors


def test_ids_pela_gramatica_com_a_colecao() -> None:
    """Os ids são a coleção (``acessos-movel``) ou ``<coleção>-<tabela>``."""
    for tabela in TABELAS:
        assert (
            identifiers.check_dataset_id(
                tabela.dataset_id,
                source_id="anatel",
                collection=tabela.colecao,
                strict=True,
            )
            == []
        )


def test_pastas_do_bruto_e_datasets_do_lake_se_ligam_pela_colecao() -> None:
    """Quatro pastas (as coleções) alimentam os onze datasets."""
    pastas = {entry["group"] for entry in list_datasets()}
    assert pastas == set(COLECOES)
    problemas = identifiers.check_lake_linkage(
        pastas,
        converter.datasets(),
        collections={c: list(ids) for c, ids in COLECOES.items()},
        strict=True,
    )
    assert problemas == []


def test_declaracao_do_conversor_e_o_que_ele_grava(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    """``datasets()`` lista tudo o que o conversor grava, e só isso."""
    lake = tmp_path / "lake"

    res = converter.convert(_tudo(tmp_path, escrever_zip), lake)

    assert res.errors == []
    assert _gravados(lake) == sorted(converter.datasets())
    problemas = identifiers.check_declared_outputs(
        converter.datasets(), _gravados(lake), strict=True
    )
    assert problemas == []


def test_o_zip_de_fixture_traz_o_que_a_fonte_traz_e_o_conversor_ignora() -> None:
    """Totais, largos e PDF estão no ZIP e não viram dataset (só bruto)."""
    with zipfile.ZipFile(io.BytesIO(montar_zip("acessos-banda-larga"))) as zf:
        nomes = zf.namelist()
    ignorados = [n for n in nomes if any(p.fullmatch(n) for p in IGNORADOS)]
    assert sorted(ignorados) == [
        "Acessos_Banda_Larga_Fixa_2026_Colunas.csv",
        "Acessos_Banda_Larga_Fixa_Total.csv",
        "Densidades.pdf",
    ]
    tabelas = [t for t in TABELAS if t.colecao == "acessos-banda-larga"]
    lidos = [n for n in nomes if any(t.casa(n) for t in tabelas)]
    assert sorted(lidos) == sorted(MEMBROS["acessos-banda-larga"])


def test_pedir_a_colecao_converte_todas_as_tabelas_dela(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    """``--dataset acessos-fixa`` (pasta do bruto que não é dataset) pede as 3."""
    raiz = _tudo(tmp_path, escrever_zip)

    res = converter.convert(raiz, tmp_path / "lake", datasets=["acessos-fixa"])

    assert res.errors == []
    assert _gravados(tmp_path / "lake") == sorted(COLECOES["acessos-fixa"])


def test_o_id_da_tabela_principal_pede_so_a_tabela(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    """``acessos-movel`` é a coleção e o dataset principal: pedi-lo converte só ele."""
    raiz = _tudo(tmp_path, escrever_zip)

    res = converter.convert(raiz, tmp_path / "lake", datasets=["acessos-movel"])

    assert res.errors == []
    assert _gravados(tmp_path / "lake") == ["acessos-movel"]


def test_pedir_uma_tabela_converte_so_ela(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    lake = tmp_path / "lake"

    res = converter.convert(
        _tudo(tmp_path, escrever_zip), lake, datasets=["acessos-tv-densidade"]
    )

    assert (res.converted, res.errors) == (1, [])
    assert _gravados(lake) == ["acessos-tv-densidade"]


def test_dataset_desconhecido_e_erro(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    res = converter.convert(
        _tudo(tmp_path, escrever_zip), tmp_path / "lake", datasets=["nao-existe"]
    )

    assert res.errors == ["dataset desconhecido: nao-existe"]


# --- partição pelo membro
# --------------------------------------------------------------


def _particoes(lake: Path, dataset_id: str) -> list[str]:
    raiz = lake / SOURCE_ID / dataset_id
    return sorted(str(p.relative_to(raiz).parent) for p in raiz.rglob("*.parquet"))


def test_banda_larga_particiona_pelo_periodo_do_membro(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    """O biênio (``2007-2010``) e o ano (``2021``) vêm do nome do membro."""
    lake = tmp_path / "lake"

    converter.convert(
        _tudo(tmp_path, escrever_zip), lake, datasets=["acessos-banda-larga"]
    )

    assert _particoes(lake, "acessos-banda-larga") == [
        "periodo=2007-2010",
        "periodo=2019-2020",
        "periodo=2021",
    ]


def test_movel_particiona_por_ano_e_semestre_do_membro(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    lake = tmp_path / "lake"
    zip_movel = montar_zip(
        "acessos-movel",
        extras={
            "Acessos_Telefonia_Movel_2026_2S.csv": (
                FIXTURES / "acessos-movel" / "Acessos_Telefonia_Movel_2019_1S.csv"
            ).read_bytes()
        },
    )
    escrever_zip("acessos-movel", zip_movel)

    res = converter.convert(tmp_path / "raw", lake, datasets=["acessos-movel"])

    assert res.errors == []
    assert _particoes(lake, "acessos-movel") == [
        "ano=2019/semestre=S1",
        "ano=2026/semestre=S2",
    ]


@pytest.mark.parametrize(
    "dataset_id",
    [
        "acessos-banda-larga-densidade",
        "acessos-movel-historico-modalidade",
        "acessos-movel-historico-tecnologia",
        "acessos-movel-densidade",
        "acessos-fixa-autorizadas",
        "acessos-fixa-concessionarias",
        "acessos-fixa-densidade",
        "acessos-tv",
        "acessos-tv-densidade",
    ],
)
def test_membro_com_todos_os_anos_fica_sem_particao(
    tmp_path: Path, escrever_zip: BrutoEscrito, dataset_id: str
) -> None:
    """O CSV traz todos os anos e o ``LakeWriter`` não particiona por linha."""
    lake = tmp_path / "lake"

    converter.convert(_tudo(tmp_path, escrever_zip), lake, datasets=[dataset_id])

    assert _particoes(lake, dataset_id) == ["."]
    assert SPECS[dataset_id].partition_keys == ()


def test_virada_de_ano_membro_novo_vira_particao_sem_mudar_o_codigo(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    """Em 2027 o ZIP traz ``..._2027.csv``: partição nova, as antigas intactas.

    O catálogo não enumera períodos (um ZIP por serviço); quem enumera é o diretório
    central do ZIP, lido na conversão.
    """
    lake = tmp_path / "lake"
    base = montar_zip("acessos-banda-larga")
    escrever_zip("acessos-banda-larga", base, carimbo="20261202")
    primeira = converter.convert(
        tmp_path / "raw", lake, datasets=["acessos-banda-larga"]
    )
    assert (primeira.converted, primeira.errors) == (3, [])

    novo = montar_zip(
        "acessos-banda-larga",
        extras={
            "Acessos_Banda_Larga_Fixa_2027.csv": (
                FIXTURES / "acessos-banda-larga" / "Acessos_Banda_Larga_Fixa_2021.csv"
            ).read_bytes()
        },
    )
    escrever_zip("acessos-banda-larga", novo, carimbo="20270102")
    segunda = converter.convert(
        tmp_path / "raw", lake, datasets=["acessos-banda-larga"]
    )

    assert segunda.errors == []
    assert _particoes(lake, "acessos-banda-larga") == [
        "periodo=2007-2010",
        "periodo=2019-2020",
        "periodo=2021",
        "periodo=2027",
    ]


# --- idempotência e falhas
# ---------------------------------------------------------------


def test_segunda_execucao_nao_reconverte(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    raiz = _tudo(tmp_path, escrever_zip)
    lake = tmp_path / "lake"

    primeira = converter.convert(raiz, lake)
    segunda = converter.convert(raiz, lake)

    assert primeira.errors == [] and segunda.errors == []
    assert primeira.skipped == 0 and primeira.converted == 13  # 11 tabelas, 3+3 membros
    assert (segunda.converted, segunda.skipped) == (0, 13)


def test_membro_ausente_do_zip_e_aviso_que_cita_a_tabela(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    """A tabela que a fonte tirou do ZIP avisa sem derrubar as outras."""
    sem_densidade = montar_zip("acessos-tv", ignorar=("Densidade_TV_Assinatura.csv",))
    escrever_zip("acessos-tv", sem_densidade)

    res = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert (res.converted, res.errors) == (1, [])
    assert any("acessos-tv-densidade" in w for w in res.warnings)


def test_membro_que_nenhuma_tabela_reconhece_vira_aviso(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    zip_novo = montar_zip(
        "acessos-tv",
        extras={"Acessos_TV_Assinatura_Nova_Tabela.csv": b"a;b\r\n1;2\r\n"},
    )
    escrever_zip("acessos-tv", zip_novo)

    res = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert res.errors == []
    avisos = [w for w in res.warnings if "Nova_Tabela" in w]
    assert len(avisos) == 1
    assert "só no bruto" in avisos[0]
    # os ignorados de propósito (total, largo e PDF) não avisam
    assert not any("_Total" in w or "Colunas" in w or ".pdf" in w for w in res.warnings)


def test_zip_ilegivel_e_erro_que_cita_o_arquivo(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    escrever_zip("acessos-tv", b"<html>Cloudflare</html>")

    res = converter.convert(tmp_path / "raw", tmp_path / "lake")

    assert res.converted == 0
    assert any("acessos-tv@20261202.zip" in e for e in res.errors)


def test_inventory_marca_o_zip_vigente_e_o_superado(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    escrever_zip("acessos-tv", carimbo="20261102")
    raiz = escrever_zip("acessos-tv", carimbo="20261202")

    plano = converter_inventory(converter, raiz)

    assert plano is not None
    por_nome = {p.path.name: p for p in plano}
    assert por_nome["acessos-tv@20261202.zip"].dataset == "acessos-tv"
    assert por_nome["acessos-tv@20261202.zip"].skip_reason is None
    assert por_nome["acessos-tv@20261102.zip"].skip_reason == "superado"


def test_inventory_sem_pasta_do_bruto_e_vazio(tmp_path: Path) -> None:
    assert converter_inventory(converter, tmp_path) == []


def test_so_o_zip_vigente_alimenta_o_lake(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    """Duas versões do ZIP: o Parquet sai da mais nova (``select_current``)."""
    escrever_zip(
        "acessos-tv",
        montar_zip("acessos-tv", ignorar=("Densidade_TV_Assinatura.csv",)),
        carimbo="20261102",
    )
    raiz = escrever_zip("acessos-tv", carimbo="20261202")

    res = converter.convert(raiz, tmp_path / "lake", datasets=["acessos-tv-densidade"])

    assert (res.converted, res.errors) == (1, [])


def test_glob_exato_nao_expande_curingas() -> None:
    import fnmatch

    assert fnmatch.fnmatchcase("a[1].csv", _glob_exato("a[1].csv"))
    assert not fnmatch.fnmatchcase("a1.csv", _glob_exato("a[1].csv"))
    assert not fnmatch.fnmatchcase("axb.csv", _glob_exato("a?b.csv"))


def test_spec_base_nao_particiona_por_arquivo() -> None:
    """A partição vem do membro: pedir à spec a partição do arquivo é erro claro."""
    with pytest.raises(ValueError, match="vem do membro"):
        SPECS["acessos-movel"].partitions_from(Path("acessos-movel@20261202.zip"))


def test_dialeto_de_aspas_declarado_na_spec() -> None:
    """Todo dataset declara aspas duplas escapadas por aspas duplas.

    Sem isso a detecção do DuckDB pode escolher ``'`` como escape e o analytics
    (0.26 em diante) recusa a conversão com ``LakeError``.
    """
    assert {(s.quote, s.escape) for s in SPECS.values()} == {('"', '"')}

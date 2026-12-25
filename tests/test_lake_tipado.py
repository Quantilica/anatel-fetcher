"""Parquet tipado do lake: contrato de colunas, tipos, rodapé, fidelidade e falhas de
cast.

Os CSVs de ``tests/fixtures`` são recortes reais (cabeçalho e 12 linhas sorteadas de
cada
membro dos ZIPs de dezembro/2026): o teste de fidelidade compara cada célula do Parquet
com
a do CSV.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Callable
from importlib import resources
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")

import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from conftest import FIXTURES, MEMBROS, montar_zip  # noqa: E402
from quantilica.analytics.lake import check_dataset  # noqa: E402
from quantilica.analytics.lake_nomes import (  # noqa: E402
    nome_conforma,
    tipo_logico_de_arrow,
    tipos_logicos_esperados,
)
from quantilica.analytics.schema import DataContract  # noqa: E402
from quantilica.core import docs  # noqa: E402

from anatel_fetcher.lake import (  # noqa: E402
    SOURCE_ID,
    SPECS,
    TABELAS,
    contrato,
    converter,
)

DATASETS = list(SPECS)
COLECAO_DE = {t.dataset_id: t.colecao for t in TABELAS}
MEMBRO_DE = {t.dataset_id: t for t in TABELAS}

# Tipo do contrato -> tipo Arrow que o conversor grava.
ARROW = {"string": "string", "int32": "int32", "float64": "double"}

BrutoEscrito = Callable[..., Path]


def _parquets(lake: Path, dataset_id: str) -> list[Path]:
    return sorted((lake / SOURCE_ID / dataset_id).rglob("*.parquet"))


def _converter(
    tmp_path: Path,
    escrever: BrutoEscrito,
    dataset_id: str,
    zip_bytes: bytes | None = None,
) -> tuple[object, Path]:
    colecao = COLECAO_DE[dataset_id]
    raiz = escrever(colecao, zip_bytes)
    lake = tmp_path / "lake"
    resultado = converter.convert(raiz, lake, datasets=[dataset_id])
    return resultado, lake


def _linhas_do_csv(colecao: str, nome: str) -> list[dict[str, str]]:
    texto = (FIXTURES / colecao / nome).read_bytes().decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(texto, newline=""), delimiter=";"))


def _membros_do_dataset(dataset_id: str) -> list[str]:
    tabela = MEMBRO_DE[dataset_id]
    return [m for m in MEMBROS[tabela.colecao] if tabela.casa(m)]


# --- contratos empacotados
# -----------------------------------------------------------------


def test_um_contrato_por_dataset() -> None:
    pasta = resources.files("anatel_fetcher") / "contratos"
    nomes = {
        item.name.removesuffix(".columns.toml")
        for item in pasta.iterdir()
        if item.name.endswith(".columns.toml")
    }
    assert nomes == set(DATASETS)  # sem contrato órfão nem dataset sem contrato


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_contrato_empacotado_e_achado_por_importlib_resources(dataset_id: str) -> None:
    raiz = resources.files("anatel_fetcher")
    recurso = raiz / "contratos" / f"{dataset_id}.columns.toml"
    assert recurso.is_file()

    c = contrato(dataset_id)

    assert isinstance(c, DataContract)
    assert c.dataset_id == dataset_id
    assert c.version == 2
    assert c.conformado
    assert c.colunas_extras == "erro"
    assert contrato(dataset_id) is c  # em cache
    assert SPECS[dataset_id].resolved_contract() is c


def test_contrato_ausente_e_erro() -> None:
    with pytest.raises(FileNotFoundError, match="nao-existe"):
        contrato("nao-existe")


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_definicao_nomes_e_descricoes(dataset_id: str) -> None:
    c = contrato(dataset_id)

    c.check_definition()
    for f in c.fields:
        assert f.description, f"{dataset_id}.{f.name} sem descricao"
        assert f.description.rstrip().endswith("."), f"{dataset_id}.{f.name}"
        assert f.nome_na_fonte, f"{dataset_id}.{f.name} sem nome_na_fonte"
        assert nome_conforma(f.name), f"{dataset_id}.{f.name} fora do padrão"
        assert f.tipo in ARROW, f"{dataset_id}.{f.name}: {f.tipo}"
        if f.tipo in ("int32", "float64"):
            assert f.unidade, f"{dataset_id}.{f.name} sem unidade"


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_contrato_sobrevive_a_ida_e_volta_pelo_toml(dataset_id: str) -> None:
    c = contrato(dataset_id)

    de_novo = DataContract.from_toml(c.to_toml())

    assert de_novo.sha256() == c.sha256()
    assert [f.name for f in de_novo.fields] == [f.name for f in c.fields]


def test_codigos_sao_texto_para_manter_os_zeros_a_esquerda() -> None:
    """CNPJ (14) e código IBGE (7) nunca são inteiro (zeros à esquerda, ``0000000``)."""
    for dataset_id in DATASETS:
        for f in contrato(dataset_id).fields:
            if f.name in ("cnpj", "codigo_municipio_ibge") or f.name.startswith(
                "codigo_"
            ):
                assert f.tipo == "string", f"{dataset_id}.{f.name}"


# --- uma conversão por dataset
# --------------------------------------------------------------


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_dataset_sai_com_os_nomes_e_tipos_do_contrato(
    tmp_path: Path, escrever_zip: BrutoEscrito, dataset_id: str
) -> None:
    resultado, lake = _converter(tmp_path, escrever_zip, dataset_id)

    assert resultado.errors == []  # type: ignore[attr-defined]
    parquets = _parquets(lake, dataset_id)
    assert len(parquets) == len(_membros_do_dataset(dataset_id))
    particoes = set(SPECS[dataset_id].partition_keys)
    campos = [f for f in contrato(dataset_id).fields if f.name not in particoes]
    for parquet in parquets:
        schema = pq.read_schema(parquet)
        meta = {k.decode(): v.decode() for k, v in (schema.metadata or {}).items()}
        ausentes = set(json.loads(meta.get("quantilica.missing_columns", "[]")))
        esperados = [f for f in campos if f.name not in ausentes]
        assert schema.names == [f.name for f in esperados]  # ordem do contrato
        for campo in esperados:
            assert str(schema.field(campo.name).type) == ARROW[campo.tipo], campo.name
        for f in schema:
            assert not pa.types.is_large_string(f.type), f.name
            assert not pa.types.is_null(f.type), f.name
            assert not pa.types.is_dictionary(f.type), f.name
            esperado = tipos_logicos_esperados(f.name)
            if esperado is not None:
                assert tipo_logico_de_arrow(str(f.type)) in esperado, f.name
    assert check_dataset(lake / SOURCE_ID / dataset_id) == []


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_rodape_registra_esquema_contrato_e_conversor(
    tmp_path: Path, escrever_zip: BrutoEscrito, dataset_id: str
) -> None:
    _, lake = _converter(tmp_path, escrever_zip, dataset_id)

    for parquet in _parquets(lake, dataset_id):
        meta = {
            k.decode(): v.decode()
            for k, v in (pq.read_schema(parquet).metadata or {}).items()
        }
        assert meta["quantilica.schema_version"] == "2"
        assert meta["quantilica.contract.version"] == "2"
        assert meta["quantilica.contract.id"] == dataset_id
        assert meta["quantilica.contract.sha256"] == contrato(dataset_id).sha256()
        assert meta["quantilica.source_id"] == SOURCE_ID
        assert "anatel-fetcher" in meta["quantilica.converter"]
        assert not json.loads(meta.get("quantilica.cast_nulls", "{}"))
        # a origem é o ZIP inteiro (o que o ledger e a auditoria conhecem)
        assert meta["quantilica.origin_file"].endswith(".zip")
    descritor = json.loads(
        (lake / SOURCE_ID / dataset_id / "_dataset.json").read_text()
    )
    assert descritor["schema_version"] == 2
    assert descritor["dataset_id"] == dataset_id
    assert descritor["partition_keys"] == list(SPECS[dataset_id].partition_keys)


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_esquema_de_referencia_da_documentacao_e_o_que_a_conversao_grava(
    tmp_path: Path, escrever_zip: BrutoEscrito, dataset_id: str
) -> None:
    """``docs/datasets/<id>.schema.json`` acompanha o contrato e o Parquet."""
    _, lake = _converter(tmp_path, escrever_zip, dataset_id)
    pagina = (
        Path(__file__).parents[1] / "docs" / "datasets" / f"{dataset_id}.schema.json"
    )

    gravado = json.loads(pagina.read_text(encoding="utf-8"))
    real = docs.schema_from_lake(lake, SOURCE_ID, dataset_id)

    assert gravado["particoes"] == real["particoes"]
    assert [(c["nome"], c["tipos"]) for c in gravado["colunas"]] == [
        (c["nome"], c["tipos"]) for c in real["colunas"]
    ]


# --- fidelidade: o Parquet é o CSV, célula a célula
# -----------------------------------------


def _converte_celula(tipo: str, valor: str) -> object:
    valor = valor.strip()
    if valor == "":
        return None
    if tipo == "int32":
        return int(valor)
    if tipo == "float64":
        return float(valor.replace(",", "."))
    return valor


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_fidelidade_linhas_e_valores_do_parquet_sao_os_do_csv(
    tmp_path: Path, escrever_zip: BrutoEscrito, dataset_id: str
) -> None:
    """Linhas do bruto = linhas do Parquet por membro, com os valores do CSV."""
    _, lake = _converter(tmp_path, escrever_zip, dataset_id)
    c = contrato(dataset_id)
    por_nome = {f.name: f for f in c.fields}
    tabela = MEMBRO_DE[dataset_id]
    chaves = set(SPECS[dataset_id].partition_keys)

    for membro in _membros_do_dataset(dataset_id):
        csv_linhas = _linhas_do_csv(tabela.colecao, membro)
        assert 12 <= len(csv_linhas) <= 14  # 12 sorteadas e até 2 com aspas
        particao = tabela.particao(tabela.casa(membro))  # type: ignore[arg-type]
        caminho = "/".join(
            f"{k}={particao[k]}" for k in SPECS[dataset_id].partition_keys
        )
        [parquet] = (lake / SOURCE_ID / dataset_id / caminho).glob("*.parquet")
        linhas = pq.read_table(parquet, partitioning=None).to_pylist()
        assert len(linhas) == len(csv_linhas) == pq.read_metadata(parquet).num_rows

        esperadas = []
        for bruta in csv_linhas:
            linha: dict[str, object] = {}
            for f in c.fields:
                if f.name in chaves:
                    continue
                fonte = next(
                    (k for k in bruta if _norm(k) == _norm(f.nome_na_fonte[0])), None
                )
                if fonte is not None:
                    linha[f.name] = _converte_celula(f.tipo, bruta[fonte])
            esperadas.append(linha)
        assert sorted(map(_chave, linhas)) == sorted(map(_chave, esperadas))
        assert por_nome  # o contrato tem colunas


def _norm(texto: str) -> str:
    import unicodedata

    base = unicodedata.normalize("NFKD", texto)
    return "".join(ch for ch in base if ch.isalnum() and ord(ch) < 128).lower()


def _chave(linha: dict[str, object]) -> str:
    return json.dumps(linha, sort_keys=True, default=str)


def test_aspas_do_csv_nao_comem_o_apostrofo_do_nome(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    """``"Santa Bárbara d'Oeste"`` (entre aspas por causa do apóstrofo) chega inteiro.

    A detecção automática de dialeto do DuckDB escolhe ``'`` como escape e entrega
    ``Santa Bárbara dOeste`` (e no BL 2026 derruba o membro): o conversor fixa aspas
    duplas.
    """
    _, lake = _converter(tmp_path, escrever_zip, "acessos-banda-larga")
    nomes = set()
    for parquet in _parquets(lake, "acessos-banda-larga"):
        nomes |= {
            r["nome_municipio"]
            for r in pq.read_table(parquet, partitioning=None).to_pylist()
        }
    assert {"São Jorge d'Oeste", "Alta Floresta D'Oeste"} <= nomes


def test_zeros_a_esquerda_e_codigos_continuam_texto(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    """``0000000`` (Brasil, na densidade) e o CNPJ de 14 dígitos não viram número."""
    _, lake = _converter(tmp_path, escrever_zip, "acessos-banda-larga-densidade")
    [parquet] = _parquets(lake, "acessos-banda-larga-densidade")
    codigos = {
        r["codigo_municipio_ibge"]
        for r in pq.read_table(parquet, partitioning=None).to_pylist()
    }
    # a densidade traz linhas só com ano, mês e nível (o resto vazio): o código é nulo
    assert None in codigos
    assert all(isinstance(c, str) and len(c) == 7 for c in codigos - {None})

    _, lake2 = _converter(tmp_path / "b", escrever_zip, "acessos-fixa-autorizadas")
    [p2] = _parquets(lake2, "acessos-fixa-autorizadas")
    cnpjs = {r["cnpj"] for r in pq.read_table(p2, partitioning=None).to_pylist()}
    assert all(isinstance(c, str) and len(c) == 14 for c in cnpjs)


def test_era_antiga_da_banda_larga_nao_tem_as_colunas_de_2021(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    """2007-2020 não trazem velocidade, tipo de pessoa e tipo de produto: a coluna
    fica fora do Parquet e listada em ``quantilica.missing_columns`` (não é tudo
    nulo)."""
    _, lake = _converter(tmp_path, escrever_zip, "acessos-banda-larga")
    raiz = lake / SOURCE_ID / "acessos-banda-larga"
    novas = {"velocidade_mbps", "tipo_pessoa", "tipo_produto"}

    for periodo, tem in (("2007-2010", False), ("2019-2020", False), ("2021", True)):
        [parquet] = (raiz / f"periodo={periodo}").glob("*.parquet")
        schema = pq.read_schema(parquet)
        meta = {k.decode(): v.decode() for k, v in (schema.metadata or {}).items()}
        ausentes = set(json.loads(meta.get("quantilica.missing_columns", "[]")))
        assert (novas <= set(schema.names)) is tem, periodo
        assert (ausentes == novas) is (not tem), periodo


# --- falhas
# ------------------------------------------------------------------------------------


def _zip_com(colecao: str, membro: str, conteudo: bytes) -> bytes:
    import io as _io
    import zipfile

    base = montar_zip(colecao, ignorar=(membro,))
    buffer = _io.BytesIO(base)
    with zipfile.ZipFile(buffer, "a", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(membro, conteudo)
    return buffer.getvalue()


def test_coluna_extra_da_fonte_falha_com_o_nome(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    membro = "Acessos_TV_Assinatura.csv"
    linhas = (
        (FIXTURES / "acessos-tv" / membro).read_bytes().decode("utf-8").splitlines()
    )
    extra = "\r\n".join([linhas[0] + ";ColunaNova", *(f"{ln};x" for ln in linhas[1:])])

    resultado, lake = _converter(
        tmp_path,
        escrever_zip,
        "acessos-tv",
        _zip_com("acessos-tv", membro, (extra + "\r\n").encode("utf-8")),
    )

    assert resultado.converted == 0  # type: ignore[attr-defined]
    [erro] = resultado.errors  # type: ignore[attr-defined]
    assert "ColunaNova" in erro and membro in erro
    assert _parquets(lake, "acessos-tv") == []


def test_numero_invalido_derruba_o_membro_com_a_coluna_na_mensagem(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    membro = "Acessos_TV_Assinatura.csv"
    bruto = (FIXTURES / "acessos-tv" / membro).read_bytes().decode("utf-8")
    ruim = "\r\n".join(
        ln.rsplit(";", 1)[0] + ";muitos" if i else ln
        for i, ln in enumerate(bruto.splitlines())
    )

    resultado, _ = _converter(
        tmp_path,
        escrever_zip,
        "acessos-tv",
        _zip_com("acessos-tv", membro, (ruim + "\r\n").encode("utf-8")),
    )

    assert resultado.converted == 0  # type: ignore[attr-defined]
    [erro] = resultado.errors  # type: ignore[attr-defined]
    assert "\n" not in erro
    assert "quantidade_acessos" in erro and "muitos" in erro


def test_cabecalho_com_outra_caixa_e_sem_acento_ainda_casa(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    membro = "Densidade_TV_Assinatura.csv"
    bruto = (FIXTURES / "acessos-tv" / membro).read_bytes().decode("utf-8-sig")
    cabecalho, resto = bruto.split("\r\n", 1)
    outro = (cabecalho.upper().replace("Ê", "E") + "\r\n" + resto).encode("utf-8")

    resultado, lake = _converter(
        tmp_path,
        escrever_zip,
        "acessos-tv-densidade",
        _zip_com("acessos-tv", membro, outro),
    )

    assert resultado.errors == []  # type: ignore[attr-defined]
    [parquet] = _parquets(lake, "acessos-tv-densidade")
    assert pq.read_schema(parquet).names == [
        f.name for f in contrato("acessos-tv-densidade").fields
    ]


def test_reconverter_pula_o_que_o_lake_ja_tem(
    tmp_path: Path, escrever_zip: BrutoEscrito
) -> None:
    raiz = escrever_zip("acessos-banda-larga")
    lake = tmp_path / "lake"

    primeira = converter.convert(raiz, lake, datasets=["acessos-banda-larga"])
    segunda = converter.convert(raiz, lake, datasets=["acessos-banda-larga"])

    assert (primeira.converted, primeira.skipped) == (3, 0)
    assert (segunda.converted, segunda.skipped) == (0, 3)
    assert not segunda.errors

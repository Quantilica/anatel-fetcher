"""Universal Hive Parquet Lake converter for anatel-fetcher.

O bruto são quatro ZIPs de serviço (``acessos-banda-larga``, ``acessos-movel``,
``acessos-fixa`` e ``acessos-tv``, um arquivo por pasta). Cada ZIP é uma **coleção**
(norma de identificadores, seção 4.3): a tabela de acessos tem o nome da coleção e a
``Densidade_*.csv`` do mesmo ZIP é a tabela ``<coleção>-densidade``. Cada tabela é lida
do(s) seu(s) membro(s) do ZIP, **um membro por vez** (``DatasetSpec.members`` com o nome
exato do membro), porque o membro é a unidade da fonte: o CSV de um biênio, de um ano ou
de
um semestre. Os CSVs largos (``*_Colunas.csv``, um mês por coluna), os ``*_Total.csv`` e
o
PDF de metodologia ficam só no bruto.

Partição vem do **membro**, nunca das linhas (o ``LakeWriter`` só particiona pelo nome
do
arquivo): ``acessos-banda-larga`` por ``periodo=`` (o biênio ``2007-2010`` ou o ano
``2021`` do nome do membro), ``acessos-movel`` por ``ano=``/``semestre=`` e as demais
tabelas, cujo CSV traz todos os anos, sem partição.

O Parquet é tipado (``quantilica.schema_version`` 2). Cada dataset tem um contrato de
colunas, empacotado como ``contratos/<dataset_id>.columns.toml`` e lido por
:func:`contrato`: ele dá o nome da coluna no lake, casa o nome com o cabeçalho do CSV
(``nome_na_fonte``, sem diferenciar caixa nem acento) e diz como cada coluna é lida
(vírgula decimal, códigos com zeros à esquerda). O CSV é lido como texto e o contrato
converte; uma coluna do CSV que o contrato não declara é erro, e o valor que não
converte
derruba o membro acima da tolerância do contrato. Uma coluna que o membro não traz
(a banda larga ganhou ``Velocidade``, ``Tipo de Pessoa`` e ``Tipo de Produto`` em 2021)
fica fora do Parquet e listada em ``quantilica.missing_columns``.

A idempotência do ``LakeWriter`` é por arquivo de origem (``sha256`` do ZIP): um ZIP
novo
reconverte todos os seus membros. Detectar o membro que não mudou pelo ``CRC`` do
diretório
central, para não reconverter os anos fechados, pede um ``sha256`` por membro no
``LakeWriter`` (ver o CHANGELOG).
"""

from __future__ import annotations

import re
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

try:
    from quantilica.analytics.lake import (
        ConvertResult,
        DatasetSpec,
        LakeWriter,
        SpecLakeConverter,
    )
    from quantilica.analytics.lake_comum import load_packaged_contract
    from quantilica.analytics.schema import DataContract
    from quantilica.core.lake import (
        SCHEMA_VERSION,
        DatasetDescriptor,
        Planned,
        select_current,
    )
except ImportError as exc:
    raise ImportError(
        "anatel_fetcher.lake requer o extra 'analysis': "
        "uv add 'anatel-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc

from anatel_fetcher import __version__

__all__ = [
    "COLECOES",
    "IGNORADOS",
    "SOURCE_ID",
    "SPECS",
    "TABELAS",
    "Tabela",
    "contrato",
    "converter",
]

SOURCE_ID = "anatel"

CONTRACTS_PACKAGE = "anatel_fetcher"

Particao = dict[str, str | int | None]


@dataclass(frozen=True)
class Tabela:
    """Uma tabela do lake e o(s) membro(s) do ZIP de que ela vem.

    ``membro`` casa o nome inteiro do membro (sem diferenciar caixa). ``particao``
    recebe o
    casamento e devolve a partição do membro; sem partição, devolve ``{}``.
    """

    dataset_id: str
    colecao: str
    membro: re.Pattern[str]
    chaves: tuple[str, ...] = ()
    particao: Callable[[re.Match[str]], Particao] = lambda _m: {}
    glob: str = "*.csv"

    def casa(self, nome: str) -> re.Match[str] | None:
        """O casamento do membro ``nome`` com a tabela, ou ``None``."""
        return self.membro.fullmatch(nome)


def _re(padrao: str) -> re.Pattern[str]:
    return re.compile(padrao, re.IGNORECASE)


def _periodo(m: re.Match[str]) -> Particao:
    """``Acessos_Banda_Larga_Fixa_2007-2010.csv`` -> ``periodo=2007-2010``."""
    return {"periodo": m["periodo"]}


def _ano_semestre(m: re.Match[str]) -> Particao:
    """``Acessos_Telefonia_Movel_2019_1S.csv`` -> ``ano=2019``, ``semestre=S1``."""
    return {"ano": int(m["ano"]), "semestre": f"S{m['semestre']}"}


#: Quatro coleções (as pastas do bruto) e as onze tabelas que saem delas.
TABELAS: tuple[Tabela, ...] = (
    Tabela(
        "acessos-banda-larga",
        "acessos-banda-larga",
        _re(r"Acessos_Banda_Larga_Fixa_(?P<periodo>\d{4}(?:-\d{4})?)\.csv"),
        ("periodo",),
        _periodo,
        glob="Acessos_Banda_Larga_Fixa_????*.csv",
    ),
    Tabela(
        "acessos-banda-larga-densidade",
        "acessos-banda-larga",
        _re(r"Densidade_Banda_Larga_Fixa\.csv"),
        glob="Densidade_Banda_Larga_Fixa.csv",
    ),
    Tabela(
        "acessos-movel",
        "acessos-movel",
        _re(r"Acessos_Telefonia_Movel_(?P<ano>\d{4})_(?P<semestre>[12])S\.csv"),
        ("ano", "semestre"),
        _ano_semestre,
        glob="Acessos_Telefonia_Movel_????_?S.csv",
    ),
    Tabela(
        "acessos-movel-historico-modalidade",
        "acessos-movel",
        _re(r"Acessos_Telefonia_Movel_2005-2018_Modalidade\.csv"),
        glob="Acessos_Telefonia_Movel_2005-2018_Modalidade.csv",
    ),
    Tabela(
        "acessos-movel-historico-tecnologia",
        "acessos-movel",
        _re(r"Acessos_Telefonia_Movel_2005-2018_Tecnologia\.csv"),
        glob="Acessos_Telefonia_Movel_2005-2018_Tecnologia.csv",
    ),
    Tabela(
        "acessos-movel-densidade",
        "acessos-movel",
        _re(r"Densidade_Telefonia_Movel\.csv"),
        glob="Densidade_Telefonia_Movel.csv",
    ),
    Tabela(
        "acessos-fixa-autorizadas",
        "acessos-fixa",
        _re(r"Acessos_Telefonia_Fixa_Autorizadas\.csv"),
        glob="Acessos_Telefonia_Fixa_Autorizadas.csv",
    ),
    Tabela(
        "acessos-fixa-concessionarias",
        "acessos-fixa",
        _re(r"Acessos_Telefonia_Fixa_Concessionarias\.csv"),
        glob="Acessos_Telefonia_Fixa_Concessionarias.csv",
    ),
    Tabela(
        "acessos-fixa-densidade",
        "acessos-fixa",
        _re(r"Densidade_Telefonia_Fixa\.csv"),
        glob="Densidade_Telefonia_Fixa.csv",
    ),
    Tabela(
        "acessos-tv",
        "acessos-tv",
        _re(r"Acessos_TV_Assinatura\.csv"),
        glob="Acessos_TV_Assinatura.csv",
    ),
    Tabela(
        "acessos-tv-densidade",
        "acessos-tv",
        _re(r"Densidade_TV_Assinatura\.csv"),
        glob="Densidade_TV_Assinatura.csv",
    ),
)

#: As pastas do bruto (coleções) e os datasets de cada uma.
COLECOES: dict[str, tuple[str, ...]] = {
    colecao: tuple(t.dataset_id for t in TABELAS if t.colecao == colecao)
    for colecao in dict.fromkeys(t.colecao for t in TABELAS)
}

#: Membros que ficam só no bruto, de propósito: os largos (um mês por coluna, a mesma
#: informação dos longos), os totais nacionais (somas dos longos) e o PDF de
#: metodologia.
IGNORADOS: tuple[re.Pattern[str], ...] = (
    _re(r".*_Colunas\.csv"),
    _re(r".*_Total\.csv"),
    _re(r".*\.pdf"),
)

_RAW_SUFFIXES = frozenset({".zip"})


def contrato(dataset_id: str) -> DataContract:
    """Contrato de colunas empacotado de ``dataset_id`` (em cache).

    O contrato é ``contratos/<dataset_id>.columns.toml`` dentro do pacote.

    Raises:
        FileNotFoundError: O dataset não tem contrato empacotado.
        ContratoInvalido: O contrato quebra as regras de um contrato tipado.
    """
    return load_packaged_contract(CONTRACTS_PACKAGE, dataset_id)


def _particao_do_membro(path: Path) -> Particao:
    raise ValueError(
        f"{path.name}: a partição do anatel vem do membro do ZIP, não do arquivo; "
        "converta por converter.convert()"
    )


def _spec(tabela: Tabela) -> DatasetSpec:
    return DatasetSpec(
        tabela.dataset_id,
        tabela.chaves,
        _particao_do_membro,
        encoding="utf-8",
        separator=";",
        decimal_comma=True,
        members=tabela.glob,
        contract=partial(contrato, tabela.dataset_id),
        fallback=False,
        # Dialeto fixo: aspas duplas, escapadas por aspas duplas. A detecção automática
        # do DuckDB pode escolher ``'`` como escape e perder o apóstrofo de
        # ``Santa Bárbara d'Oeste``; declarado, o conversor não depende dela.
        quote='"',
        escape='"',
    )


SPECS: dict[str, DatasetSpec] = {t.dataset_id: _spec(t) for t in TABELAS}

_TABELA: dict[str, Tabela] = {t.dataset_id: t for t in TABELAS}


def _glob_exato(nome: str) -> str:
    """O nome do membro como glob de ``fnmatch`` que casa só ele."""
    return "".join(f"[{c}]" if c in "*?[" else c for c in nome)


def _zips_da_colecao(pasta: Path) -> list[Path]:
    return sorted(
        p
        for p in pasta.rglob("*")
        if p.is_file()
        and p.suffix.lower() in _RAW_SUFFIXES
        and not p.name.endswith(".manifest.json")
        and not p.name.startswith(".")
    )


def _membros(zip_path: Path) -> list[str]:
    """Os nomes dos membros de dados do ZIP (sem pastas), no diretório central."""
    with zipfile.ZipFile(zip_path) as zf:
        return [i.filename for i in zf.infolist() if not i.is_dir()]


class AnatelLakeConverter(SpecLakeConverter):
    """Conversor por especificação: um membro do ZIP por vez, com inventário."""

    def convert(
        self,
        input_dir: Path | str,
        lake_dir: Path | str,
        *,
        datasets: list[str] | None = None,
        force: bool = False,
        if_converter_older: bool | None = None,
    ) -> ConvertResult:
        """Converte os ZIPs vigentes das coleções nas tabelas ``acessos-*``.

        Pedir um id de dataset converte só a tabela (``acessos-movel`` é a tabela
        principal
        da coleção do mesmo nome); o nome de uma coleção que não é dataset
        (``acessos-fixa``) converte todas as suas tabelas; sem ``datasets``, todas. Cada
        tabela é lida membro a membro: o membro novo de um ZIP
        (um ano que começa) vira partição nova sem mudar o código; um membro que nenhuma
        tabela reconhece e que não está em ``IGNORADOS`` vira aviso, não erro.
        """
        raiz = Path(input_dir)
        resultado = ConvertResult()
        pedidas = self._pedidas(datasets, resultado)
        for colecao in COLECOES:
            ids = [d for d in COLECOES[colecao] if d in pedidas]
            if not ids:
                continue
            pasta = raiz / colecao
            zips = _zips_da_colecao(pasta) if pasta.is_dir() else []
            if not zips:
                continue
            vigente = select_current(zips)[0]
            self._avisar_desconhecidos(vigente, colecao, resultado)
            for dataset_id in ids:
                self._converter_tabela(
                    _TABELA[dataset_id],
                    vigente,
                    Path(lake_dir),
                    resultado,
                    force=force,
                    if_converter_older=if_converter_older,
                )
        return resultado

    def _pedidas(
        self, datasets: list[str] | None, resultado: ConvertResult
    ) -> list[str]:
        if datasets is None:
            return list(SPECS)
        pedidas: list[str] = []
        for nome in datasets:
            if (
                nome in SPECS
            ):  # vale também para a tabela principal, que leva o nome da coleção
                pedidas.append(nome)
            elif nome in COLECOES:
                pedidas.extend(COLECOES[nome])
            else:
                resultado.errors.append(f"dataset desconhecido: {nome}")
        return pedidas

    def _avisar_desconhecidos(
        self, zip_path: Path, colecao: str, resultado: ConvertResult
    ) -> None:
        tabelas = [t for t in TABELAS if t.colecao == colecao]
        try:
            nomes = _membros(zip_path)
        except (OSError, zipfile.BadZipFile) as exc:
            resultado.errors.append(f"{zip_path.name}: ZIP ilegível: {exc}")
            return
        for nome in nomes:
            if any(t.casa(nome) for t in tabelas):
                continue
            if any(p.fullmatch(nome) for p in IGNORADOS):
                continue
            resultado.warnings.append(
                f"{zip_path.name}: membro {nome} sem tabela (fica só no bruto)"
            )

    def _converter_tabela(
        self,
        tabela: Tabela,
        zip_path: Path,
        lake_dir: Path,
        resultado: ConvertResult,
        *,
        force: bool,
        if_converter_older: bool | None,
    ) -> None:
        try:
            nomes = _membros(zip_path)
        except (OSError, zipfile.BadZipFile) as exc:
            resultado.errors.append(f"{zip_path.name}: ZIP ilegível: {exc}")
            return
        membros = sorted((n, m) for n in nomes if (m := tabela.casa(n)))
        if not membros:
            resultado.warnings.append(
                f"{zip_path.name}: nenhum membro para {tabela.dataset_id}"
            )
            return
        spec = self.specs[tabela.dataset_id]
        contract = spec.resolved_contract()
        descriptor = DatasetDescriptor(
            source_id=self.source_id,
            dataset_id=spec.dataset_id,
            alias=spec.alias,
            partition_keys=list(spec.partition_keys),
            partition_types=spec.partition_types,
            schema_version=SCHEMA_VERSION,
        )
        writer = LakeWriter(
            lake_dir / self.source_id / spec.dataset_id,
            descriptor,
            force=force,
            converter_revision=self.revision,
            if_converter_older=if_converter_older,
        )
        gravou = False
        with writer.session():
            for nome, achado in membros:
                try:
                    # Um membro por chamada: o CSV é lido do ZIP pelo nome exato, com a
                    # partição do nome do membro e o dialeto declarado na spec.
                    escrito = writer.write_duckdb(
                        zip_path,
                        partitions=tabela.particao(achado),
                        separator=spec.separator,
                        encoding=spec.encoding,
                        header=spec.header,
                        contract=contract,
                        converter=f"anatel-fetcher {self.version}",
                        decimal_comma=spec.decimal_comma,
                        members=_glob_exato(nome),
                        quote=spec.quote,
                        escape=spec.escape,
                        parallel=spec.parallel,
                    )
                except Exception as exc:  # noqa: BLE001 - um membro ruim não derruba os outros
                    resultado.errors.append(f"{nome}: {_uma_linha(exc)}")
                    continue
                gravou = True
                if escrito.status == "skipped":
                    resultado.skipped += 1
                else:
                    resultado.converted += 1
        if gravou:
            _carimbar_esquema(writer.dataset_dir)

    def inventory(self, input_dir: Path) -> list[Planned]:
        """Um ``Planned`` por ZIP das pastas das coleções.

        O ZIP vigente alimenta as tabelas da coleção (o ``dataset`` do ``Planned`` é a
        coleção, que não é gravada como dataset); as versões anteriores (``@`` menor)
        vêm como ``superado``.
        """
        planejados: list[Planned] = []
        for colecao in COLECOES:
            pasta = Path(input_dir) / colecao
            if not pasta.is_dir():
                continue
            arquivos = _zips_da_colecao(pasta)
            vigentes = set(select_current(arquivos))
            planejados.extend(
                Planned(p, dataset=colecao)
                if p in vigentes
                else Planned(p, skip_reason="superado")
                for p in arquivos
            )
        return planejados


def _uma_linha(exc: BaseException, limite: int = 600) -> str:
    """A mensagem inteira numa linha só, cortada em ``limite`` caracteres."""
    texto = " ".join(p for p in (ln.strip() for ln in str(exc).splitlines()) if p)
    texto = texto or repr(exc)
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"


def _carimbar_esquema(dataset_dir: Path) -> None:
    """``schema_version`` no ``_dataset.json`` também quando tudo foi pulado."""
    try:
        descritor = DatasetDescriptor.load(dataset_dir)
    except (OSError, ValueError):
        return
    if descritor.schema_version != SCHEMA_VERSION:
        descritor.schema_version = SCHEMA_VERSION
        descritor.save(dataset_dir)


converter = AnatelLakeConverter(SOURCE_ID, SPECS, version=__version__)

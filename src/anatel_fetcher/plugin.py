"""Typer plugin for quantilica-cli integration."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

from quantilica.cli.sdk import FetcherApp, default_client, make_resolve_groups
from quantilica.core.http import HostPolicy
from quantilica.core.lazy_convert import lazy_lake_convert
from quantilica.core.registry import FetcherInfo
from quantilica.core.sync import FreshnessPolicy

from .catalog import GROUP_ALIASES, GROUPS, list_datasets
from .storage import DataRepository

#: O site tem proteção contra robôs e os ZIPs chegam a 3,3 GB: um download por vez, com
#: espaço entre as requisições (o ``--workers`` do ``sync`` não passa disto). Sem
#: ``deadline``: o ZIP do móvel leva horas numa linha lenta, e a retomada por ``Range``
#: (``If-Range`` com o ``ETag``) é do cliente do core.
ANATEL_HOST = "www.anatel.gov.br"
ANATEL_HOST_POLICY = HostPolicy(min_interval=2.0, max_concurrency=1, backoff_base=5.0)


def make_client():
    """``default_client()`` do ecossistema, com a política de cortesia do host."""
    client = default_client()
    client.host_policies[ANATEL_HOST] = ANATEL_HOST_POLICY
    return client


resolve_groups = make_resolve_groups(
    GROUPS, {alias: [canon] for alias, canon in GROUP_ALIASES.items()}
)


def path_builder(
    output_dir: Path, entry: dict[str, Any], last_modified: dt.date | None
) -> Path:
    """Build local storage path for a dataset entry."""
    return DataRepository(output_dir).path_for_entry(entry, last_modified=last_modified)


fetcher = FetcherApp(
    name="anatel",
    help=(
        "Coletor e conversor Lake Hive dos dados abertos da Anatel "
        "(acessos de telecomunicações por município)"
    ),
    info=FetcherInfo(
        id="anatel",
        nome="Agência Nacional de Telecomunicações",
        orgao="Agência Nacional de Telecomunicações (Anatel)",
        licenca=(
            "Sem licença declarada; dados públicos pela Lei 12.527/2011 "
            "(LAI) e Decreto 8.777/2016"
        ),
        homepage="https://www.anatel.gov.br/dadosabertos/",
        cadencia="monthly",
        dominio="telecomunicacoes",
    ),
    client=make_client(),
    groups_dict=GROUPS,
    aliases_dict={alias: [canon] for alias, canon in GROUP_ALIASES.items()},
    list_datasets=list_datasets,
    path_builder=path_builder,
    # A política de frescor é da fonte, não do molde. HEAD_OR_MANIFEST serve ao
    # servidor estático que responde HEAD com Last-Modified, ETag ou Content-Length;
    # HEAD_FALLBACK_GET, ao que rejeita HEAD mas aceita Range; REMOTE_ONLY, ao gerador
    # dinâmico (norma de CLI, seção 16.1). Confira com a fonte real e troque se preciso.
    freshness_policy=FreshnessPolicy.HEAD_OR_MANIFEST,
    # Um grupo que por desenho pode vir vazio (só de catálogo, sem arquivo a baixar) se
    # declara com expected_empty_groups=("<grupo>",); sem isso, grupo vazio é erro.
    # Sem default_output: a saída padrão (/data/<id>) é a do SDK.
)


convert = lazy_lake_convert(
    "anatel_fetcher",
    install_name="anatel",
    doc="Converte o bruto de anatel para o lake Hive (Parquet).",
)


fetcher.command_convert(convert)
fetcher.command_pipeline(convert)


app = fetcher.app

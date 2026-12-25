"""Dataset catalog for anatel-fetcher."""

from __future__ import annotations

from typing import Any

from ._catalog_base import DatasetEntry, GroupInfo, static_dataset

__all__ = [
    "BASE_URL",
    "DatasetEntry",
    "GROUPS",
    "GROUP_ALIASES",
    "GroupInfo",
    "list_datasets",
]

#: Painéis de dados abertos da Anatel (protegidos contra robôs: a listagem do diretório
#: responde 403, então os endereços dos ZIPs são fixos e vêm da sondagem).
BASE_URL = "https://www.anatel.gov.br/dadosabertos/paineis_de_dados/"

# Cada ZIP de serviço é uma **coleção** (norma de identificadores, seção 4.3): um
# arquivo
# bruto (``acessos-movel/acessos-movel@<carimbo>.zip``) alimenta vários datasets do
# lake.
# O grupo é a pasta do bruto; a tabela principal tem o nome da coleção e as demais levam
# o prefixo (``acessos-movel-densidade``). Os datasets estão em ``lake.SPECS``.
GROUPS: dict[str, dict[str, Any]] = {
    "acessos-banda-larga": {
        "name": "Acessos de banda larga fixa por município (ZIP, 1 GB)",
        "entries": [
            static_dataset(
                "acessos-banda-larga",
                name="Acessos de banda larga fixa e densidade",
                url=BASE_URL + "acessos/acessos_banda_larga_fixa.zip",
                ext="zip",
            ).to_dict()
        ],
    },
    "acessos-movel": {
        "name": "Acessos de telefonia móvel por município (ZIP, 3,3 GB)",
        "entries": [
            static_dataset(
                "acessos-movel",
                name="Acessos de telefonia móvel e densidade",
                url=BASE_URL + "acessos/acessos_telefonia_movel.zip",
                ext="zip",
            ).to_dict()
        ],
    },
    "acessos-fixa": {
        "name": "Acessos de telefonia fixa por município (ZIP, 138 MB)",
        "entries": [
            static_dataset(
                "acessos-fixa",
                name="Acessos de telefonia fixa e densidade",
                url=BASE_URL + "acessos/acessos_telefonia_fixa.zip",
                ext="zip",
            ).to_dict()
        ],
    },
    "acessos-tv": {
        "name": "Acessos de TV por assinatura por município (ZIP, 95 MB)",
        "entries": [
            static_dataset(
                "acessos-tv",
                name="Acessos de TV por assinatura e densidade",
                url=BASE_URL + "acessos/acessos_tv_por_assinatura.zip",
                ext="zip",
            ).to_dict()
        ],
    },
}

GROUP_ALIASES: dict[str, str] = {
    "banda-larga": "acessos-banda-larga",
    "movel": "acessos-movel",
    "fixa": "acessos-fixa",
    "tv": "acessos-tv",
}


def list_datasets(group: str | None = None) -> list[dict[str, Any]]:
    """List datasets for a group or all groups."""
    if group is None:
        entries: list[dict[str, Any]] = []
        for g_data in GROUPS.values():
            entries.extend(g_data["entries"])
        return entries

    canon = GROUP_ALIASES.get(group, group)
    if canon not in GROUPS:
        raise ValueError(f"Grupo desconhecido: {group!r}")
    return list(GROUPS[canon]["entries"])

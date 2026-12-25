"""Tests for anatel-fetcher catalog."""

from pathlib import Path

import pytest
from quantilica.core.identifiers import check_dataset_id, entry_id
from quantilica.core.lake import file_key
from quantilica.core.storage import ConventionalDataRepository

from anatel_fetcher.catalog import BASE_URL, GROUP_ALIASES, GROUPS, list_datasets
from anatel_fetcher.storage import DataRepository


def test_list_datasets_all() -> None:
    """Test listing all datasets."""
    datasets = list_datasets()
    assert [d["id"] for d in datasets] == [
        "acessos-banda-larga",
        "acessos-movel",
        "acessos-fixa",
        "acessos-tv",
    ]
    assert {d["ext"] for d in datasets} == {"zip"}
    assert all(d["url"].startswith(BASE_URL) for d in datasets)
    assert all(d["year"] is None and d["month"] is None for d in datasets)


def test_list_datasets_by_group() -> None:
    """Test listing datasets by valid and invalid group."""
    for group in GROUPS:
        entries = list_datasets(group)
        assert isinstance(entries, list)

    for alias in GROUP_ALIASES:
        entries = list_datasets(alias)
        assert isinstance(entries, list)

    with pytest.raises(ValueError, match="Grupo desconhecido"):
        list_datasets("grupo_inexistente_xyz")


def test_grupos_sao_ids_de_dataset_validos() -> None:
    """O group é o dataset_id: kebab-case, sem período, sem repetir a fonte."""
    for group in GROUPS:
        assert check_dataset_id(group, source_id="anatel") == []


def test_arquivo_bruto_segue_a_norma(tmp_path: Path) -> None:
    """Pasta = group, prefixo do arquivo = pasta e id da entrada = nome sem carimbo."""
    repo = DataRepository(tmp_path)
    entries = list_datasets()
    assert entries, "o catálogo não tem entradas: o teste ficaria vazio"
    for entry in entries:
        path = repo.path_for_entry(entry)
        folder = path.relative_to(tmp_path).parts[0]
        assert folder == entry["group"]
        assert path.name.startswith((f"{folder}_", f"{folder}@", f"{folder}."))
        assert file_key(path.name) == entry["id"]


def test_alias_resolve_para_o_grupo_canonico() -> None:
    """Cada apelido curto devolve a entrada do grupo canônico."""
    assert list_datasets("movel") == list_datasets("acessos-movel")
    assert {GROUP_ALIASES[a] for a in GROUP_ALIASES} == set(GROUPS)


def test_urls_sao_os_zips_fixos_do_painel() -> None:
    """A listagem do diretório dá 403 (Cloudflare): os endereços são os da sondagem."""
    urls = {d["id"]: d["url"].removeprefix(BASE_URL) for d in list_datasets()}
    assert urls == {
        "acessos-banda-larga": "acessos/acessos_banda_larga_fixa.zip",
        "acessos-movel": "acessos/acessos_telefonia_movel.zip",
        "acessos-fixa": "acessos/acessos_telefonia_fixa.zip",
        "acessos-tv": "acessos/acessos_tv_por_assinatura.zip",
    }


def test_trimestre_sem_zero_a_esquerda(tmp_path: Path) -> None:
    """O token de trimestre é ``AAAA-T3`` (nunca ``T03``) e o id acompanha o nome."""
    repo = DataRepository(tmp_path)
    entry = {"group": "exemplo", "year": 2026, "quarter": 3, "ext": "csv"}
    path = repo.path_for_entry(entry)
    assert path == tmp_path / "exemplo" / "exemplo_2026-T3.csv"
    assert "T03" not in path.name
    assert file_key(path.name) == entry_id("exemplo", "2026-T3")


def test_repositorio_herda_a_convencao_do_core() -> None:
    """O DataRepository não reimplementa o caminho: herda do core."""
    assert issubclass(DataRepository, ConventionalDataRepository)
    assert "path_for_entry" not in vars(DataRepository)

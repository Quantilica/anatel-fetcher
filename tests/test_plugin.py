"""Plugin do fetcher: política de frescor declarada e saída padrão do SDK."""

from __future__ import annotations

from pathlib import Path

from quantilica.core.sync import FreshnessPolicy

from anatel_fetcher.plugin import ANATEL_HOST, ANATEL_HOST_POLICY, fetcher


def test_politica_de_frescor_declarada() -> None:
    """A política é uma escolha da fonte: o plugin a declara, não herda o padrão."""
    assert fetcher.freshness_policy is not None
    assert isinstance(fetcher.freshness_policy, FreshnessPolicy)


def test_saida_padrao_e_a_do_sdk() -> None:
    """Sem ``default_output`` no plugin, o SDK usa ``/data/<id>`` (norma de CLI)."""
    assert fetcher.default_output == Path("/data/anatel")


def test_politica_de_frescor_e_head_ou_manifesto() -> None:
    """A fonte responde ``HEAD`` com ``ETag``, ``Last-Modified`` e ``Content-Length``
    (sondagem de 25/12/2026): a política é a de servidor estático."""
    assert fetcher.freshness_policy is FreshnessPolicy.HEAD_OR_MANIFEST


def test_host_da_anatel_tem_um_download_por_vez() -> None:
    """O site tem proteção contra robôs e os ZIPs chegam a 3,3 GB: nada de paralelo,
    mesmo com ``--workers`` alto, e pausa do host inteiro num 429."""
    politica = fetcher.client.host_policies[ANATEL_HOST]  # type: ignore[union-attr]
    assert politica is ANATEL_HOST_POLICY
    assert politica.max_concurrency == 1
    assert politica.min_interval >= 1.0
    assert politica.backoff_base is not None
    assert politica.deadline is None  # o ZIP do móvel leva horas numa linha lenta

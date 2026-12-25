# anatel-fetcher

[![CI](https://github.com/Quantilica/anatel-fetcher/actions/workflows/test.yml/badge.svg)](https://github.com/Quantilica/anatel-fetcher/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

Coletor e conversor Lake Hive para dados abertos de **Agência Nacional de Telecomunicações** (`anatel`), parte do ecossistema [Quantilica](https://quantilica.com).

## Instalação

### Via CLI Quantilica (recomendado)

```bash
quantilica install anatel
```

Para instalar com suporte à conversão Parquet Lake:

```bash
quantilica install anatel --extra analysis
```

### Como biblioteca Python

```bash
uv add anatel-fetcher --index https://index.quantilica.com/simple/
```

Com o extra de análise analítica:

```bash
uv add 'anatel-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

### Verificar a procedência

Os wheels e sdists das releases têm atestação de build (SLSA, assinada pelo workflow de release deste repositório). Para conferir um arquivo baixado:

```bash
gh attestation verify <arquivo>.whl --repo Quantilica/anatel-fetcher
```

## Uso via CLI

```bash
# Listar os ZIPs (um por serviço) e o que cada um alimenta
quantilica anatel list

# Verificar o que mudou na fonte (HEAD com ETag; nada é baixado)
quantilica anatel check

# Sincronizar os ZIPs para o diretório bruto (um download por vez; retoma por Range)
quantilica anatel sync -o /data/anatel
quantilica anatel sync acessos-banda-larga -o /data/anatel

# Converter o bruto para o Universal Hive Parquet Lake
quantilica anatel convert -i /data/anatel -o /data/lake
quantilica anatel convert -i /data/anatel -o /data/lake --dataset acessos-fixa-densidade
```

## O que coleta

A Anatel publica, nos [painéis de dados abertos](https://www.anatel.gov.br/dadosabertos/), um ZIP por serviço com os acessos por município, prestadora e mês, mais a densidade do serviço. Cada ZIP é uma **coleção** (uma pasta no bruto, várias tabelas no lake):

| Coleção (`sync`) | ZIP | Tabelas no lake |
|---|---|---|
| `acessos-banda-larga` | 1,09 GB | `acessos-banda-larga` (`periodo=`), `acessos-banda-larga-densidade` |
| `acessos-movel` | 3,33 GB | `acessos-movel` (`ano=`/`semestre=`), `acessos-movel-historico-modalidade`, `acessos-movel-historico-tecnologia`, `acessos-movel-densidade` |
| `acessos-fixa` | 138 MB | `acessos-fixa-autorizadas`, `acessos-fixa-concessionarias`, `acessos-fixa-densidade` |
| `acessos-tv` | 95 MB | `acessos-tv`, `acessos-tv-densidade` |

O `convert` lê cada ZIP **membro a membro** (o CSV de um biênio, ano ou semestre) e deixa de fora os CSVs largos (`*_Colunas.csv`), os totais nacionais (`*_Total.csv`) e o PDF de metodologia. Ficam de fora, por ora: `meu_municipio.zip` (acessos e cobertura por município, achado na sondagem de 25/12/2026) e os painéis de estações, qualidade e reclamações, sem URL de arquivo conhecida (a página `dadosabertos/` e a listagem do diretório respondem 403 da proteção contra robôs).

## Estrutura do pacote

O pacote nasce com o kit do fetcher: a casca da CLI (`cli.py`), o `convert` do plugin e os testes de molde (`tests/test_kit.py`) vêm de `quantilica-core` (`quantilica.core.standalone`, `quantilica.core.lazy_convert` e `quantilica.core.testing`) e não são copiados para o repositório. O que é da fonte fica aqui: `catalog.py` (os quatro ZIPs), `plugin.py` (`FetcherInfo`, política de frescor e cortesia com o host), `storage.py` (nome dos arquivos brutos), `lake.py` (as onze tabelas, o conversor por membro e o inventário do bruto) e `contratos/<dataset_id>.columns.toml` (o contrato de colunas tipado de cada dataset, que dá o nome, o tipo e a descrição de cada coluna do Parquet).

## Dados e documentação

A pasta [`docs/`](docs/README.md) documenta a fonte e cada dataset (`docs/datasets/<dataset_id>.md`, com o esquema de referência do lake). O `<dataset_id>` é o mesmo nome do grupo do catálogo, da pasta dos arquivos baixados e da pasta no lake. O teste de documentação do kit (`tests/test_kit.py`, via `assert_fetcher_docs`) verifica as páginas e os identificadores.

Os arquivos baixados ficam em `<saida>/<dataset_id>/<dataset_id>_<token>[_<slug>]@<carimbo>.<ext>` (por exemplo, `vendas/vendas_2026-T3@20261015.csv`). O `DataRepository` de `storage.py` herda essa convenção de `quantilica.core.storage.ConventionalDataRepository`: o prefixo do arquivo é sempre a pasta, o trimestre é `T3` (sem zero) e o id da entrada é o nome sem o carimbo e sem a extensão. O teste `tests/test_catalog.py` confere isso para cada entrada do catálogo.

## Licença

Distribuído sob licença MIT. Consulte [LICENSE](LICENSE) para mais detalhes.

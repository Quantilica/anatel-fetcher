# Agência Nacional de Telecomunicações (`anatel`)

O `anatel-fetcher` coleta os **painéis de dados abertos da Anatel** (acessos de telecomunicações por município, prestadora e mês, mais a densidade de cada serviço) e os converte para o lake em Parquet. A fonte publica um ZIP por serviço; o pacote trata cada ZIP como uma **coleção** (um arquivo bruto, várias tabelas) e lê cada um **membro a membro**.

## O que é R1 e o que fica para a R2

| Dataset | O que é | Membro do ZIP | Cobertura | Linhas (ZIPs de dez/2026) | Página |
|---|---|---|---|---|---|
| `acessos-banda-larga` | Acessos de banda larga fixa por município | `Acessos_Banda_Larga_Fixa_<período>.csv` (um por biênio até 2020 e um por ano desde 2021) | 2007-03 a 2026-10 | 56.907.698 | [acessos-banda-larga](datasets/acessos-banda-larga.md) |
| `acessos-banda-larga-densidade` | Densidade de banda larga fixa | `Densidade_Banda_Larga_Fixa.csv` | 2007-03 a 2026-10 | 1.692.352 | [acessos-banda-larga-densidade](datasets/acessos-banda-larga-densidade.md) |
| `acessos-movel` | Acessos de telefonia móvel por município | `Acessos_Telefonia_Movel_<ano>_<1S|2S>.csv` | 2019-01 a 2026-10 | 5.267.981 (só o semestre `2019_1S`, convertido no ensaio; o ZIP tem 16 semestres e cerca de 179 milhões de linhas) | [acessos-movel](datasets/acessos-movel.md) |
| `acessos-movel-historico-modalidade` | Acessos de telefonia móvel de 2005 a 2018, por modalidade de cobrança | `Acessos_Telefonia_Movel_2005-2018_Modalidade.csv` | 2005-02 a 2018-12 | 96.813 | [acessos-movel-historico-modalidade](datasets/acessos-movel-historico-modalidade.md) |
| `acessos-movel-historico-tecnologia` | Acessos de telefonia móvel de 2005 a 2018, por tecnologia | `Acessos_Telefonia_Movel_2005-2018_Tecnologia.csv` | 2005-02 a 2018-12 | 175.055 | [acessos-movel-historico-tecnologia](datasets/acessos-movel-historico-tecnologia.md) |
| `acessos-movel-densidade` | Densidade de telefonia móvel | `Densidade_Telefonia_Movel.csv` | 2005-02 a 2026-10 | 494.724 | [acessos-movel-densidade](datasets/acessos-movel-densidade.md) |
| `acessos-fixa-autorizadas` | Acessos de telefonia fixa das autorizadas por município | `Acessos_Telefonia_Fixa_Autorizadas.csv` | 2007-06 a 2026-10 | 1.762.950 | [acessos-fixa-autorizadas](datasets/acessos-fixa-autorizadas.md) |
| `acessos-fixa-concessionarias` | Acessos de telefonia fixa das concessionárias por município | `Acessos_Telefonia_Fixa_Concessionarias.csv` | 2007-06 a 2026-10 | 5.511.397 | [acessos-fixa-concessionarias](datasets/acessos-fixa-concessionarias.md) |
| `acessos-fixa-densidade` | Densidade de telefonia fixa | `Densidade_Telefonia_Fixa.csv` | 2007-06 a 2026-10 | 1.302.905 | [acessos-fixa-densidade](datasets/acessos-fixa-densidade.md) |
| `acessos-tv` | Acessos de TV por assinatura por município | `Acessos_TV_Assinatura.csv` | 2012-01 a 2026-10 | 4.733.287 | [acessos-tv](datasets/acessos-tv.md) |
| `acessos-tv-densidade` | Densidade de TV por assinatura | `Densidade_TV_Assinatura.csv` | 2012-01 a 2026-10 | 996.898 | [acessos-tv-densidade](datasets/acessos-tv-densidade.md) |

**Coleções.** Cada ZIP baixado (`acessos-banda-larga/acessos-banda-larga@<AAAAMMDD>.zip` e os três irmãos) alimenta as tabelas da sua coleção. `quantilica anatel convert --dataset acessos-fixa` converte todas as tabelas de uma coleção que não é dataset; `--dataset acessos-movel` converte só a tabela principal (o id da coleção é também o da tabela principal).

**Fica para a R2** (aparece no ZIP e fica só no bruto, ou é outra fonte):

- `meu_municipio.zip` (`meu_municipio/meu_municipio.zip`, 19 MB, `Last-Modified` 03/01/2026): `Meu_Municipio_Acessos.csv` (15 MB; acessos e densidade por município e serviço, em formato empilhado) e `Meu_Municipio_Cobertura.csv` (131 MB; cobertura por operadora e tecnologia, em % de moradores, domicílios e área). É o único dado de **cobertura** achado por HTTP público; não entrou na R1 por decisão de escopo.
- Os CSVs largos `*_Colunas.csv` (um mês por coluna, a mesma informação dos longos), os `*_Total.csv` (somas nacionais) e o PDF `Densidades.pdf`.
- Estações, qualidade e reclamações: sem URL de arquivo conhecida; a página `dadosabertos/` e a listagem do diretório respondem 403 do Cloudflare (T0.13 do plano, fora da R1).

## Como a fonte publica

- **Endereços:** `https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/acessos_{banda_larga_fixa,telefonia_movel,telefonia_fixa,tv_por_assinatura}.zip`. O site fica atrás do Cloudflare: a listagem do diretório e a página `dadosabertos/` respondem 403 (não foram contornadas), e os ZIPs respondem 200 ao `default_client()` do SDK.
- **HTTP (sondagem de 25/12/2026):** `HEAD` responde 200 com `ETag` (estilo IIS, `"<hex>:<hex>"`), `Last-Modified`, `Content-Length` e `Accept-Ranges: bytes`; `If-None-Match` com o `ETag` atual dá **304** (em `HEAD` e em `GET`); `Range` dá 206 e `If-Range` com `ETag` errado dá 200 (corpo inteiro); o diretório central do ZIP se lê pela cauda por `Range`, sem baixar o arquivo. Tamanhos: 1.087.144.449 B (banda larga), 3.325.563.923 B (móvel), 138.100.035 B (fixa), 94.646.801 B (TV).
- **Cadência:** o plano de outubro media `Last-Modified` de 08/10/2026 nos quatro ZIPs (dados até 2026-08); em 25/12/2026 estão em 02/12 (banda larga, fixa e TV) e 08/12 (móvel), com dados até **2026-10**. Ou seja, a fonte atualiza cerca de uma vez por mês, com defasagem de um mês, e não todos os ZIPs no mesmo dia. `cadencia = monthly`.
- **Formato:** UTF-8 **com BOM**, separador `;`, CRLF, decimal com vírgula. Textos com apóstrofo vêm entre aspas duplas (`"Santa Bárbara d'Oeste"`).
- **Códigos:** `Código IBGE Município` é o código do **IBGE de 7 dígitos**; todos os códigos municipais dos datasets estavam entre os 5.571 municípios do `ibge-referencia/municipios` (nenhum fora). A junção é direta por `codigo_municipio_ibge`.
- **Dados pessoais:** nenhum dataset traz pessoa física (as linhas são agregados por prestadora, que são pessoas jurídicas; `tipo_pessoa` descreve o assinante, sem identificá-lo).
- **Licença:** a Anatel não declara uma licença no painel; vale a LAI e o Decreto 8.777/2016.

## Quebras que valem para mais de um conjunto

- **Banda larga, 2021:** o CSV passa de 13 para 16 colunas (entram `Velocidade`, `Tipo de Pessoa` e `Tipo de Produto`). Os membros de 2007 a 2020 ficam sem essas colunas no Parquet.
- **Móvel, 2019:** antes, só por região do PGO e DDD (sem município), em dois cortes (`acessos-movel-historico-modalidade` e `-tecnologia`); de 2019 em diante, por município (`acessos-movel`).
- **Particionamento:** o `LakeWriter` só particiona pelo nome do arquivo, não pelas linhas. As partições vêm do nome do membro do ZIP (`periodo=` na banda larga, `ano=`/`semestre=` no móvel); as tabelas cujo CSV traz todos os anos ficam sem partição.
- **Densidade:** a base é o domicílio na banda larga fixa, na telefonia fixa e na TV por assinatura, e o habitante na telefonia móvel (`Densidades.pdf`).

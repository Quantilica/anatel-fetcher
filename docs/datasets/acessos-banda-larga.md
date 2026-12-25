---
dataset:
  id: acessos-banda-larga
  colecao: acessos-banda-larga
  fonte: "anatel"
  titulo: "Acessos de banda larga fixa por município"
  resumo: "Acessos em serviço de banda larga fixa (SCM) por prestadora, município, faixa de velocidade, tecnologia e meio de acesso, por mês."
  orgao: "Agência Nacional de Telecomunicações (Anatel)"
  pagina_oficial: "https://www.anatel.gov.br/dadosabertos/"
  licenca: "Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016"
  periodicidade: "mensal; o ZIP é regerado inteiro a cada atualização"
  cobertura: {inicio: "2007-03", fim: em-curso}
  unidade: "acessos de uma prestadora num município, faixa de velocidade, tecnologia e meio de acesso, num mês"
  granularidade: {espacial: "município", temporal: "mês (fim de trimestre em 2007-2010)"}
  formato_bruto: "CSV no ZIP acessos_banda_larga_fixa.zip; UTF-8 com BOM, separador ponto e vírgula, decimal com vírgula, CRLF, aspas duplas nos textos com apóstrofo"
  lake: {estado: convertido, particoes: [periodo], chave: [periodo, ano, mes, cnpj, codigo_municipio_ibge, faixa_velocidade, tecnologia, meio_acesso], colunas: 16}
  unidades_de_medida: {quantidade_acessos: "acessos", velocidade_mbps: "Mbps"}
  dados_pessoais: nenhum
  eras:
    - {desde: "2011-01", mudanca: "a fonte passa de fins de trimestre para todos os meses"}
    - {desde: "2021-01", mudanca: "o CSV ganha velocidade_mbps, tipo_pessoa e tipo_produto (13 colunas antes, 16 depois)"}
  revisado_em: 2026-12-25
  versao_fetcher: 0.1.0
---

# Acessos de banda larga fixa por município

## Resumo

Acessos em serviço de **banda larga fixa** (Serviço de Comunicação Multimídia, SCM) por prestadora, município, faixa de velocidade, tecnologia e meio de acesso, mês a mês. É a tabela principal da coleção `acessos-banda-larga` e a base das análises de acesso à internet por município. 56.907.698 linhas em 12 membros do ZIP.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anatel/acessos-banda-larga` |
| Órgão | Agência Nacional de Telecomunicações (Anatel) |
| Página oficial | https://www.anatel.gov.br/dadosabertos/ |
| Licença | Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016 |
| Periodicidade | mensal; o ZIP é regerado inteiro a cada atualização |
| Cobertura | 2007-03 a em-curso |
| Unidade (uma linha) | acessos de uma prestadora num município, faixa de velocidade, tecnologia e meio de acesso, num mês |
| Granularidade | espacial: município; temporal: mês (fim de trimestre em 2007-2010) |
| Formato bruto | CSV no ZIP acessos_banda_larga_fixa.zip; UTF-8 com BOM, separador ponto e vírgula, decimal com vírgula, CRLF, aspas duplas nos textos com apóstrofo |
| Estado no lake | convertido |
| Partições | `periodo` |
| Chave | `periodo`, `ano`, `mes`, `cnpj`, `codigo_municipio_ibge`, `faixa_velocidade`, `tecnologia`, `meio_acesso` |
| Colunas | 16 |
| Unidades de medida | `quantidade_acessos`: acessos; `velocidade_mbps`: Mbps |
| Dados pessoais | nenhum |
| Eras | 2011-01: a fonte passa de fins de trimestre para todos os meses; 2021-01: o CSV ganha velocidade_mbps, tipo_pessoa e tipo_produto (13 colunas antes, 16 depois) |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.1.0 |

## Origem e coleta

- **Origem:** `https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/acessos_banda_larga_fixa.zip`, um ZIP de 1,09 GB (1.087.144.449 bytes) (medido em 25/12/2026; `Last-Modified` 02/12/2026). Esta tabela é o conjunto dos membros `Acessos_Banda_Larga_Fixa_<período>.csv` (um por biênio até 2020 e um por ano desde 2021). O site tem proteção contra robôs (a listagem do diretório responde 403): os endereços dos ZIPs são fixos.
- **No bruto:** `acessos-banda-larga/acessos-banda-larga@<AAAAMMDD>.zip`; o carimbo é o `Last-Modified` da fonte. A pasta é a coleção `acessos-banda-larga` (um ZIP, várias tabelas: `acessos-banda-larga`, `acessos-banda-larga-densidade`); uma versão nova do ZIP vira um arquivo novo ao lado e nada se apaga.
- **Frescor.** `HEAD` com `ETag` (estilo IIS, `"<hex>:<hex>"`), `Last-Modified` e `Content-Length` (política `HEAD_OR_MANIFEST`): com o mesmo `ETag`, o ZIP não é baixado. A fonte responde `304` a `If-None-Match` e aceita `Range` com `If-Range`, e o download interrompido é retomado de onde parou. Com `ETag` novo, o ZIP inteiro é baixado como versão nova (a fonte regera o arquivo todo) e todas as tabelas dele são reconvertidas: o `LakeWriter` decide por `sha256` do ZIP, não por membro.
- **Fica de fora (só no bruto):** os CSVs largos `*_Colunas.csv` (um mês por coluna, a mesma informação dos longos), os `*_Total.csv` (somas nacionais dos longos) e o PDF `Densidades.pdf` (metadados da densidade).

## Conteúdo

- Uma linha por combinação de prestadora (CNPJ), município, faixa de velocidade, tecnologia e meio de acesso (e, desde 2021, tipo de pessoa e de produto), com os acessos do mês. Cobertura real: de 2007-03 a 2026-10; 56.907.698 linhas.
- **Membros por período.** O ZIP traz um CSV por biênio de 2007 a 2020 (`2007-2010` a `2019-2020`) e um por ano desde 2021. Cada membro vira uma partição `periodo=` com o período do nome do membro, porque o `LakeWriter` só particiona pelo nome do arquivo, não pelas linhas; para filtrar por ano, use a coluna `ano`.
- Em 2007-2010 só há fins de trimestre (meses 3, 6, 9 e 12); de 2011 em diante, todos os meses.
- **Colunas por era:** os membros de 2007 a 2020 não têm `velocidade_mbps`, `tipo_pessoa` e `tipo_produto` (a coluna fica fora do Parquet e é listada em `quantilica.missing_columns` do rodapé); de 2021 em diante todas existem.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano` | `Ano` | inteiro | Ano de referência do acesso (quatro dígitos). | ano | — |
| `mes` | `Mês` | inteiro | Mês de referência, de 1 a 12. Nos anos de 2007 a 2010 a fonte só traz os fins de trimestre (3, 6, 9 e 12). | mês | — |
| `grupo_economico` | `Grupo Econômico` | texto | Grupo econômico da prestadora, como a fonte o rotula (por exemplo `TELEFÔNICA`, `OI`; `OUTROS` quando a prestadora não tem grupo próprio na classificação). Nulo quando a fonte não informa. | — | — |
| `nome_empresa` | `Empresa` | texto | Nome da prestadora (empresa) que informou o acesso. | — | — |
| `cnpj` | `CNPJ` | texto | CNPJ da prestadora, 14 dígitos sem máscara, como texto (com os zeros à esquerda). | — | — |
| `porte_prestadora` | `Porte da Prestadora` | texto | Porte da prestadora segundo a Anatel (`Grande Porte` ou `Pequeno Porte`). | — | — |
| `sigla_uf` | `UF` | texto | Sigla da unidade da federação do acesso (duas letras). | — | — |
| `nome_municipio` | `Município` | texto | Nome do município como a Anatel o publica (sem a sigla da UF). | — | — |
| `codigo_municipio_ibge` | `Código IBGE Município` | texto | Código do município no IBGE, 7 dígitos (inclui o dígito verificador), como texto. | — | — |
| `faixa_velocidade` | `Faixa de Velocidade` | texto | Faixa de velocidade contratada (`0Kbps a 512Kbps`, `512kbps a 2Mbps`, `2Mbps a 12Mbps`, `12Mbps a 34Mbps` e `> 34Mbps`). | — | — |
| `velocidade_mbps` | `Velocidade` | número | Velocidade contratada, em Mbps (a fonte usa vírgula decimal). Só existe a partir de 2021; antes, apenas a faixa. | Mbps | — |
| `tecnologia` | `Tecnologia` | texto | Tecnologia de acesso (`FTTH`, `ETHERNET`, `VSAT`, `Wi-Fi`, `xDSL`, `ADSL2`, `HFC`, `FTTB` e outras; os rótulos mudaram ao longo dos anos). | — | — |
| `meio_acesso` | `Meio de Acesso` | texto | Meio físico do acesso (`Fibra`, `Cabo Metálico`, `Rádio`, `Satélite`, `Cabo Coaxial`). | — | — |
| `tipo_pessoa` | `Tipo de Pessoa` | texto | Tipo de pessoa do assinante (`Pessoa Física` ou `Pessoa Jurídica`). Só existe a partir de 2021. | — | — |
| `tipo_produto` | `Tipo de Produto` | texto | Tipo de produto (`INTERNET`, `LINHA_DEDICADA`, `M2M`, `OUTROS`). Só existe a partir de 2021. | — | — |
| `quantidade_acessos` | `Acessos` | inteiro | Quantidade de acessos (linhas, assinaturas ou terminais em serviço) da combinação de colunas da linha no mês. | acessos | — |

## No lake

- Dataset `anatel/acessos-banda-larga`, partição `periodo=<período do membro>`; um Parquet (`acessos-banda-larga.parquet`) por membro.
- `ano` e `mes` ficam como colunas (a partição é `periodo`, não `ano`).
- O Parquet é tipado pelo contrato de colunas do fetcher (`contratos/acessos-banda-larga.columns.toml`, rascunhado com `quantilica lake propor-contrato` sobre uma conversão real e revisado à mão), com nomes descritivos em português: contagens são `int32`, medidas `float64`, e códigos, nomes e CNPJ são `string`.
- Uma coluna nova na fonte derruba a conversão do membro até entrar no contrato (`colunas_extras = "erro"`); um valor que não converte derruba o membro acima da tolerância do contrato.
- O CSV é lido com aspas duplas fixas: a detecção automática de dialeto do DuckDB escolhe `'` como escape, tira o apóstrofo de nomes como `Santa Bárbara d'Oeste` e, no membro de 2026 da banda larga, derruba a leitura.

## Cuidados de uso

- **Acessos, não pessoas:** `quantidade_acessos` conta acessos em serviço (um assinante pode ter vários, e há acessos de máquina a máquina); não é população atendida.
- **Linhas repetidas:** a fonte pode trazer a mesma combinação de colunas em mais de uma linha, com acessos diferentes: some `quantidade_acessos`, não deduplique.
- **Prestadora sem identificação:** `grupo_economico`, `nome_empresa` e `porte_prestadora` ficam nulos nas linhas em que a fonte não os informa; o `cnpj` vem sempre.
- **Quebra de série em 2021:** `tipo_pessoa`, `tipo_produto` e `velocidade_mbps` só existem desde 2021 (ausentes antes). Somas por UF e mês são comparáveis entre as eras; cortes por essas colunas não.
- **Fins de trimestre em 2007-2010:** não some meses de 2007-2010 como se fossem uma série mensal completa.
- **Junção com o IBGE:** `codigo_municipio_ibge` é o código do IBGE de 7 dígitos (texto, com o dígito verificador) e tem o mesmo nome e tipo de `ibge-referencia/municipios.codigo_municipio_ibge`: junte direto. Em 25/12/2026, nenhum código municipal do dataset ficava fora dos 5.571 municípios do IBGE.
- **Versão vigente:** o ZIP é regerado inteiro a cada atualização e o lake guarda só a versão vigente; as anteriores ficam no bruto. Compare períodos dentro da mesma versão.
- **Último mês:** o ZIP de 02/12/2026 vai até 2026-10 (defasagem de cerca de um mês).

## Exemplos

```python
import polars as pl

tabela = pl.scan_parquet(
    "lake/anatel/acessos-banda-larga/**/*.parquet", hive_partitioning=True
)
por_uf = (
    tabela.filter((pl.col("ano") == 2026) & (pl.col("mes") == 10))
    .group_by("sigla_uf")
    .agg(pl.col("quantidade_acessos").sum().alias("acessos"))
    .sort("acessos", descending=True)
    .collect()
)
```

## Referências

- Painéis de dados abertos da Anatel: https://www.anatel.gov.br/dadosabertos/
- Metadados da densidade: `Densidades.pdf`, dentro de cada ZIP.

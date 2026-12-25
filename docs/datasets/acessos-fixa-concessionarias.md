---
dataset:
  id: acessos-fixa-concessionarias
  colecao: acessos-fixa
  fonte: "anatel"
  titulo: "Acessos de telefonia fixa das concessionárias por município"
  resumo: "Acessos de telefonia fixa (STFC) das concessionárias por prestadora, município e tipo de atendimento, por mês."
  orgao: "Agência Nacional de Telecomunicações (Anatel)"
  pagina_oficial: "https://www.anatel.gov.br/dadosabertos/"
  licenca: "Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016"
  periodicidade: "mensal; o ZIP é regerado inteiro a cada atualização"
  cobertura: {inicio: "2007-06", fim: em-curso}
  unidade: "acessos de uma prestadora num município, por tipo de outorga, de pessoa e de atendimento, num mês"
  granularidade: {espacial: "município", temporal: "mês"}
  formato_bruto: "CSV no ZIP acessos_telefonia_fixa.zip; UTF-8 com BOM, separador ponto e vírgula, decimal com vírgula, CRLF, aspas duplas nos textos com apóstrofo"
  lake: {estado: convertido, particoes: [], chave: [ano, mes, cnpj, codigo_municipio_ibge, tipo_outorga, tipo_acesso, tipo_pessoa, tipo_atendimento], colunas: 14}
  unidades_de_medida: {quantidade_acessos: "acessos"}
  dados_pessoais: nenhum
  eras:
    []
  revisado_em: 2026-12-25
  versao_fetcher: 0.1.0
---

# Acessos de telefonia fixa das concessionárias por município

## Resumo

Acessos em serviço de **telefonia fixa** (Serviço Telefônico Fixo Comutado, STFC) das prestadoras **concessionárias**, por município, tipo de pessoa e de atendimento, mês a mês. 5.511.397 linhas. A outra metade do serviço está em `acessos-fixa-autorizadas`.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anatel/acessos-fixa-concessionarias` |
| Órgão | Agência Nacional de Telecomunicações (Anatel) |
| Página oficial | https://www.anatel.gov.br/dadosabertos/ |
| Licença | Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016 |
| Periodicidade | mensal; o ZIP é regerado inteiro a cada atualização |
| Cobertura | 2007-06 a em-curso |
| Unidade (uma linha) | acessos de uma prestadora num município, por tipo de outorga, de pessoa e de atendimento, num mês |
| Granularidade | espacial: município; temporal: mês |
| Formato bruto | CSV no ZIP acessos_telefonia_fixa.zip; UTF-8 com BOM, separador ponto e vírgula, decimal com vírgula, CRLF, aspas duplas nos textos com apóstrofo |
| Estado no lake | convertido |
| Partições | — |
| Chave | `ano`, `mes`, `cnpj`, `codigo_municipio_ibge`, `tipo_outorga`, `tipo_acesso`, `tipo_pessoa`, `tipo_atendimento` |
| Colunas | 14 |
| Unidades de medida | `quantidade_acessos`: acessos |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.1.0 |

## Origem e coleta

- **Origem:** `https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/acessos_telefonia_fixa.zip`, um ZIP de 138 MB (138.100.035 bytes) (medido em 25/12/2026; `Last-Modified` 02/12/2026). Esta tabela é o membro `Acessos_Telefonia_Fixa_Concessionarias.csv`. O site tem proteção contra robôs (a listagem do diretório responde 403): os endereços dos ZIPs são fixos.
- **No bruto:** `acessos-fixa/acessos-fixa@<AAAAMMDD>.zip`; o carimbo é o `Last-Modified` da fonte. A pasta é a coleção `acessos-fixa` (um ZIP, várias tabelas: `acessos-fixa-autorizadas`, `acessos-fixa-concessionarias`, `acessos-fixa-densidade`); uma versão nova do ZIP vira um arquivo novo ao lado e nada se apaga.
- **Frescor.** `HEAD` com `ETag` (estilo IIS, `"<hex>:<hex>"`), `Last-Modified` e `Content-Length` (política `HEAD_OR_MANIFEST`): com o mesmo `ETag`, o ZIP não é baixado. A fonte responde `304` a `If-None-Match` e aceita `Range` com `If-Range`, e o download interrompido é retomado de onde parou. Com `ETag` novo, o ZIP inteiro é baixado como versão nova (a fonte regera o arquivo todo) e todas as tabelas dele são reconvertidas: o `LakeWriter` decide por `sha256` do ZIP, não por membro.
- **Fica de fora (só no bruto):** os CSVs largos `*_Colunas.csv` (um mês por coluna, a mesma informação dos longos), os `*_Total.csv` (somas nacionais dos longos) e o PDF `Densidades.pdf` (metadados da densidade).

## Conteúdo

- Uma linha por combinação de prestadora, município, tipo de outorga, tipo de acesso, tipo de pessoa e tipo de atendimento (`URBANO`/`RURAL`), com os acessos do mês. Cobertura real: de 2007-06 a 2026-10 (233 meses); 5.511.397 linhas.
- A fonte separa as prestadoras por regime de outorga em dois CSVs com colunas diferentes (as concessionárias têm `tipo_acesso`); por isso são dois datasets.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano` | `Ano` | inteiro | Ano de referência do acesso (quatro dígitos). | ano | — |
| `mes` | `Mês` | inteiro | Mês de referência, de 1 a 12. | mês | — |
| `grupo_economico` | `Grupo Econômico` | texto | Grupo econômico da prestadora, como a fonte o rotula (por exemplo `TELEFÔNICA`, `OI`; `OUTROS` quando a prestadora não tem grupo próprio na classificação). Nulo quando a fonte não informa. | — | — |
| `nome_empresa` | `Empresa` | texto | Nome da prestadora (empresa) que informou o acesso. | — | — |
| `cnpj` | `CNPJ` | texto | CNPJ da prestadora, 14 dígitos sem máscara, como texto (com os zeros à esquerda). | — | — |
| `porte_prestadora` | `Porte da Prestadora` | texto | Porte da prestadora segundo a Anatel (`Grande Porte` ou `Pequeno Porte`). | — | — |
| `sigla_uf` | `UF` | texto | Sigla da unidade da federação do acesso (duas letras). | — | — |
| `nome_municipio` | `Município` | texto | Nome do município como a Anatel o publica (sem a sigla da UF). | — | — |
| `codigo_municipio_ibge` | `Código IBGE Município` | texto | Código do município no IBGE, 7 dígitos (inclui o dígito verificador), como texto. | — | — |
| `tipo_outorga` | `Tipo de Outorga` | texto | Tipo de outorga da prestadora (`Autorização` ou `Concessão`). | — | — |
| `tipo_acesso` | `Tipo do Acesso` | texto | Tipo do acesso da concessionária (`Individual em Serviço`, `TUP`, `Em Serviço`, `Instalado`, `AICE` e outros; a classificação mudou ao longo do tempo). | — | — |
| `tipo_pessoa` | `Tipo de Pessoa` | texto | Tipo de pessoa do assinante (`Pessoa Física`, `Pessoa Jurídica` ou `Não Informado`); nulo quando a fonte não informa. | — | — |
| `tipo_atendimento` | `Tipo de Atendimento` | texto | Tipo de atendimento (`URBANO`, `RURAL` ou `INDETERMINADO`); nulo quando a fonte não informa. | — | — |
| `quantidade_acessos` | `Acessos` | inteiro | Quantidade de acessos (linhas, assinaturas ou terminais em serviço) da combinação de colunas da linha no mês. | acessos | — |

## No lake

- Dataset sem partição, um Parquet (`acessos-fixa.parquet`) por ZIP vigente.
- Sem partição: o CSV traz todos os anos num arquivo só e o `LakeWriter` só particiona pelo nome do arquivo (não por linha). Filtre por `ano` e `mes`; o Parquet cabe num arquivo.
- O Parquet é tipado pelo contrato de colunas do fetcher (`contratos/acessos-fixa-concessionarias.columns.toml`, rascunhado com `quantilica lake propor-contrato` sobre uma conversão real e revisado à mão), com nomes descritivos em português: contagens são `int32`, medidas `float64`, e códigos, nomes e CNPJ são `string`.
- Uma coluna nova na fonte derruba a conversão do membro até entrar no contrato (`colunas_extras = "erro"`); um valor que não converte derruba o membro acima da tolerância do contrato.
- O CSV é lido com aspas duplas fixas: a detecção automática de dialeto do DuckDB escolhe `'` como escape, tira o apóstrofo de nomes como `Santa Bárbara d'Oeste` e, no membro de 2026 da banda larga, derruba a leitura.

## Cuidados de uso

- **Acessos, não pessoas:** `quantidade_acessos` conta acessos em serviço (um assinante pode ter vários, e há acessos de máquina a máquina); não é população atendida.
- **Linhas repetidas:** a fonte pode trazer a mesma combinação de colunas em mais de uma linha, com acessos diferentes: some `quantidade_acessos`, não deduplique.
- **Prestadora sem identificação:** `grupo_economico`, `nome_empresa` e `porte_prestadora` ficam nulos nas linhas em que a fonte não os informa; o `cnpj` vem sempre.
- **`tipo_acesso` mistura classificações:** `Individual em Serviço`, `TUP`, `Instalado`, `AICE` e outros convivem na mesma coluna e mudaram ao longo do tempo; confira os valores presentes antes de agrupar.
- **Não some autorizadas e concessionárias sem conferir:** o total do serviço é a soma dos dois datasets; o CSV `Acessos_Telefonia_Fixa_Total.csv` (só no bruto) traz a soma nacional por tipo de outorga.
- **Junção com o IBGE:** `codigo_municipio_ibge` é o código do IBGE de 7 dígitos (texto, com o dígito verificador) e tem o mesmo nome e tipo de `ibge-referencia/municipios.codigo_municipio_ibge`: junte direto. Em 25/12/2026, nenhum código municipal do dataset ficava fora dos 5.571 municípios do IBGE.
- **Versão vigente:** o ZIP é regerado inteiro a cada atualização e o lake guarda só a versão vigente; as anteriores ficam no bruto. Compare períodos dentro da mesma versão.
- **Último mês:** o ZIP de 02/12/2026 vai até 2026-10 (defasagem de cerca de um mês).

## Exemplos

```python
import polars as pl

tabela = pl.scan_parquet("lake/anatel/acessos-fixa-concessionarias/**/*.parquet")
por_ano = (
    tabela.filter(pl.col("mes") == 12)
    .group_by("ano")
    .agg(pl.col("quantidade_acessos").sum().alias("acessos"))
    .sort("ano")
    .collect()
)
```

## Referências

- Painéis de dados abertos da Anatel: https://www.anatel.gov.br/dadosabertos/
- Metadados da densidade: `Densidades.pdf`, dentro de cada ZIP.

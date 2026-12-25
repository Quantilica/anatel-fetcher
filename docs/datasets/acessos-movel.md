---
dataset:
  id: acessos-movel
  colecao: acessos-movel
  fonte: "anatel"
  titulo: "Acessos de telefonia móvel por município"
  resumo: "Acessos de telefonia móvel (SMP) por prestadora, município, DDD, modalidade de cobrança e tecnologia, por mês, desde 2019."
  orgao: "Agência Nacional de Telecomunicações (Anatel)"
  pagina_oficial: "https://www.anatel.gov.br/dadosabertos/"
  licenca: "Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016"
  periodicidade: "mensal; o ZIP é regerado inteiro a cada atualização"
  cobertura: {inicio: "2019-01", fim: em-curso}
  unidade: "acessos de uma prestadora num município, DDD, modalidade, tecnologia, tipo de pessoa e de produto, num mês"
  granularidade: {espacial: "município", temporal: "mês (arquivos semestrais)"}
  formato_bruto: "CSV no ZIP acessos_telefonia_movel.zip; UTF-8 com BOM, separador ponto e vírgula, decimal com vírgula, CRLF, aspas duplas nos textos com apóstrofo"
  lake: {estado: convertido, particoes: [ano, semestre], chave: [ano, semestre, mes, cnpj, codigo_municipio_ibge, codigo_nacional, codigo_nacional_chip, modalidade_cobranca, tecnologia, tipo_pessoa, tipo_produto], colunas: 16}
  unidades_de_medida: {quantidade_acessos: "acessos"}
  dados_pessoais: nenhum
  eras:
    - {desde: "2019-01", mudanca: "o CSV por município começa; antes, só por região do PGO e DDD (datasets `acessos-movel-historico-*`)"}
  revisado_em: 2026-12-25
  versao_fetcher: 0.1.0
---

# Acessos de telefonia móvel por município

## Resumo

Acessos em operação (chips ativos) de **telefonia móvel** (Serviço Móvel Pessoal, SMP) por prestadora, município, código nacional (DDD), modalidade de cobrança, tecnologia, tipo de pessoa e de produto, mês a mês **desde 2019**. É a tabela principal da coleção `acessos-movel`; o histórico de 2005 a 2018, sem município, está em `acessos-movel-historico-modalidade` e `acessos-movel-historico-tecnologia`.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anatel/acessos-movel` |
| Órgão | Agência Nacional de Telecomunicações (Anatel) |
| Página oficial | https://www.anatel.gov.br/dadosabertos/ |
| Licença | Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016 |
| Periodicidade | mensal; o ZIP é regerado inteiro a cada atualização |
| Cobertura | 2019-01 a em-curso |
| Unidade (uma linha) | acessos de uma prestadora num município, DDD, modalidade, tecnologia, tipo de pessoa e de produto, num mês |
| Granularidade | espacial: município; temporal: mês (arquivos semestrais) |
| Formato bruto | CSV no ZIP acessos_telefonia_movel.zip; UTF-8 com BOM, separador ponto e vírgula, decimal com vírgula, CRLF, aspas duplas nos textos com apóstrofo |
| Estado no lake | convertido |
| Partições | `ano`, `semestre` |
| Chave | `ano`, `semestre`, `mes`, `cnpj`, `codigo_municipio_ibge`, `codigo_nacional`, `codigo_nacional_chip`, `modalidade_cobranca`, `tecnologia`, `tipo_pessoa`, `tipo_produto` |
| Colunas | 16 |
| Unidades de medida | `quantidade_acessos`: acessos |
| Dados pessoais | nenhum |
| Eras | 2019-01: o CSV por município começa; antes, só por região do PGO e DDD (datasets `acessos-movel-historico-*`) |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.1.0 |

## Origem e coleta

- **Origem:** `https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/acessos_telefonia_movel.zip`, um ZIP de 3,33 GB (3.325.563.923 bytes) (medido em 25/12/2026; `Last-Modified` 08/12/2026). Esta tabela é o conjunto dos membros `Acessos_Telefonia_Movel_<ano>_<1S|2S>.csv`. O site tem proteção contra robôs (a listagem do diretório responde 403): os endereços dos ZIPs são fixos.
- **No bruto:** `acessos-movel/acessos-movel@<AAAAMMDD>.zip`; o carimbo é o `Last-Modified` da fonte. A pasta é a coleção `acessos-movel` (um ZIP, várias tabelas: `acessos-movel`, `acessos-movel-historico-modalidade`, `acessos-movel-historico-tecnologia`, `acessos-movel-densidade`); uma versão nova do ZIP vira um arquivo novo ao lado e nada se apaga.
- **Frescor.** `HEAD` com `ETag` (estilo IIS, `"<hex>:<hex>"`), `Last-Modified` e `Content-Length` (política `HEAD_OR_MANIFEST`): com o mesmo `ETag`, o ZIP não é baixado. A fonte responde `304` a `If-None-Match` e aceita `Range` com `If-Range`, e o download interrompido é retomado de onde parou. Com `ETag` novo, o ZIP inteiro é baixado como versão nova (a fonte regera o arquivo todo) e todas as tabelas dele são reconvertidas: o `LakeWriter` decide por `sha256` do ZIP, não por membro.
- **Fica de fora (só no bruto):** os CSVs largos `*_Colunas.csv` (um mês por coluna, a mesma informação dos longos), os `*_Total.csv` (somas nacionais dos longos) e o PDF `Densidades.pdf` (metadados da densidade).

## Conteúdo

- Uma linha por combinação de prestadora (CNPJ), município, DDD do terminal e do chip, modalidade de cobrança, tecnologia, tipo de pessoa e tipo de produto, com os acessos do mês.
- **Membros semestrais.** Um CSV por semestre desde 2019 (`2019_1S` a `2026_2S`), de 0,6 a 1,8 GB cada; cada membro vira uma partição `ano=<ano>/semestre=S1|S2`. O ZIP de 08/12/2026 tem 16 membros semestrais e vai até 2026-10.
- Cobertura medida na conversão real de `2019_1S` (único semestre convertido na verificação de 25/12/2026): 5.267.981 linhas, meses 1 a 6. As demais partições seguem o mesmo layout (17 colunas na fonte, conferido no cabeçalho de `2026_2S`).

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
| `codigo_nacional` | `Código Nacional` | texto | Código nacional (DDD) do terminal. | — | — |
| `codigo_nacional_chip` | `Código Nacional (Chip)` | texto | Código nacional (DDD) em que o chip foi habilitado. | — | — |
| `modalidade_cobranca` | `Modalidade de Cobrança` | texto | Modalidade de cobrança (`Pré-pago` ou `Pós-pago`). | — | — |
| `tecnologia` | `Tecnologia` | texto | Tecnologia de rede do acesso móvel (`LTE`, `GSM`, `WCDMA` e `CDMA IS 95`). | — | — |
| `geracao_tecnologia` | `Tecnologia Geração` | texto | Geração da tecnologia (`2G`, `3G` ou `4G`). | — | — |
| `tipo_pessoa` | `Tipo de Pessoa` | texto | Tipo de pessoa do assinante (`Pessoa Física` ou `Pessoa Jurídica`). | — | — |
| `tipo_produto` | `Tipo de Produto` | texto | Tipo de produto (`VOZ+DADOS`, `VOZ`, `DADOS`, `M2M_PADRAO`, `M2M_ESPECIAL`, `OCIOSO` e outros). | — | — |
| `quantidade_acessos` | `Acessos` | inteiro | Quantidade de acessos (linhas, assinaturas ou terminais em serviço) da combinação de colunas da linha no mês. | acessos | — |

## No lake

- Dataset `anatel/acessos-movel`, partições `ano=` e `semestre=` do nome do membro; um Parquet (`acessos-movel.parquet`) por semestre.
- `ano` sai do Parquet (é a partição); `mes` continua coluna.
- O Parquet é tipado pelo contrato de colunas do fetcher (`contratos/acessos-movel.columns.toml`, rascunhado com `quantilica lake propor-contrato` sobre uma conversão real e revisado à mão), com nomes descritivos em português: contagens são `int32`, medidas `float64`, e códigos, nomes e CNPJ são `string`.
- Uma coluna nova na fonte derruba a conversão do membro até entrar no contrato (`colunas_extras = "erro"`); um valor que não converte derruba o membro acima da tolerância do contrato.
- O CSV é lido com aspas duplas fixas: a detecção automática de dialeto do DuckDB escolhe `'` como escape, tira o apóstrofo de nomes como `Santa Bárbara d'Oeste` e, no membro de 2026 da banda larga, derruba a leitura.

## Cuidados de uso

- **Acessos, não pessoas:** `quantidade_acessos` conta acessos em serviço (um assinante pode ter vários, e há acessos de máquina a máquina); não é população atendida.
- **Linhas repetidas:** a fonte pode trazer a mesma combinação de colunas em mais de uma linha, com acessos diferentes: some `quantidade_acessos`, não deduplique.
- **Prestadora sem identificação:** `grupo_economico`, `nome_empresa` e `porte_prestadora` ficam nulos nas linhas em que a fonte não os informa; o `cnpj` vem sempre.
- **Dois DDD por linha:** `codigo_nacional` é o DDD do terminal e `codigo_nacional_chip`, o do chip; os dois podem diferir.
- **Não some com o histórico:** `acessos-movel-historico-modalidade` e `-tecnologia` cobrem 2005-2018 em dois cortes do mesmo universo (por modalidade e por tecnologia); somar os dois dobra a contagem, e nenhum tem município.
- **Volume:** o ZIP completo traz cerca de 179 milhões de linhas (medida da sondagem de outubro/2026); leia por partição (`ano=`/`semestre=`) em vez de varrer tudo.
- **Junção com o IBGE:** `codigo_municipio_ibge` é o código do IBGE de 7 dígitos (texto, com o dígito verificador) e tem o mesmo nome e tipo de `ibge-referencia/municipios.codigo_municipio_ibge`: junte direto. Em 25/12/2026, nenhum código municipal do dataset ficava fora dos 5.571 municípios do IBGE.
- **Versão vigente:** o ZIP é regerado inteiro a cada atualização e o lake guarda só a versão vigente; as anteriores ficam no bruto. Compare períodos dentro da mesma versão.
- **Último mês:** o ZIP de 02/12/2026 vai até 2026-10 (defasagem de cerca de um mês).

## Exemplos

```python
import polars as pl

tabela = pl.scan_parquet(
    "lake/anatel/acessos-movel/**/*.parquet", hive_partitioning=True
)
por_modalidade = (
    tabela.filter((pl.col("ano") == 2019) & (pl.col("mes") == 6))
    .group_by("modalidade_cobranca")
    .agg(pl.col("quantidade_acessos").sum().alias("acessos"))
    .collect()
)
```

## Referências

- Painéis de dados abertos da Anatel: https://www.anatel.gov.br/dadosabertos/
- Metadados da densidade: `Densidades.pdf`, dentro de cada ZIP.

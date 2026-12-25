---
dataset:
  id: acessos-movel-historico-tecnologia
  colecao: acessos-movel
  fonte: "anatel"
  titulo: "Acessos de telefonia móvel de 2005 a 2018, por tecnologia"
  resumo: "Acessos de telefonia móvel de 2005 a 2018 por prestadora, UF, região do PGO e código nacional, por tecnologia, sem município."
  orgao: "Agência Nacional de Telecomunicações (Anatel)"
  pagina_oficial: "https://www.anatel.gov.br/dadosabertos/"
  licenca: "Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016"
  periodicidade: "mensal; o ZIP é regerado inteiro a cada atualização"
  cobertura: {inicio: "2005-02", fim: em-curso}
  unidade: "acessos de uma prestadora numa UF, região do PGO e DDD, por tecnologia, num mês"
  granularidade: {espacial: "UF, região do PGO e DDD (sem município)", temporal: "mês"}
  formato_bruto: "CSV no ZIP acessos_telefonia_movel.zip; UTF-8 com BOM, separador ponto e vírgula, decimal com vírgula, CRLF, aspas duplas nos textos com apóstrofo"
  lake: {estado: convertido, particoes: [], chave: [ano, mes, cnpj, sigla_uf, regiao_pgo, codigo_nacional, tecnologia], colunas: 12}
  unidades_de_medida: {quantidade_acessos: "acessos"}
  dados_pessoais: nenhum
  eras:
    - {desde: "2019-01", mudanca: "a fonte passa a publicar por município (dataset `acessos-movel`)"}
  revisado_em: 2026-12-25
  versao_fetcher: 0.1.0
---

# Acessos de telefonia móvel de 2005 a 2018, por tecnologia

## Resumo

Acessos de **telefonia móvel de 2005 a 2018**, por prestadora, UF, região do Plano Geral de Outorgas (PGO) e código nacional (DDD), cortados por **tecnologia**. Antes de 2019 a Anatel não publica município; este é o histórico que antecede `acessos-movel`. 175.055 linhas.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anatel/acessos-movel-historico-tecnologia` |
| Órgão | Agência Nacional de Telecomunicações (Anatel) |
| Página oficial | https://www.anatel.gov.br/dadosabertos/ |
| Licença | Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016 |
| Periodicidade | mensal; o ZIP é regerado inteiro a cada atualização |
| Cobertura | 2005-02 a em-curso |
| Unidade (uma linha) | acessos de uma prestadora numa UF, região do PGO e DDD, por tecnologia, num mês |
| Granularidade | espacial: UF, região do PGO e DDD (sem município); temporal: mês |
| Formato bruto | CSV no ZIP acessos_telefonia_movel.zip; UTF-8 com BOM, separador ponto e vírgula, decimal com vírgula, CRLF, aspas duplas nos textos com apóstrofo |
| Estado no lake | convertido |
| Partições | — |
| Chave | `ano`, `mes`, `cnpj`, `sigla_uf`, `regiao_pgo`, `codigo_nacional`, `tecnologia` |
| Colunas | 12 |
| Unidades de medida | `quantidade_acessos`: acessos |
| Dados pessoais | nenhum |
| Eras | 2019-01: a fonte passa a publicar por município (dataset `acessos-movel`) |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.1.0 |

## Origem e coleta

- **Origem:** `https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/acessos_telefonia_movel.zip`, um ZIP de 3,33 GB (3.325.563.923 bytes) (medido em 25/12/2026; `Last-Modified` 08/12/2026). Esta tabela é o membro `Acessos_Telefonia_Movel_2005-2018_Tecnologia.csv`. O site tem proteção contra robôs (a listagem do diretório responde 403): os endereços dos ZIPs são fixos.
- **No bruto:** `acessos-movel/acessos-movel@<AAAAMMDD>.zip`; o carimbo é o `Last-Modified` da fonte. A pasta é a coleção `acessos-movel` (um ZIP, várias tabelas: `acessos-movel`, `acessos-movel-historico-modalidade`, `acessos-movel-historico-tecnologia`, `acessos-movel-densidade`); uma versão nova do ZIP vira um arquivo novo ao lado e nada se apaga.
- **Frescor.** `HEAD` com `ETag` (estilo IIS, `"<hex>:<hex>"`), `Last-Modified` e `Content-Length` (política `HEAD_OR_MANIFEST`): com o mesmo `ETag`, o ZIP não é baixado. A fonte responde `304` a `If-None-Match` e aceita `Range` com `If-Range`, e o download interrompido é retomado de onde parou. Com `ETag` novo, o ZIP inteiro é baixado como versão nova (a fonte regera o arquivo todo) e todas as tabelas dele são reconvertidas: o `LakeWriter` decide por `sha256` do ZIP, não por membro.
- **Fica de fora (só no bruto):** os CSVs largos `*_Colunas.csv` (um mês por coluna, a mesma informação dos longos), os `*_Total.csv` (somas nacionais dos longos) e o PDF `Densidades.pdf` (metadados da densidade).

## Conteúdo

- Uma linha por combinação de prestadora, UF, região do PGO, código nacional e tecnologia, com os acessos do mês. Cobertura real: de 2005-02 a 2018-12 (167 meses); 175.055 linhas.
- `regiao_pgo` é a região (1, 2 ou 3) do Plano Geral de Outorgas do SMP.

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
| `regiao_pgo` | `Região PGO` | texto | Região do Plano Geral de Outorgas (1, 2 ou 3) da UF e do código nacional; o histórico de 2005 a 2018 não traz município. | — | — |
| `codigo_nacional` | `Código Nacional` | texto | Código nacional (DDD) do terminal. | — | — |
| `tecnologia` | `Tecnologia` | texto | Tecnologia ou classe do acesso móvel (`WCDMA`, `GSM`, `LTE`, `M2M Padrão`, `Dados Banda Larga` e outras; os rótulos mudaram ao longo dos anos). | — | — |
| `geracao_tecnologia` | `Tecnologia Geração` | texto | Geração da tecnologia (`1G` a `4G`, e `M2M` para os acessos de máquina a máquina). | — | — |
| `quantidade_acessos` | `Acessos` | inteiro | Quantidade de acessos (linhas, assinaturas ou terminais em serviço) da combinação de colunas da linha no mês. | acessos | — |

## No lake

- Dataset sem partição, um Parquet (`acessos-movel.parquet`) por ZIP vigente.
- Sem partição: o CSV traz todos os anos num arquivo só e o `LakeWriter` só particiona pelo nome do arquivo (não por linha). Filtre por `ano` e `mes`; o Parquet cabe num arquivo.
- O Parquet é tipado pelo contrato de colunas do fetcher (`contratos/acessos-movel-historico-tecnologia.columns.toml`, rascunhado com `quantilica lake propor-contrato` sobre uma conversão real e revisado à mão), com nomes descritivos em português: contagens são `int32`, medidas `float64`, e códigos, nomes e CNPJ são `string`.
- Uma coluna nova na fonte derruba a conversão do membro até entrar no contrato (`colunas_extras = "erro"`); um valor que não converte derruba o membro acima da tolerância do contrato.
- O CSV é lido com aspas duplas fixas: a detecção automática de dialeto do DuckDB escolhe `'` como escape, tira o apóstrofo de nomes como `Santa Bárbara d'Oeste` e, no membro de 2026 da banda larga, derruba a leitura.

## Cuidados de uso

- **Acessos, não pessoas:** `quantidade_acessos` conta acessos em serviço (um assinante pode ter vários, e há acessos de máquina a máquina); não é população atendida.
- **Dois cortes do mesmo universo:** este dataset e o irmão por modalidade somam o mesmo total de acessos; use um só. O irmão: `acessos-movel-historico-modalidade`.
- **Prestadora sem identificação:** `grupo_economico`, `nome_empresa` e `porte_prestadora` ficam nulos nas linhas em que a fonte não os informa; o `cnpj` vem sempre.
- **Sem município:** não há como juntar com `ibge-referencia/municipios`; o recorte menor é UF mais DDD.
- **Tecnologias:** rótulos de tecnologia e geração mudam ao longo dos anos (`AMPS` a `LTE`, `M2M` etc.); confira os valores presentes antes de agrupar.
- **Versão vigente:** o ZIP é regerado inteiro a cada atualização e o lake guarda só a versão vigente; as anteriores ficam no bruto. Compare períodos dentro da mesma versão.
- **Série encerrada:** termina em 2018-12; de 2019 em diante use `acessos-movel`.

## Exemplos

```python
import polars as pl

tabela = pl.scan_parquet("lake/anatel/acessos-movel-historico-tecnologia/**/*.parquet")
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

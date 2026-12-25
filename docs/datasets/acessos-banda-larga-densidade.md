---
dataset:
  id: acessos-banda-larga-densidade
  colecao: acessos-banda-larga
  fonte: "anatel"
  titulo: "Densidade de banda larga fixa"
  resumo: "Densidade de banda larga fixa (acessos por 100 domicílios) no Brasil, nas UFs e nos municípios, por mês."
  orgao: "Agência Nacional de Telecomunicações (Anatel)"
  pagina_oficial: "https://www.anatel.gov.br/dadosabertos/"
  licenca: "Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016"
  periodicidade: "mensal; o ZIP é regerado inteiro a cada atualização"
  cobertura: {inicio: "2007-03", fim: em-curso}
  unidade: "densidade do serviço num nível geográfico (Brasil, UF ou município), num mês"
  granularidade: {espacial: "Brasil, UF e município", temporal: "mês"}
  formato_bruto: "CSV no ZIP acessos_banda_larga_fixa.zip; UTF-8 com BOM, separador ponto e vírgula, decimal com vírgula, CRLF, aspas duplas nos textos com apóstrofo"
  lake: {estado: convertido, particoes: [], chave: [ano, mes, nivel_geografico, sigla_uf, codigo_municipio_ibge], colunas: 7}
  unidades_de_medida: {densidade: "acessos por 100 domicílios"}
  dados_pessoais: nenhum
  eras:
    - {desde: "2007-03", mudanca: "a série começa em fins de trimestre; os municípios têm registro desde o início"}
  revisado_em: 2026-12-25
  versao_fetcher: 0.1.0
---

# Densidade de banda larga fixa

## Resumo

**Densidade** de banda larga fixa: acessos por 100 domicílios, por mês, nos níveis Brasil, UF e município. Tabela `acessos-banda-larga-densidade` da coleção `acessos-banda-larga` (1.692.352 linhas), publicada pela Anatel junto dos acessos do mesmo serviço. Os acessos de que a densidade deriva estão em `acessos-banda-larga`.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `anatel/acessos-banda-larga-densidade` |
| Órgão | Agência Nacional de Telecomunicações (Anatel) |
| Página oficial | https://www.anatel.gov.br/dadosabertos/ |
| Licença | Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016 |
| Periodicidade | mensal; o ZIP é regerado inteiro a cada atualização |
| Cobertura | 2007-03 a em-curso |
| Unidade (uma linha) | densidade do serviço num nível geográfico (Brasil, UF ou município), num mês |
| Granularidade | espacial: Brasil, UF e município; temporal: mês |
| Formato bruto | CSV no ZIP acessos_banda_larga_fixa.zip; UTF-8 com BOM, separador ponto e vírgula, decimal com vírgula, CRLF, aspas duplas nos textos com apóstrofo |
| Estado no lake | convertido |
| Partições | — |
| Chave | `ano`, `mes`, `nivel_geografico`, `sigla_uf`, `codigo_municipio_ibge` |
| Colunas | 7 |
| Unidades de medida | `densidade`: acessos por 100 domicílios |
| Dados pessoais | nenhum |
| Eras | 2007-03: a série começa em fins de trimestre; os municípios têm registro desde o início |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.1.0 |

## Origem e coleta

- **Origem:** `https://www.anatel.gov.br/dadosabertos/paineis_de_dados/acessos/acessos_banda_larga_fixa.zip`, um ZIP de 1,09 GB (1.087.144.449 bytes) (medido em 25/12/2026; `Last-Modified` 02/12/2026). Esta tabela é o membro `Densidade_Banda_Larga_Fixa.csv`. O site tem proteção contra robôs (a listagem do diretório responde 403): os endereços dos ZIPs são fixos.
- **No bruto:** `acessos-banda-larga/acessos-banda-larga@<AAAAMMDD>.zip`; o carimbo é o `Last-Modified` da fonte. A pasta é a coleção `acessos-banda-larga` (um ZIP, várias tabelas: `acessos-banda-larga`, `acessos-banda-larga-densidade`); uma versão nova do ZIP vira um arquivo novo ao lado e nada se apaga.
- **Frescor.** `HEAD` com `ETag` (estilo IIS, `"<hex>:<hex>"`), `Last-Modified` e `Content-Length` (política `HEAD_OR_MANIFEST`): com o mesmo `ETag`, o ZIP não é baixado. A fonte responde `304` a `If-None-Match` e aceita `Range` com `If-Range`, e o download interrompido é retomado de onde parou. Com `ETag` novo, o ZIP inteiro é baixado como versão nova (a fonte regera o arquivo todo) e todas as tabelas dele são reconvertidas: o `LakeWriter` decide por `sha256` do ZIP, não por membro.
- **Fica de fora (só no bruto):** os CSVs largos `*_Colunas.csv` (um mês por coluna, a mesma informação dos longos), os `*_Total.csv` (somas nacionais dos longos) e o PDF `Densidades.pdf` (metadados da densidade).

## Conteúdo

- Uma linha por mês e nível geográfico: `Brasil` (uma linha por mês), `UF` (27 por mês) e `Municipio`. Cobertura real de 2007-03 a 2026-10 (206 meses); 1.692.352 linhas.
- No nível `UF`, `nome_municipio` repete a sigla da UF e `codigo_municipio_ibge` é o código da UF seguido de `00000` (por exemplo `1200000`); no nível `Brasil`, `sigla_uf` e `nome_municipio` são `Brasil` e o código é `0000000`.
- **Definição da fonte** (`Densidades.pdf`, dentro do ZIP): acessos por 100 domicílios em operação ou em serviço, conforme o serviço.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano` | `Ano` | inteiro | Ano de referência do dado (quatro dígitos). | ano | — |
| `mes` | `Mês` | inteiro | Mês de referência, de 1 a 12. | mês | — |
| `sigla_uf` | `UF` | texto | Sigla da unidade da federação (`Brasil` no nível nacional). Vazia nas linhas sem registro. | — | — |
| `nome_municipio` | `Município` | texto | Nome do município; a sigla da UF no nível `UF` e `Brasil` no nível nacional. Vazio nas linhas sem registro. | — | — |
| `codigo_municipio_ibge` | `Código IBGE` | texto | Código IBGE do município (7 dígitos, texto) no nível `Municipio`; no nível `UF`, o código da UF seguido de `00000` (por exemplo `1200000`); `0000000` no nível `Brasil`. Vazio nas linhas sem registro. | — | — |
| `densidade` | `Densidade` | número | Densidade do serviço no mês e no nível geográfico da linha, em acessos por 100 domicílios (a fonte usa vírgula decimal). Vazia nas linhas sem registro. | acessos por 100 domicílios | — |
| `nivel_geografico` | `Nível Geográfico Densidade` | texto | Nível geográfico da linha: `Brasil`, `UF` (o nome do município repete a sigla da UF) ou `Municipio`. | — | — |

## No lake

- Dataset sem partição, um Parquet (`acessos-banda-larga.parquet`) por ZIP vigente.
- Sem partição: o CSV traz todos os anos num arquivo só e o `LakeWriter` só particiona pelo nome do arquivo (não por linha). Filtre por `ano` e `mes`; o Parquet cabe num arquivo.
- O Parquet é tipado pelo contrato de colunas do fetcher (`contratos/acessos-banda-larga-densidade.columns.toml`, rascunhado com `quantilica lake propor-contrato` sobre uma conversão real e revisado à mão), com nomes descritivos em português: contagens são `int32`, medidas `float64`, e códigos, nomes e CNPJ são `string`.
- Uma coluna nova na fonte derruba a conversão do membro até entrar no contrato (`colunas_extras = "erro"`); um valor que não converte derruba o membro acima da tolerância do contrato.
- O CSV é lido com aspas duplas fixas: a detecção automática de dialeto do DuckDB escolhe `'` como escape, tira o apóstrofo de nomes como `Santa Bárbara d'Oeste` e, no membro de 2026 da banda larga, derruba a leitura.

## Cuidados de uso

- **Base da densidade:** acessos por 100 domicílios. Não compare com a densidade de outro serviço sem conferir a base (a móvel é por habitante; banda larga fixa, telefonia fixa e TV por assinatura, por domicílio).
- **Linhas sem registro:** a fonte traz linhas só com ano, mês e nível geográfico (`UF`, município, código e densidade vazios); elas ficam no lake com esses campos nulos. Filtre `densidade IS NOT NULL`.
- **Valores altos:** em municípios muito pequenos a densidade pode passar de 100 (a fonte divide por uma população ou um número de domicílios baixos); não é erro de conversão.
- **Níveis na mesma tabela:** somar `densidade` entre níveis, ou entre municípios, não tem sentido; escolha um `nivel_geografico`.
- **Junção com o IBGE:** `codigo_municipio_ibge` é o código do IBGE de 7 dígitos (texto, com o dígito verificador) e tem o mesmo nome e tipo de `ibge-referencia/municipios.codigo_municipio_ibge`: junte direto. Em 25/12/2026, nenhum código municipal do dataset ficava fora dos 5.571 municípios do IBGE.
- **Versão vigente:** o ZIP é regerado inteiro a cada atualização e o lake guarda só a versão vigente; as anteriores ficam no bruto. Compare períodos dentro da mesma versão.
- **Último mês:** o ZIP de 02/12/2026 vai até 2026-10 (defasagem de cerca de um mês).

## Exemplos

```python
import polars as pl

tabela = pl.scan_parquet("lake/anatel/acessos-banda-larga-densidade/**/*.parquet")
brasil = (
    tabela.filter(pl.col("nivel_geografico") == "Brasil")
    .select("ano", "mes", "densidade")
    .sort("ano", "mes")
    .collect()
)
```

## Referências

- Painéis de dados abertos da Anatel: https://www.anatel.gov.br/dadosabertos/
- Metadados da densidade: `Densidades.pdf`, dentro de cada ZIP.

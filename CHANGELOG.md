# Changelog

Todas as alterações notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [0.1.0] - 2026-12-25

### Adicionado
- Versão inicial do pacote `anatel-fetcher` (`quantilica anatel`): os ZIPs de acessos por município dos quatro serviços (banda larga fixa, telefonia móvel, telefonia fixa e TV por assinatura), com a densidade de cada um.
- Catálogo com quatro coleções (`acessos-banda-larga`, `acessos-movel`, `acessos-fixa`, `acessos-tv`), um ZIP por pasta do bruto; `list`, `check` e `sync` pelo SDK `FetcherApp`, com frescor por `HEAD` (`ETag`/`Last-Modified`): ZIP que não mudou não é baixado de novo, `ETag` novo baixa o ZIP inteiro como versão nova e o download interrompido é retomado por `Range` (`If-Range`). Um download por vez no host da Anatel (proteção contra robôs).
- Conversor do lake (`AnatelLakeConverter`, sobre o `SpecLakeConverter`, com `inventory()`) com onze datasets tipados, cada um lido do(s) seu(s) membro(s) do ZIP, um membro por vez: `acessos-banda-larga` (`periodo=`), `acessos-movel` (`ano=`/`semestre=`), `acessos-movel-historico-modalidade`, `acessos-movel-historico-tecnologia`, `acessos-fixa-autorizadas`, `acessos-fixa-concessionarias`, `acessos-tv` e as quatro densidades (`acessos-*-densidade`). Contratos de colunas em `contratos/*.columns.toml`, rascunhados com `quantilica lake propor-contrato` sobre dado real e revisados.
- Documentação por dataset (`docs/`) com o esquema de referência do lake e a tabela de variáveis, e testes (catálogo, sync com servidor falso incluindo 304 e retomada por `Range`, lake tipado com fixtures recortadas do dado real, inventário, virada de ano e o kit do fetcher).
- **Limites conhecidos:** sem partição `ano=`/`mes=` por linha (o `LakeWriter` só particiona pelo nome do arquivo): as tabelas cujo CSV traz todos os anos ficam sem partição, e a banda larga particiona pelo período do membro (`2007-2010`, ..., `2021`). Um ZIP novo reconverte todos os seus membros (a idempotência do `LakeWriter` é por `sha256` do ZIP). Ficam para versões futuras: `meu_municipio.zip`, os CSVs largos, os totais e os painéis sem URL de arquivo conhecida.

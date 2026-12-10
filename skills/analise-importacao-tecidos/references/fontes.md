# Fontes de dados

## 1. Comex Stat (MDIC) — mercado total
- API pública: `POST https://api-comexstat.mdic.gov.br/general`
  ```json
  {"flow":"import","monthDetail":true,"period":{"from":"2025-01","to":"2025-12"},
   "filters":[{"filter":"heading","values":["5407","5512","6001"]}],
   "details":["ncm"],"metrics":["metricFOB","metricKG"]}
  ```
  Uma chamada por ano, com retry (a API cai às vezes). Sem quantidade em metros — só FOB e kg.
- Segmentos usados no estudo: sintético/artificial plano, revestido/plastificado, malha, algodão, outros tecidos. 2025 ≈ US$ 1,71 bi.
- Não identifica importador. Para empresa, use a base de linhas.

## 2. Base de linhas de importação (DI a DI) — concorrentes
Exportada pelo usuário (ex.: `base_consol_25_e_26`). Colunas principais:
`Ano/Mês da Operação, NCM, Provável Importador, Provável Exportador, Palavras-chave, Composição, GRAMATURA, LARGURA, PRODUTO CONC, Quantidade importada (Soma), Un. de medida, Valor FOB Total (Soma), Peso Líquido (Soma), Valor Frete Total (Soma), País de Origem`.

Armadilhas conhecidas:
- **2025 × 2026 diferentes**: em 2025 a DI costuma trazer nome/código do artigo; em 2026 só palavras-chave. O nome em 2026 muitas vezes tem de ser deduzido (mesma ficha técnica que em 2025 tinha ≥60% do valor com um nome).
- **GRAMATURA/LARGURA vazias** em parte das linhas (concentrado em meses recentes): ler da descrição antes de excluir.
- **Unidade**: METRO ou QUILOGRAMA (LIQUIDO). Para comparar em metros converta kg com g/m² e largura; sem as duas, a linha fica fora das comparações em metros (mas entra no US$).
- Linhas sem quantidade: entram no US$ da empresa, fora de volume/preço. Diga quantas são.
- Nomes de importador variam: normalize por grupo (ex.: FATEX → CORTTEX; filiais e CNPJs do mesmo grupo juntos). Exclua outras empresas homônimas ("FOCUS COMERCIAL" que não é a Focus).
- Uma base pode ter muitas linhas pequenas por DI (Rozac 2025) — conte linhas com cuidado; compare valor, não número de linhas.

## 3. Sistema da Focus (EXCIM)
- Fonte oficial das compras da Focus. Já houve divergência: jan/fev 2025 com ~US$ 23 mi a mais no estudo do que no sistema. Não usar uma no lugar da outra sem o usuário decidir.
- Cadastro de materiais da Focus dá o nome do artigo (família, grupo, status Inline/New/OutOfLine).

## 4. Dicionários de concorrentes
- Parnassa: dicionário código Parnassa (CÓD. na DI) → artigo Focus equivalente, com g/m², largura e composição.
- Adar: planilha de classificação com coluna PRODUTO, casada pela chave (ano, mês, NCM, FOB arredondado).
- CKS e outros: nomes de catálogo/book reconhecidos nas palavras-chave.

## 5. Outras
- IEMI: produção de peças no Brasil e roupa importada (cuidado com o período: peças jan–set, importada jan–out).
- Frete: `Valor Frete Total` da base; pico por mês de chegada.
- Arquivos de outros países (México, Paraguai) e rankings de confecção às vezes vêm misturados nos zips — descarte.

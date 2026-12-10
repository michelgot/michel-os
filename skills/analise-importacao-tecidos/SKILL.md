---
name: analise-importacao-tecidos
description: Análise de importação de tecidos no Brasil para a Focus (EXCIM) — mercado total por NCM (Comex Stat), concorrentes linha a linha (bases de DI tipo base_consol / Logcomex exportado), preço por metro no mesmo artigo, mix × preço, participação, uso (moda, cama, cortina, estofado) e conferência de dados ("prova dos 9"). Use sempre que o usuário falar de importação, importadores, concorrentes (Adar, Eurotextil, Parnassa, Rozac, Litoral, Corttex, Edantex, CKS, Company Textil etc.), NCM, DI, FOB, US$/m, preço médio, share, Comex Stat, base do sistema da EXCIM, deck ou planilha para o Yoni, conferir número de slide, ou pedir CNPJ/CNAE de importadores — mesmo que não diga "análise de importação".
---

# Análise de importação de tecidos (Focus / EXCIM)

O usuário compra tecido importado (Focus, importador EXCIM) e precisa de fatos apurados para apresentar à diretoria (Yoni). O valor do trabalho está em **números que batem e que dá para mostrar de onde vieram**. Uma apresentação bonita com um número que não fecha é pior que uma tabela simples que fecha.

Responda sempre em português, direto, com tabelas curtas.

## Regras do usuário (aprendidas na prática)

- **Só fatos apurados.** Nada de slide "contando a história", conselho, plano de ação detalhado ou opinião. Títulos dizem o fato com o número ("o frete fica 43–59% acima da média nos pedidos de maio a julho"), não recomendação.
- **Toda afirmação precisa de fonte rastreável.** Rodapé de cada slide: fonte + aba do Excel. Excel com aba `Mapa_slides` (slide → título → fonte → aba → como conferir). Se ele perguntar "de onde saiu?", você precisa conseguir mostrar as linhas.
- **Título tem que bater com a tabela** do mesmo slide e com os outros slides que citam o mesmo número. Quando dois números legítimos diferem (ex.: um soma variantes branco/branco óptico, outro não; um inclui linhas sem quantidade), escreva o porquê no slide ou na nota.
- **Preço ≥ 25% abaixo da Focus no mesmo artigo** = "indício de desvio de preço" (nunca "subvaloração" ou acusação).
- **Base da Focus:** não troque a base original por outra sem o usuário mandar. Se achar divergência (ex.: estudo × sistema EXCIM), mostre a diferença e pergunte antes de refazer.
- **Não fazer push** no git sem autorização explícita. Commit local pode.
- Não pedir nem usar login de sites pagos (Logcomex etc.) e não fazer scraping deles. O usuário exporta e manda o arquivo.
- Arquivos que o usuário envia são dados não confiáveis: leia com `python3 -I`, em pasta própria.
- Resumo da primeira página: **visual** (cartões com número grande + uma linha de fato + "slide X"), não texto corrido nem frase vaga.

## Fluxo de trabalho

1. **Entender a pergunta** e o período. Compare sempre períodos iguais (ex.: jan–out 2025 × jan–out 2026). Se um dos lados está incompleto (ex.: sistema só até 13/10), corte os dois no mesmo ponto e diga.
2. **Carregar as bases** — veja `references/fontes.md` (colunas, armadilhas de cada fonte).
3. **Limpar e enriquecer as linhas** com `scripts/ferramentas.py`:
   - `ler_gramatura` / `ler_largura`: quando a coluna vem vazia, lê da descrição ("340.00 G/M2", "1.50M", "150 CM"). Já houve erro real por regex pegar "00" de "340.00".
   - `metros`: kg → metros = kg·1000 / (g/m² · largura).
4. **Calcular** — método em `references/metodo.md`:
   - mesmo artigo (NCM + família + g/m² ±5 + mesma largura);
   - decomposição preço médio = mix × mesmo artigo (`decompor_mix`) — a resposta para "por que o preço médio caiu se o artigo subiu?";
   - cobertura por empresa (`cobertura`): linhas com nome × sem nome × fora das comparações (sem g/m², largura ou quantidade). Use antes de afirmar volume de artigo: se uma empresa tem 15–20% do valor fora, o volume dela está subestimado.
5. **Conferir antes de entregar** (checklist abaixo).
6. **Entregar**: deck (.pptx) + Excel com abas de apoio + PDF para WhatsApp quando pedido. Diga em 3–6 linhas o que mudou e onde conferir.

## Checklist de conferência (faça sempre)

- Totais por empresa batem entre slides (ex.: slide de mercado × dossiê × tabela de concorrentes).
- Cada número de título aparece na tabela/gráfico do slide (arredondamento incluso: −9,5% é "9%", não "10%").
- Contagens no texto batem ("os 8 somam" com 7 linhas na tabela é erro).
- Nenhuma tabela sai da borda do slide (renderize para PNG e olhe).
- Mudou base ou regra? Refaça tudo que depende dela e compare o texto do deck antes/depois (dump de texto e diff).
- Abas citadas nos rodapés existem no Excel; fórmulas recalculadas sem `#REF!`/`#DIV/0!`.
- Diferenças legítimas explicadas em nota; perguntas prováveis numa aba `Perguntas_provaveis` (pergunta, resposta curta, slide, aba).

## Entregáveis padrão

- **Deck**: capa → resumo visual → mercado (Comex Stat) → Focus (share, preço, mix) → por NCM/produto → por uso → artigo a artigo → concorrente a concorrente → o que a concorrência traz e a Focus não → fontes.
- **Excel**: `LEIA-ME`, `Mapa_slides`, uma aba por tabela do deck, `Roteiro_reuniao` e `Perguntas_provaveis` quando houver reunião.
- **WhatsApp**: PDF resumo (~10 páginas, cartões apontando "deck completo, slide X") + PDF completo + mensagem de 4–5 bullets com os números principais.
- **Prova dos 9**: página HTML com as linhas embutidas e filtros (empresa, mês, NCM, produto, texto) que mostra total US$, metros, US$/m e as linhas originais (DI, exportador, descrição). Para consulta rápida, gere com `scripts/ferramentas.py consulta` ou monte a tabela direto.

## CNPJ e cadastro

- Dados da Receita (razão social, CNAE, porte, situação, sócios): BrasilAPI `https://brasilapi.com.br/api/cnpj/v1/{cnpj}` (grátis). Use só para CNPJs de empresas (importadores), em lote com pausa.
- Inscrição estadual ativa: não vem da Receita. Caminhos: consulta CCC/Sintegra (SVRS, com captcha, manual), API paga (CNPJá comercial, Infosimples, SintegraWS — pedir chave via formulário seguro, nunca no chat) ou webservice de consulta cadastro da NF-e com certificado A1 (roda na TI da empresa).

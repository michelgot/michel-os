# Método

## Mesmo artigo
Duas linhas são o mesmo artigo quando têm: mesmo NCM (8 dígitos, ou o par 5407.51/52), mesma família de tecido (liso tela/Oxford, percal, veludo, malha moda, viscose, linho…), mesma fibra base (com/sem elastano), gramatura até ±5 g/m² e mesma faixa de largura. Para a Focus, use o nome do cadastro; para concorrentes, nome declarado quando houver e, senão, a ficha técnica.

Some variantes de cor do mesmo artigo (tinto, branco, branco óptico) quando comparar volume — e diga que somou.

## Preço
- Plano: US$/m. Malha: US$/kg (ou US$/m se a maior parte for declarada em metro). Regra: unidade do produto = metro se ≥60% do valor foi declarado em metro.
- Preço do mês com menos de 5% do volume não entra no mínimo/máximo.
- Diferença vs Focus: (preço concorrente / preço Focus − 1). ≥25% abaixo → "indício de desvio de preço".

## Mix × mesmo artigo (por que a média caiu se o artigo subiu)
Preço médio P = Σ valor / Σ metros.
- P_mix = metros de 2026 de cada artigo × preço de 2025 do artigo ÷ metros 2026 (artigo novo: preço 2026 deflacionado pelo índice dos artigos comuns).
- Efeito mix = P_mix / P_2025 − 1; efeito preço (mesmo artigo) = P_2026 / P_mix − 1; os dois multiplicados dão a variação da média.
- Mostre os artigos que mais puxam: contribuição = (participação 2026 − participação 2025) × (preço ref. do artigo − P_2025).
- Implementado em `scripts/ferramentas.py: decompor_mix`.

## Share e crescimento
- Share = valor da empresa / mercado do mesmo segmento e período (Comex Stat), não sobre a soma dos concorrentes.
- Crescimento sempre no mesmo recorte de meses; se o último mês está parcial, corte.
- Trimestre a trimestre (índice encadeado) e "3º tri 26 direto contra 3º tri 25" dão números diferentes — diga qual está no destaque.

## Uso (moda plano, malha, cama, cortina, estofado, calçados/bolsas, workwear)
Pela descrição/palavras-chave da linha (ex.: BLACKOUT/CORTINA → cortina; PERCAL/LENÇOL → cama; SUEDE+SOFÁ/ESTOFADO → estofado). Linhas sem descrição: mostrar separado ou ratear — e dizer qual.

## Cobertura (gap) por empresa
Para cada empresa e ano, classifique cada linha pela melhor informação:
1 nome na DI/cadastro · 2 nome deduzido (mesmo produto de 2025) · 3 nome nas palavras-chave · 4 nome só na coluna PRODUTO CONC · 5 sem nome, só ficha técnica · 6 sem g/m² ou largura · 7 sem quantidade.
Gap = 6 + 7: está no total em US$ e fora das tabelas artigo a artigo. Se o gap for relevante (>10% do valor), avise no slide que o volume daquela empresa está subestimado. Implementado em `cobertura`.

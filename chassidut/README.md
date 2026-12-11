# Chassidut bilíngue (hebraico ⇄ português)

Ferramenta que pega os clássicos da Chassidut direto do **Sefaria** e gera uma edição bilíngue no
estilo ArtScroll:

- **hebraico original à direita**, **português à esquerda**, parágrafo por parágrafo;
- **negrito = tradução literal**; texto normal = explicação intercalada;
- notas de rodapé curtas, sempre citando a fonte;
- links para cada fonte: as **citadas no próprio texto**, os **comentários sobre o livro** que o
  Sefaria tiver (que também vão para o tradutor usar nas notas) e as **ligações automáticas do
  Sefaria** (marcadas "conferir", porque às vezes vêm erradas).

Começa pelo *Toledot Yaakov Yosef* (edição Eichen, Jerusalém 2011, no Sefaria), mas funciona com
qualquer livro do Sefaria (Noam Elimelech, Kedushat Levi, Meor Einayim, Degel Machane Efraim,
Tanya...).

Exemplo pronto: [`exemplos/toledot_yaakov_yosef_hakdama.html`](exemplos/toledot_yaakov_yosef_hakdama.html)
(Introdução, §1–15). O livro inteiro já está baixado em `saida/Toldot_Yaakov_Yosef/` (um JSON por
seção, com o hebraico, as fontes e as traduções feitas até agora).

## Instalar

```bash
cd chassidut
pip install -r requirements.txt
ant auth login        # ou: export ANTHROPIC_API_KEY=...
```

## Usar

```bash
# ver as seções do livro / baixar o livro inteiro
python -m chassidut secoes "Toldot Yaakov Yosef"
python -m chassidut baixar "Toldot Yaakov Yosef"

# traduzir agora (ex.: só os 10 primeiros parágrafos da Introdução) e gerar o HTML
python -m chassidut traduzir "Toldot Yaakov Yosef, Introduction" --ate 10

# mais barato (metade do preço): enviar em lote e buscar depois (normalmente < 1h)
python -m chassidut lote    "Toldot Yaakov Yosef, Bereshit"
python -m chassidut coletar "Toldot Yaakov Yosef, Bereshit"

# só gerar o HTML do que já foi traduzido
python -m chassidut html "Toldot Yaakov Yosef, Introduction"
```

Os resultados ficam em `saida/<livro>/<seção>.json` e `.html`. O HTML pode ser aberto no
navegador ou impresso em PDF.

### API HTTP (opcional)

```bash
uvicorn chassidut.servidor:app
# GET  /secoes?livro=Toldot Yaakov Yosef
# GET  /ler?ref=Toldot Yaakov Yosef, Introduction        -> página bilíngue
# GET  /traducao?ref=...&de=1&ate=10                      -> JSON
# POST /traduzir?ref=...&de=1&ate=10                      -> traduz o que falta
```

## Como economiza tokens

1. **Nunca traduz duas vezes**: cada parágrafo é salvo assim que fica pronto; se parar no meio,
   é só rodar de novo e ele continua de onde parou.
2. Vários parágrafos por chamada (~6.000 caracteres de hebraico), e o modelo **não repete o
   hebraico** na resposta: devolve só tradução, notas e fontes.
3. As instruções fixas ficam no começo da chamada, marcadas para cache.
4. `lote` usa a Batch API: **50% mais barato**.
5. `--esforco low|medium|high` (padrão `medium`). Para trechos cabalísticos mais densos, `high`.
6. O texto do Sefaria fica em cache local (`cache/`), sem baixar duas vezes.

Ordem de grandeza: o *Toledot* inteiro tem ~6.800 parágrafos (~2,9 milhões de caracteres
hebraicos). O programa mostra os tokens gastos ao fim de cada execução: traduza uma seção primeiro
e multiplique para ter a estimativa real antes de mandar o livro todo.

## Fidelidade

As regras de tradução estão em [`chassidut/prompt.py`](chassidut/prompt.py): nada de resumir ou
pular frases, todo o hebraico aparece em negrito na ordem original, abreviações por extenso, e
nenhuma referência inventada (o que não tiver certeza sai marcado "(fonte a verificar)"). Mesmo
assim, é tradução feita por IA: confira os trechos importantes com o original, que fica sempre do
lado.

## Limitações

- **HebrewBooks** não tem API, só PDFs escaneados; por isso a fonte é o Sefaria. Um livro que só
  exista no HebrewBooks precisaria de OCR antes.
- O texto do Sefaria do *Toledot* tem licença CC-BY-NC: uso pessoal/não comercial, citando a fonte
  (o HTML já cita).
- Não encontrei no Sefaria comentários sobre o *Toledot*; quando um livro tiver (ex.: Tanya), eles entram
  sozinhos nas notas.

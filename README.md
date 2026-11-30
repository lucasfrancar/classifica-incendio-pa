# Classifica Incêndio PA

Protótipo funcional 0.1 em Streamlit, com entrevista **uma pergunta por tela**.

## O que esta versão faz
- Cadastro da edificação e identificação de ocupação inicial.
- Carga de incêndio de referência para um conjunto limitado de ocupações.
- População por pavimento e cadastro opcional de ambientes.
- Matriz de risco (IT 01 — Parte I, Tabela 3).
- Número mínimo de saídas **pela Tabela A6** (ambiente ou pavimento), sem confundir com quantidade de escadas.
- Perfil a2 de referência para ensino E-1; distâncias máximas de referência da IT 05.
- Distância máxima de caminhamento até extintores (IT 03 — Parte I).
- Exportação/importação de respostas em JSON e relatório preliminar TXT/JSON.

## O que esta versão AINDA NÃO faz
- Não implementa a matriz completa de exigências da IT 01, larguras de saídas, perfis de risco à vida de outras ocupações, sistemas de hidrantes/brigadas/iluminação, nem saídas verticais e descargas finais.
- Não avalia geometria, distâncias efetivas em planta, localização de extintores/hidrantes, afastamentos ou isolamento de risco.
- Não faz enquadramento automático de ocupações mistas; para essas situações exibe pendências.
- Não emite aprovação, AVCB, CLCB ou declaração de conformidade.

**Importante:** valores de referência devem ser confirmados nas ITs e em suas condições de aplicação pelo responsável técnico.

## Como publicar no Streamlit (sem programar)
1. Crie um repositório **público** no GitHub com nome `classifica-incendio-pa`.
2. Extraia o arquivo ZIP e envie `streamlit_app.py`, `rules.py`, `requirements.txt`, `README.md` e a pasta opcional `tests/` para a **raiz** do repositório. Não envie apenas o ZIP.
3. Abra https://share.streamlit.io e escolha **Deploy a public app from GitHub**.
4. Selecione seu repositório, branch `main` e arquivo principal `streamlit_app.py`.
5. Clique em **Deploy**.

## Como testar localmente (opcional)
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
python -m unittest discover -s tests
```

## Fontes para a revisão técnica
- IT 01 Parte I: https://www.bombeiros.pa.gov.br/wp-content/uploads/2019/01/IT-01-PARTE-I.pdf
- IT 02 Parte IV: https://www.bombeiros.pa.gov.br/wp-content/uploads/2019/01/IT-02-Parte-IV-16-01-2019.pdf
- IT 05 Parte I: https://www.bombeiros.pa.gov.br/wp-content/uploads/2019/01/IT-05-Parte-I.pdf
- IT 03 Parte I: https://www.bombeiros.pa.gov.br/wp-content/uploads/2019/01/IT-03-Parte-I-17-01-18.pdf

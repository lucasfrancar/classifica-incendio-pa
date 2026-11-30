# Classifica Incêndio PA — protótipo 0.2

Aplicação Streamlit para **classificação e pré-dimensionamento quantitativo** de medidas de segurança contra incêndio no Estado do Pará. A aplicação **não analisa plantas, localizações, afastamentos nem garante conformidade**.

## Novidades v0.2

- Assistente com **uma pergunta por etapa** e perguntas condicionais.
- Matriz de sistemas exigidos segundo **IT 01 – Parte I**: Tabela 4 (pequenas edificações dos grupos D e E), Tabela 4D (serviços profissionais) e Tabela 4E (educacional), com observações das notas especiais.
- Indicação preliminar do **tipo de escada** conforme **IT 05 – Parte I, Tabela A12** (perfil a2 e alturas usuais).
- Saídas horizontais mínimas por ambiente e pavimento pela **Tabela A6**.
- Largura horizontal total de referência pelo perfil a2 (**Tabela A9**), sem distribuir essa largura entre portas.
- Largura vertical **global** estimada para abandono **simultâneo** no perfil a2 (**Tabela A11**), sem determinar número de escadas.
- Indicação de barra antipânico como verificação condicional para altas populações, nunca conformidade automática.
- Salvamento e importação de respostas em JSON (compatível com JSON da versão 0.1).
- Relatório com fontes, condicionantes e pendências visíveis.

### Limites importantes

- O **número definitivo de escadas**, seu dimensionamento por abandono faseado e a **quantidade de descargas finais** não são inferidos automaticamente das saídas horizontais. A IT 05, item 6.5.2.1, remete à Tabela A5, que no documento consultado trata de densidade populacional. A determinação completa exige compatibilização normativa e critérios de independência das rotas.
- Em ocupações **mistas**, a aplicação não adota automaticamente a maior carga para todo o edifício. Exigências ficam pendentes de avaliação das regras de ocupação mista.
- Para divisões fora dos grupos D e E as tabelas de exigência **ainda não foram digitalizadas**. Não se deve inferir requisitos com base em outros grupos.
- Não se determina quantidade/posição de hidrantes, extintores, chuveiros ou equipamentos em planta.
- Os resultados usam as **ITs do CBMPA encontradas no catálogo oficial**. Confirme eventuais substituições, revisões e disposições transitórias antes de uso profissional.

## Instalação local

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Publicar no Streamlit Community Cloud

1. Envie `streamlit_app.py`, `rules.py`, `requirements.txt` e `README.md` **na raiz** do repositório GitHub.
2. No Streamlit Community Cloud, selecione branch `main` e arquivo `streamlit_app.py`.
3. Uma atualização no GitHub normalmente aciona o redeploy da aplicação existente.

## Testar

```bash
python -m unittest discover -s tests -v
```

## Referências oficiais

- IT 01 – Parte I: https://www.bombeiros.pa.gov.br/wp-content/uploads/2021/04/IT-01-PARTE-I-EXIGENCIAS-DAS-MEDIDAS-DE-SEGURANCA-CONTRA-INCENDIO-E-EMERGENCIAS-1.pdf
- IT 05 – Parte I: https://www.bombeiros.pa.gov.br/wp-content/uploads/2019/01/IT-05-Parte-I.pdf
- Catálogo de ITs: https://www.bombeiros.pa.gov.br/instrucoes-tecnicas/

Esta ferramenta não substitui projeto ou parecer de responsável técnico habilitado.

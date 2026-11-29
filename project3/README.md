# Extração híbrida de grafos de conhecimento clínico

# Hybrid Extraction of Clinical Knowledge Graphs

O Projeto 3 investiga se oferecer candidatos sintáticos e exemplos anotados a um modelo de linguagem melhora a extração de entidades e relações do MultiCaRe. O grafo registra os trechos que sustentam as afirmações e alimenta um explorador educacional.

## Slides

[Slides em PDF](assets/slides/slides.pdf)

## Demonstração executável

Abra o [explorador de demonstração](data/processed/demo/explorador.html) no navegador. Ele usa anotações manuais de um excerto do MultiCaRe. Para reproduzir a demonstração com Python 3.11 ou superior, execute na raiz do repositório.

```powershell
python project3/pipelines/run_p3.py demo
```

To launch interactive extraction with all modes available, run `python project3/pipelines/run_p3.py serve --model qwen2.5:7b --maccrobat project3/data/external/MACCROBAT2020.zip` and open `http://127.0.0.1:8000`. Ollama must be running with the model installed. Choose Direct, Hybrid, or Hybrid + MACCROBAT examples in the page. The explorer opens with the preprocessed `PMC4073451_01` graph, centered at 80% width; its case text is loaded in the form as an editable example. Drag the graph to move it and use the mouse wheel or zoom buttons to zoom. **Center graph** restores the initial view. Panels can be dragged by their headers, resized from their edges, and closed with ×. See the [run instructions](src/README.md) for variants and setup.

Os modos de extração em lote e avaliação e os requisitos do modelo estão nas [instruções de execução](src/README.md).

## Metodologia

1. Ler os casos do MultiCaRe e processá-los em janelas de até quatro sentenças com sobreposição de uma sentença. Os offsets usam posições de caracteres Python, com fim exclusivo.
2. No modo híbrido, enviar ao modelo candidatos sem tipo, obtidos por POS-tagging, chunking e expressões regulares para unidades de medida. Na variante complementar, o prompt também inclui exemplos de entidades do MACCROBAT. No modo direto, o modelo recebe o texto e os mesmos tipos permitidos.
3. O modelo atribui os tipos de entidade, identifica relações dirigidas e classifica o estado da afirmação. O código exige evidências literais localizáveis, verifica os extremos e a direção das relações e registra itens rejeitados. A checagem textual garante a localização do trecho. O suporte semântico depende da interpretação do modelo e da revisão humana.
4. Deduplicar entidades por posição e tipo. Havendo estados conflitantes para a mesma menção, conservar o primeiro e registrar o conflito. Deduplicar relações por extremos, tipo e estado. Gerar arestas de agrupamento com o paciente e exportar JSON, CSV e o explorador.

### Confronto com trabalho anterior

O P2 classificava candidatos por similaridade lexical e produzia relações por gatilhos. O P3 usa o contexto para atribuir todos os tipos das entidades e interpretar as relações clínicas entre elas. Os candidatos sintáticos continuam disponíveis como apoio à extração. Na validação, as regras conferem evidência e compatibilidade das relações. [Relatório do P2](../project2/README.md)

## Fonte de dados adicional

O MACCROBAT v2 contém anotações manuais de relatos clínicos em inglês. O importador lê as anotações BRAT do ZIP oficial para selecionar exemplos com tipos compatíveis, registra seus PMIDs e exclui documentos que coincidam com artigos reservados por PMID ou sobreposição textual. Os rótulos de sintomas e achados agregados no corpus fazem parte dos rótulos sem correspondência direta. [MACCROBAT no Figshare](https://figshare.com/articles/dataset/MACCROBAT2018/9764942) · [Mapeamento e protocolo](data/interim/README.md)

## Modelo lógico

![Modelo lógico do grafo clínico](assets/images/modelo-logico.png)

Cada menção clínica guarda o tipo, estado, posições e evidência. As arestas guardam o tipo, a origem, o destino, estado e evidência. A saída vincula tudo ao identificador do caso e do artigo.

## Análises que podem ser realizadas

Buscar quais exames revelaram um achado, em que regiões anatômicas ele foi localizado e quais conexões aparecem como confirmadas, negadas ou incertas. Os relatórios experimentais também permitem revisar falsos positivos, omissões e saídas rejeitadas por variante.

## Ferramentas

Python implementa o pipeline e a avaliação. NLTK gera candidatos sintáticos nos modos híbridos. Ollama serve o modelo de linguagem. O explorador é um HTML autônomo com JavaScript.

## Resultados

A execução do `evaluate` com Qwen2.5 7B comparou as três variantes nos mesmos 11 excertos. O F1 de entidades foi de 39,1% no modo direto, 41,8% no híbrido e 61,4% no híbrido com MACCROBAT. O F1 de relações foi de 0%, 0% e 30,0%, respectivamente. As três relações corretas vieram do excerto `PMC4630775_01`. [Relatório da avaliação](data/processed/evaluate/report.json) · [Configuração da execução](data/processed/evaluate/run.json)

O [passo a passo do pipeline](passo-a-passo-maccrobat.md) acompanha esse excerto desde a seleção dos candidatos até a avaliação. A demonstração manual usa o caso `PMC4073451_01` e contém seis menções e quatro relações clínicas.

### Aplicação

Busque `slight swelling` para encontrar o exame que revelou o achado. Selecione `intraoral examination` para inspecionar a relação negada. A busca por uma menção ausente mostra quando a consulta fica sem conexão no grafo.

![Explorador exibindo a evidência de uma relação negada](assets/images/explorador.png)

## Como modelos de linguagem foram usados

O pipeline usa o modelo para detectar menções adicionais, atribuir tipos, interpretar negação e incerteza e extrair relações entre entidades com evidência. As três variantes permitem medir a contribuição dos candidatos sintáticos e a dos exemplos anotados separadamente.

## Referências bibliográficas

- Nievas Offidani et al. (2025). *An Open-Source Clinical Case Dataset for Medical Image Classification and Multimodal AI Applications*. [MultiCaRe](https://doi.org/10.3390/DATA10080123)
- Caufield, J. Harry (2020). *MACCROBAT*, versão 2. [Figshare](https://doi.org/10.6084/m9.figshare.9764942)
- [Documentação da API de chat do Ollama](https://docs.ollama.com/api/chat)

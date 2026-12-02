# Projeto Extração Híbrida de Grafos de Conhecimento Clínico com Modelos de Linguagem

# Project Hybrid Extraction of Clinical Knowledge Graphs with Language Models

O Projeto 3 investiga se um modelo de linguagem extrai melhor entidades e relações clínicas do MultiCaRe quando recebe ajuda de outras técnicas. A primeira ajuda são candidatos sintáticos gerados pelas regras do Projeto 2. A segunda são exemplos anotados do MACCROBAT. Toda afirmação do grafo guarda o trecho do relato que a sustenta. O grafo alimenta um explorador que permite navegar por um caso, buscar achados entre casos e comparar dois relatos.

Estrutura desta pasta (simplificação do Cookiecutter Data Science, conforme o template):

```
project3
├── README.md                        <- este documento
├── planejamento.md                  <- pergunta de pesquisa, protocolo e ordem de execução
├── passo-a-passo-maccrobat.md       <- uma chamada do pipeline acompanhada passo a passo
├── data
│   ├── external                     <- MACCROBAT2020.zip, baixado localmente (fora do git)
│   ├── interim                      <- split.json, reference.json, demo.json e guia de anotação
│   └── processed
│       ├── demo                     <- grafo anotado à mão do caso PMC4073451_01
│       ├── evaluate                 <- run.json, report.json e grafos das três variantes
│       └── baseline_p2              <- Projeto 2 pontuado na mesma referência
├── pipelines
│   ├── run_p3.py                    <- ponto de entrada: demo, extract, evaluate e serve
│   ├── p2_baseline.py               <- roda o Projeto 2 nos excertos de teste
│   └── notebooks
│       └── demo_projeto3.ipynb      <- demonstração executável dos resultados
├── src
│   ├── README.md                    <- instruções de instalação e execução
│   ├── extraction.py                <- candidatos, prompt, chamada ao modelo e validação
│   ├── maccrobat.py                 <- importador e filtro de contaminação do MACCROBAT
│   ├── evaluation.py                <- referência e métricas exatas
│   ├── analysis.py                  <- métricas relaxadas e classificação de erros
│   ├── serve.py, explorer.py        <- servidor local e gerador do explorador estático
│   └── explorador.html              <- aplicação (HTML e JavaScript autônomos)
├── tests                            <- testes da similaridade e do explorador
└── assets
    ├── images
    └── slides
```

Os relatos do MultiCaRe são lidos da amostra em [`../project2/data/raw/`](../project2/data/raw/), a mesma usada nos projetos anteriores.

## Slides

[PDF dos slides](assets/slides/slides.pdf).

## Demonstração Executável

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Cl4nyz/Natural-Language-Processing/blob/main/project3/pipelines/notebooks/demo_projeto3.ipynb)
[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/Cl4nyz/Natural-Language-Processing/main?labpath=project3%2Fpipelines%2Fnotebooks%2Fdemo_projeto3.ipynb)

O notebook [`pipelines/notebooks/demo_projeto3.ipynb`](pipelines/notebooks/demo_projeto3.ipynb) reproduz todas as tabelas da seção [Resultados](#resultados) a partir das saídas salvas no repositório. Ele não precisa do Ollama nem de GPU. O notebook mostra:

1. as métricas exatas das três variantes e do Projeto 2 nos mesmos 11 excertos;
2. as métricas relaxadas, que aceitam sobreposição de trechos;
3. a classificação dos erros de entidade e as confusões de tipo mais frequentes;
4. os acertos por excerto;
5. o caso `PMC4630775_01`, com as relações de cada método e o grafo extraído;
6. opcionalmente, a reexecução do Projeto 2 sobre a referência.

**Aplicação.** O explorador é uma página HTML autônoma e abre direto no navegador:

- [Explorador com os 11 excertos extraídos pela melhor variante](https://raw.githack.com/Cl4nyz/Natural-Language-Processing/main/project3/data/processed/evaluate/hybrid_maccrobat/explorador.html) ([arquivo](data/processed/evaluate/hybrid_maccrobat/explorador.html));
- [Explorador com o caso anotado à mão `PMC4073451_01`](https://raw.githack.com/Cl4nyz/Natural-Language-Processing/main/project3/data/processed/demo/explorador.html) ([arquivo](data/processed/demo/explorador.html)).

Para extrair novos relatos e comparar dois casos, é preciso o servidor local com o Ollama. Na raiz do repositório:

```bash
ollama pull qwen2.5:7b
python -m pip install -r project3/src/requirements.txt
python project3/pipelines/run_p3.py serve --model qwen2.5:7b --maccrobat project3/data/external/MACCROBAT2020.zip
# abra http://127.0.0.1:8000
```

Os modos `demo`, `extract` e `evaluate`, o download do MACCROBAT e a reprodução do confronto com o Projeto 2 estão descritos em [`src/README.md`](src/README.md).

## Metodologia

O pipeline combina regras, um modelo de linguagem e uma camada de validação. O modelo é o **Qwen2.5 7B**, servido localmente pelo **Ollama** com temperatura 0 e semente fixa. Para medir a contribuição de cada técnica, o mesmo modelo e o mesmo prompt rodam em três variantes, que diferem apenas no que acompanha o texto:

| Variante           | O que o modelo recebe além do texto                                 |
| ------------------ | ------------------------------------------------------------------- |
| `direct`           | apenas os tipos de entidade e de relação permitidos                 |
| `hybrid`           | candidatos sem tipo, gerados por POS-tagging, chunking e regex       |
| `hybrid_maccrobat` | os mesmos candidatos e seis exemplos de entidades anotadas do MACCROBAT |

```
 MultiCaRe (cases.csv)                         MACCROBAT v2 (ZIP com anotações BRAT)
        │                                                   │
 [1] Janelas de até 4 sentenças,                [2c] Importador: mapeia rótulos para o esquema,
     1 de sobreposição, offsets preservados          exclui artigos do teste, 1 exemplo por tipo
        │                                                   │
        ├──────────────┬────────────────────────────────────┤
        │              │                                    │
     direct         hybrid                          hybrid_maccrobat
        │      [2b] POS-tagging NLTK,               [2b] mesmos candidatos
        │           chunking e regex de medidas          + 6 exemplos anotados
        └──────────────┴──────────────┬─────────────────────┘
                                      ▼
            [3] Qwen2.5 7B via Ollama, saída JSON restrita por esquema:
                entidades, relações, estado da afirmação e evidência literal
                                      ▼
            [4] Validação em Python: evidência existe no texto, menção dentro
                da evidência, tipos e direção compatíveis, extremos cobertos
                (o que falha vira item rejeitado, registrado no graphs.json)
                                      ▼
            [5] Deduplicação, arestas com o paciente e exportação:
                graphs.json, nodes.csv, edges.csv e explorador.html
                                      ▼
            [6] Avaliação contra a referência manual de 11 excertos
```

**Estágios:**

1. **Segmentação em janelas.** O relato é dividido em janelas de até quatro sentenças, com uma sentença de sobreposição. Todas as posições são offsets de caracteres no texto original, com fim exclusivo.
2. **Candidatos sintáticos (variantes híbridas).** O mesmo encadeamento do Projeto 2 propõe trechos: tokenização por regex, POS-tagging com o _averaged perceptron_ do NLTK e chunking com a gramática `NP: {<DT>?<JJ.*|CD|NN.*>+}`. Uma regex acrescenta medidas com unidade, como `138/94 mmHg`. A diferença para o Projeto 2 é que os candidatos chegam ao modelo **sem tipo**: a classificação por TF-IDF foi substituída pela leitura em contexto.
3. **Extração pelo modelo.** O modelo recebe o texto, os tipos permitidos e, conforme a variante, os candidatos e os exemplos. Ele pode aceitar, encurtar ou ignorar um candidato e pode extrair menções que ficaram de fora. A resposta segue um esquema JSON que o Ollama impõe na decodificação.
4. **Validação.** O código não confia no modelo. Cada evidência precisa existir literalmente e sem ambiguidade na janela. Cada menção precisa estar dentro da sua evidência. Cada relação precisa respeitar os tipos e a direção do esquema, e sua evidência precisa cobrir os dois extremos. O que falha é descartado e registrado com o motivo.
5. **Construção do grafo.** Menções são deduplicadas por posição e tipo. Se a mesma menção aparece com estados diferentes, vale o primeiro e o conflito é registrado. Cada entidade ganha uma aresta com o paciente conforme o tipo, e o resultado é exportado em JSON, CSV e HTML.

O caso `PMC4630775_01` acompanha todas as etapas no [passo a passo do pipeline](passo-a-passo-maccrobat.md).

O pedido ao modelo e a validação estão em poucas linhas de [`src/extraction.py`](src/extraction.py):

```python
data = {"allowed_entity_types": TYPES, "allowed_relation_types": EDGES, "text": text}
if hints is not None:
    data["untyped_candidates"] = hints        # variantes híbridas
if examples:
    data["annotated_examples"] = examples     # variante com MACCROBAT
result = ollama(base, "/api/chat", {"model": model, "format": SCHEMA, "options": OPTIONS, ...})
```

```python
location = exact_span(text, evidence, offset)            # a evidência existe na janela?
span = exact_span(evidence, label, location[0])          # a menção está dentro da evidência?
if EDGES.get(kind) != (source["type"], target["type"]):  # tipos e direção compatíveis?
    raise ValueError("Incompatible types, direction, or status")
```

**Protocolo de avaliação.** Os casos foram separados por artigo: sete casos de desenvolvimento ([`split.json`](data/interim/split.json)) e 11 excertos de teste de artigos distintos ([`reference.json`](data/interim/reference.json)). O caso discutido no Projeto 2 ficou no desenvolvimento. A referência de teste foi anotada à mão segundo o [guia de anotação](data/interim/README.md) e tem 52 entidades e 14 relações. Modelo, digest, parâmetros, prompt e exemplos foram fixados antes do teste e estão em [`run.json`](data/processed/evaluate/run.json).

- **Métrica exata (oficial):** uma entidade é correta quando os offsets e o tipo coincidem com a referência. Uma relação é correta quando os dois extremos, o tipo e a direção coincidem. As arestas com o paciente ficam fora. Calculamos precisão, revocação e F1 micro.
- **Métrica relaxada (diagnóstico):** aceita trechos que se sobrepõem, mantendo o tipo. Ela mede quanto do erro vem apenas do limite do trecho, como `the thumb` no lugar de `thumb`.
- **Estado da afirmação:** entre os acertos, mede-se se `confirmed`, `negated` ou `uncertain` coincide com a referência.

### Confronto com Trabalho Anterior

A tabela resume como cada etapa evoluiu ao longo dos três projetos:

| Etapa                    | Projeto 1                           | Projeto 2                                    | Projeto 3                                                      |
| ------------------------ | ----------------------------------- | -------------------------------------------- | -------------------------------------------------------------- |
| Delimitação das menções  | chunking sintático e dicionário     | chunking sintático                           | modelo de linguagem, com candidatos do chunking como sugestão  |
| Tipo da entidade         | busca exata em dicionário           | TF-IDF de 1-2-gramas e vizinho mais próximo  | modelo de linguagem lendo o contexto                           |
| Relações                 | gatilhos verbais e preposicionais   | os mesmos gatilhos                           | modelo de linguagem, validado por regras de tipo e direção     |
| Negação e incerteza      | gatilhos de negação (abordagem 3)   | não tratadas                                 | estado de cada menção e relação, com evidência                 |
| Evidência textual        | não registrada                      | não registrada                               | trecho literal e offsets em cada nó e aresta                   |
| Avaliação                | qualitativa                         | contagem de nós e inspeção manual de um caso | referência manual, métricas exatas e relaxadas                 |

Para que o confronto fosse quantitativo, o pipeline do Projeto 2 foi rodado **sem alterações** nos mesmos 11 excertos e pontuado com o mesmo avaliador ([`pipelines/p2_baseline.py`](pipelines/p2_baseline.py)). Como o Projeto 2 não guarda posições, cada rótulo foi localizado no excerto pela primeira ocorrência. Os dois projetos usam os mesmos tipos de entidade e os mesmos nomes de relação, então a comparação é direta.

| Método (11 excertos)          | Precisão ent. | Revocação ent. | F1 ent. | Relações certas | F1 rel. | Estado correto |
| ----------------------------- | ------------: | -------------: | ------: | --------------: | ------: | -------------: |
| Projeto 2                     |         55,0% |          21,2% |   30,6% |         0 de 14 |    0,0% |          36,4% |
| Projeto 3, híbrido + MACCROBAT |         63,3% |          59,6% |   61,4% |         3 de 14 |   30,0% |          96,8% |

**Principais conclusões do confronto:**

- **Cobertura:** a revocação de entidades quase triplicou. O Projeto 2 perde tudo o que não se parece com os 274 termos do vocabulário. Em `PMC4630775_01`, ele encontrou só _frank ischemia_ e não reconheceu nenhuma das cinco regiões anatômicas.
- **Relações:** o Projeto 2 não produziu nenhuma relação entre entidades nos excertos. Suas regras dependem de um exame anterior no contexto e de gatilhos como _revealed_, o que raramente ocorre em uma sentença isolada. O Projeto 3 lê a relação no texto, como em _frank ischemia to the thumb_.
- **Negação:** é a diferença mais importante para uma aplicação em saúde. Em `PMC11783470_01` (_"She denied dysphagia, odynophagia, ..."_), o Projeto 2 acertou 7 dos 10 sintomas, mas todos como presentes. O grafo dele afirma que a paciente tem disfagia. As três variantes do Projeto 3 marcaram como negados todos os sintomas que extraíram.
- **O que se manteve:** a precisão de entidades do Projeto 2 é razoável, porque ele extrai pouco. Os candidatos sintáticos do Projeto 2 continuam no pipeline, mas agora como sugestão sem tipo.

## Trabalhos Estudados

- **Agrawal et al. (2022)** mostram que LLMs grandes funcionam como extratores _few-shot_ de informação clínica, inclusive em identificação de trechos e extração de relações. Esse resultado motivou usar o modelo em vez de treinar um classificador e dar a ele poucos exemplos no prompt.
- **Brown et al. (2020)** definem o aprendizado em contexto (_in-context learning_): o modelo segue exemplos do prompt sem atualizar pesos. É o mecanismo da variante com MACCROBAT.
- **Hu et al. (2024)** estudam engenharia de prompt para reconhecimento de entidades clínicas com GPT-3.5 e GPT-4. Incluir definições do guia de anotação e exemplos anotados no prompt melhorou o desempenho. Os autores também reportam métricas estritas e relaxadas, o que inspirou a nossa métrica relaxada.
- **Wadhwa, Amir & Wallace (2023)** revisitam a extração de relações com LLMs e mostram que a correspondência exata subestima saídas generativas que estão corretas, motivo pelo qual usam avaliação humana. Observamos o mesmo efeito: relações certas no conteúdo zeradas por um artigo a mais no trecho.
- **Chapman et al. (2001)** propõem o NegEx, algoritmo de expressões regulares para detectar achados negados em textos clínicos. A abordagem 3 do Projeto 1 seguia essa linha. No Projeto 3, o estado é decidido pelo modelo e precisa vir acompanhado de evidência.
- **Caufield et al. (2019)** descrevem o sistema de tipos ACROBAT e o corpus MACCROBAT2018, com 200 relatos de caso anotados com entidades, eventos e relações. É a fonte complementar deste projeto.
- **Pan et al. (2024)** organizam a integração entre LLMs e grafos de conhecimento. O Projeto 3 se encaixa na categoria de grafos aumentados por LLMs, em que o modelo atua na construção do grafo.
- **Ji et al. (2022):** _survey_ de grafos de conhecimento que orientou o modelo de nós e arestas desde o Projeto 1.
- **Qwen Team (2024):** relatório técnico da família Qwen2.5, de onde vem o modelo de 7B parâmetros usado.

## Fonte de Dados Adicionais

**MACCROBAT, versão 2** ([Figshare](https://figshare.com/articles/dataset/MACCROBAT2018/9764942), licença CC BY 4.0). O corpus reúne 200 relatos de caso clínico em inglês anotados à mão no formato BRAT, com entidades, eventos e relações (Caufield et al., 2019). O arquivo usado é o ZIP oficial `MACCROBAT2020.zip`, cujo SHA-256 está registrado em [`run.json`](data/processed/evaluate/run.json).

**Papel no projeto.** O MACCROBAT serve de **fonte de exemplos anotados para o prompt**, que é o papel 3 previsto no enunciado. Não há ajuste fino. O importador ([`src/maccrobat.py`](src/maccrobat.py)) lê as anotações, aceita apenas menções contínuas conferidas no texto e escolhe no máximo um exemplo por tipo do nosso esquema. Cada exemplo leva a sentença de origem, o trecho e o tipo.

| Rótulo do MACCROBAT                         | Tipo no Projeto 3 |
| ------------------------------------------- | ----------------- |
| `Diagnostic_procedure`                      | `Exam`            |
| `Biological_structure`                      | `Anatomy`         |
| `Disease_disorder`                          | `Diagnosis`       |
| `Medication`, `Therapeutic_procedure`       | `Treatment`       |
| `Lab_value`                                 | `ExamResult`      |
| `Outcome`                                   | `Outcome`         |
| `Sign_symptom`                              | sem correspondência: mistura sinais (`Finding`) e queixas (`Symptom`) |

Os seis exemplos usados vêm dos artigos de PMID 15939911 e 16778410, por exemplo _tricuspid_ como `Anatomy` e _physical examination_ como `Exam`. A lista completa está em `run.json`.

**Separação do teste.** Para evitar contaminação, o importador exclui documentos com o mesmo PMID de algum artigo de teste. Também descarta documentos que compartilham mais de 35% das sequências de oito palavras com os textos de teste. O protocolo completo está em [`data/interim/README.md`](data/interim/README.md).

## Modelo Lógico

O grafo de propriedades é centrado no paciente, como nos projetos anteriores. As relações entre menções carregam o raciocínio clínico do caso.

![Modelo lógico do grafo clínico](assets/images/modelo-logico.png)

```mermaid
flowchart LR
    Patient["Patient"] -->|PRESENTS_WITH| Symptom["Symptom"]
    Patient -->|UNDERWENT_EXAM| Exam["Exam"]
    Patient -->|HAS_FINDING| Finding["Finding"]
    Patient -->|RELATED_ANATOMY| Anatomy["Anatomy"]
    Patient -->|DIAGNOSED_WITH| Diagnosis["Diagnosis"]
    Patient -->|TREATED_WITH| Treatment["Treatment"]
    Patient -->|HAS_OUTCOME| Outcome["Outcome"]
    Exam -->|REVEALS| Finding
    Exam -->|HAS_RESULT| ExamResult["ExamResult"]
    Finding -->|LOCATED_AT| Anatomy
    Finding -->|SUGGESTS| Diagnosis
    Treatment -->|TARGETS| Finding
```

A novidade em relação ao Projeto 2 está nas propriedades. Cada nó e cada aresta guardam o estado da afirmação e a evidência literal, com posição no texto. Assim, qualquer afirmação do grafo pode ser conferida no relato original.

| Tabela  | Colunas                                                                                                      |
| ------- | ------------------------------------------------------------------------------------------------------------ |
| Nós     | `case_id`, `article_id`, `id`, `type`, `label`, `span`, `status`, `evidence`, `evidence_span`                 |
| Arestas | `case_id`, `article_id`, `source`, `target`, `type`, `status`, `evidence`, `evidence_span`                    |

- `span` e `evidence_span` são offsets `[início, fim)` no texto do caso.
- `status` vale `confirmed`, `negated` ou `uncertain`.
- `ExamResult` não tem aresta direta com o paciente e só se liga ao grafo por `HAS_RESULT`.

## Análises que podem ser realizadas

1. **Cadeias diagnósticas com evidência:** caminhos `Exam → REVEALS → Finding → SUGGESTS → Diagnosis` reconstroem como um diagnóstico foi alcançado, e cada passo pode ser conferido no trecho original.
2. **Busca de casos por achado e localização:** consultas como "achados `LOCATED_AT` _thumb_" recuperam casos com quadros parecidos. É a base da busca entre casos do explorador.
3. **Achados pertinentes negativos:** filtrar `status = negated` mostra o que foi investigado e descartado, como os dez sintomas negados em `PMC11783470_01`. Essa informação desaparecia nos projetos anteriores.
4. **Similaridade entre pacientes:** o índice de Jaccard sobre nós com mesmo tipo, rótulo e estado aproxima casos semelhantes. Ele já está implementado na comparação de dois casos.
5. **Auditoria do extrator:** os itens rejeitados e os erros exportados por variante permitem estudar onde o modelo falha, como tipo trocado, limite do trecho ou relação incompatível.
6. **Perfil de tratamento por achado:** agregar `Treatment → TARGETS → Finding` em vários casos mostra quais intervenções acompanham cada achado.

## Ferramentas

- **Python 3.11+:** pipeline, validação e avaliação. O núcleo usa só a biblioteca padrão.
- **Ollama:** servidor local do modelo, com saída estruturada por esquema JSON (`format`) e parâmetros fixos (`temperature: 0`, `seed: 896`, `num_ctx: 8192`).
- **Qwen2.5 7B Instruct (`qwen2.5:7b`):** modelo de linguagem aberto. Roda em uma máquina comum e mantém os relatos fora de serviços externos.
- **NLTK:** POS-tagging e chunking dos candidatos nas variantes híbridas, como no Projeto 2.
- **HTML e JavaScript sem dependências:** explorador interativo, gerado a partir do `graphs.json` e servido por `http.server`.
- **pandas, NetworkX e Matplotlib:** tabelas e figuras do notebook de demonstração.
- **scikit-learn:** usado apenas para reexecutar o Projeto 2 no confronto.

## Resultados

Todas as tabelas desta seção são reproduzidas pelo [notebook de demonstração](pipelines/notebooks/demo_projeto3.ipynb). A execução usou o Qwen2.5 7B nas três variantes, sobre os 11 excertos de teste, com 52 entidades e 14 relações na referência. O relatório bruto está em [`report.json`](data/processed/evaluate/report.json).

**Métricas exatas.**

| Variante            | Precisão ent. | Revocação ent. | F1 ent. | Relações certas | Relações aceitas | F1 rel. | Estado correto | Itens rejeitados |
| ------------------- | ------------: | -------------: | ------: | --------------: | ---------------: | ------: | -------------: | ---------------: |
| Direto              |         45,0% |          34,6% |   39,1% |         0 de 14 |                7 |    0,0% |         100,0% |               22 |
| Híbrido             |         39,7% |          44,2% |   41,8% |         0 de 14 |                8 |    0,0% |         100,0% |               18 |
| Híbrido + MACCROBAT |         63,3% |          59,6% |   61,4% |         3 de 14 |                6 |   30,0% |          96,8% |               15 |

**Métricas relaxadas** (mesmo tipo, trechos sobrepostos):

| Variante            | Precisão ent. | Revocação ent. | F1 ent. | Relações certas | Precisão rel. | F1 rel. |
| ------------------- | ------------: | -------------: | ------: | --------------: | ------------: | ------: |
| Projeto 2           |         75,0% |          28,8% |   41,7% |         0 de 14 |             — |    0,0% |
| Direto              |         70,0% |          53,8% |   60,9% |         3 de 14 |         42,9% |   28,6% |
| Híbrido             |         62,1% |          69,2% |   65,5% |         6 de 14 |         75,0% |   54,5% |
| Híbrido + MACCROBAT |         77,6% |          73,1% |   75,2% |         5 de 14 |         83,3% |   50,0% |

**Erros de entidade na avaliação exata.** Um falso positivo é erro de _limite_ quando se sobrepõe a uma menção da referência, de _tipo_ quando tem o mesmo trecho com outro tipo, e _espúrio_ quando não corresponde a nada. Menções da referência que sobram são _omissões_.

| Variante            | Limite | Tipo trocado | Espúria | Omissão |
| ------------------- | -----: | -----------: | ------: | ------: |
| Projeto 2           |      8 |            1 |       0 |      33 |
| Direto              |     14 |            3 |       5 |      10 |
| Híbrido             |     17 |            6 |      12 |       3 |
| Híbrido + MACCROBAT |     10 |            5 |       3 |       6 |

**Acertos de entidade por excerto** (certas / referência, + falsos positivos):

| Excerto          | Projeto 2 | Direto  | Híbrido | Híbrido + MACCROBAT |
| ---------------- | --------- | ------- | ------- | ------------------- |
| PMC11259348_01   | 1/6 +0    | 0/6 +0  | 3/6 +2  | 4/6 +1              |
| PMC4630775_01    | 1/8 +0    | 2/8 +3  | 1/8 +5  | 5/8 +1              |
| PMC9532611_01    | 1/5 +0    | 0/5 +3  | 2/5 +6  | 4/5 +1              |
| PMC5875137_01    | 0/5 +2    | 2/5 +3  | 2/5 +4  | 1/5 +2              |
| PMC11783470_01   | 7/10 +1   | 10/10 +0| 9/10 +0 | 10/10 +0            |
| PMC7102447_01    | 1/5 +0    | 2/5 +5  | 2/5 +5  | 3/5 +3              |
| PMC3917415_01    | 0/2 +0    | 0/2 +3  | 0/2 +3  | 0/2 +2              |
| PMC2817501_01    | 0/5 +2    | 1/5 +2  | 2/5 +2  | 1/5 +3              |
| PMC3437073_01    | 0/3 +2    | 0/3 +1  | 1/3 +5  | 2/3 +2              |
| PMC11722600_01   | 0/2 +1    | 1/2 +1  | 1/2 +1  | 1/2 +1              |
| PMC5833205_01    | 0/1 +1    | 0/1 +1  | 0/1 +2  | 0/1 +2              |

**Discussão.**

- **Os exemplos do MACCROBAT ensinaram sobretudo a delimitar.** O F1 exato de entidades subiu de 41,8% para 61,4%. A maior parte do ganho veio da precisão, e os erros de limite caíram de 17 para 10. Os exemplos mostram menções mínimas, sem artigo, e o modelo passou a devolver `thumb` em vez de `the thumb`.
- **Os candidatos sintáticos aumentam a cobertura e trazem ruído.** Do modo direto para o híbrido, a revocação subiu de 34,6% para 44,2% e as omissões caíram de 10 para 3. A precisão, porém, caiu, porque o modelo aceitou candidatos com artigo e trechos longos demais, como _a leathery appearance of the skin_. Sem exemplos, os candidatos viram um atalho.
- **A métrica exata subestima as relações.** Na avaliação exata, só a variante com MACCROBAT acertou relações, e as três vieram do caso `PMC4630775_01`. Na avaliação relaxada, o híbrido acerta 6 de 14 relações com 75% de precisão, e o MACCROBAT acerta 5 com 83%. Ou seja, o híbrido já entendia as relações, mas errava o limite de um dos extremos.
- **A validação rejeita mais relações do que aceita.** Somando aceitas e rejeitadas, o modelo propôs entre 21 e 26 relações por variante e menos de um terço passou pela checagem. Quase todas as rejeições são relações com tipos incompatíveis. Por exemplo, `HAS_RESULT` ligando _daily prednisolone dose_ a _50mg/day_, duas menções que o modelo tipou como `ExamResult`, quando a relação exige um `Exam` na origem. Houve até `LOCATED_AT` de uma menção para ela mesma. Um erro de tipo na entidade derruba as relações que dependem dela.
- **Sintoma e achado se confundem.** A confusão de tipo mais frequente nas três variantes é entre `Symptom` e `Finding`, com 14 ocorrências somadas. Exemplos são _desquamation_ e _left hemiparesis_ tipados como sintoma. A fronteira entre queixa relatada e sinal observado é sutil, e o MACCROBAT não ajuda aqui, porque seu rótulo `Sign_symptom` junta as duas coisas.
- **O esquema não tem lugar para doses.** A segunda confusão mais comum é `Treatment` tipado como `ExamResult`, como _daily prednisolone dose_. O esquema herdado dos projetos anteriores não tem tipo para dose nem relação entre tratamento e dose, então o modelo usa o tipo mais próximo.
- **Negação foi estável, com uma falha grave.** O estado da afirmação ficou correto em 96,8% a 100% dos acertos. No excerto com dez sintomas negados, as três variantes marcaram como negado tudo o que extraíram. Na frase _"She had no fever or genitourinary symptoms"_, porém, a variante com MACCROBAT marcou as duas menções como confirmadas, enquanto as outras duas acertaram. Um erro desses inverte o sentido clínico. Por isso o explorador mostra a evidência ao lado de cada estado.

O grafo do caso `PMC4630775_01` mostra esses efeitos lado a lado. O modelo recuperou as relações de _frank ischemia_ e _leathery appearance_, mas omitiu _palm_ e _skin_ e tipou _desquamation_ como sintoma. Por isso a relação _desquamation → LOCATED_AT → palm_ não aparece.

![Grafo da referência e da variante híbrido + MACCROBAT para PMC4630775_01](assets/images/grafo-pmc4630775.png)

**Limitações.** A amostra é pequena: 11 excertos curtos, a maioria com uma única sentença, 52 entidades e 14 relações. Cinco das 14 relações estão em um só excerto. A referência tem um único conjunto de anotações, sem medida de concordância entre anotadores. Houve uma execução de um único modelo de 7B parâmetros. Como os excertos são curtos, o uso de várias janelas por relato não foi avaliado. As diferenças entre variantes são indicativas e não têm teste de significância.

### Aplicação

A aplicação é um **explorador de casos clínicos** voltado ao ensino e à consulta de relatos. Ela lê a exportação do grafo e sempre leva o usuário de volta ao trecho original. A mesma página funciona de dois modos. No modo estático, abre um `explorador.html` gerado pelo pipeline. No modo servidor, extrai relatos novos com o modelo local.

**1. Explorar um caso.** O grafo mostra o paciente, as menções coloridas por tipo e as relações. Filtros restringem por tipo de entidade ou por texto da menção. Ao selecionar um nó ou uma aresta, o painel lateral mostra o tipo, o estado e a frase que sustenta a afirmação. No caso de demonstração `PMC4073451_01`, a busca por _slight swelling_ leva ao exame que revelou o achado. Selecionar _intraoral examination_ mostra uma relação negada, porque o exame não revelou alterações na mucosa oral.

![Explorador exibindo a evidência de uma relação negada](assets/images/explorador.png)

**2. Buscar entre casos.** O formulário "Buscar entre os casos" aceita termos para cada tipo de entidade. Quando o usuário informa um achado e uma localização anatômica, a busca só retorna casos em que o grafo liga os dois por `LOCATED_AT`, e não casos que apenas mencionam as duas palavras. Para a pergunta "quais casos relatam isquemia no polegar?", o explorador encontra `PMC4630775_01` e mostra a relação, o estado e a evidência _frank ischemia to the thumb_. Clicar no resultado abre o grafo do caso. Quando nenhum caso tem a relação, a lista fica vazia, e isso indica que o grafo não sustenta a consulta.

![Busca entre casos por achado e localização anatômica](assets/images/busca-entre-casos.png)

**3. Comparar dois casos.** No modo servidor, a opção **Compare two cases** abre um segundo painel para outro relato. Os dois textos são extraídos nas variantes marcadas e os grafos aparecem empilhados. A barra mostra a similaridade de Jaccard entre os nós com mesmo tipo, rótulo normalizado e estado, sem contar o paciente. A opção **Highlight common nodes** destaca o que os casos têm em comum. A página avisa que a medida é descritiva, não é recomendação de tratamento e exige revisão clínica.

**4. Extrair um relato novo.** No modo servidor, o usuário cola um relato, escolhe as variantes e acompanha o progresso janela a janela, com estimativa do tempo restante. O resultado de cada variante pode ser alternado no seletor `Mode`. Por padrão, o servidor escuta só em `127.0.0.1` e não grava os textos enviados.

## Como Modelos de Linguagem foram Usados

**No pipeline de extração**, o Qwen2.5 7B é o componente central. Ele:

- decide quais trechos são menções clínicas, aceitando, encurtando ou ignorando os candidatos sintáticos e acrescentando menções ausentes;
- atribui o tipo de cada menção a partir do contexto;
- classifica o estado de cada afirmação como confirmado, negado ou incerto;
- propõe relações dirigidas entre menções e cita a evidência literal de cada uma.

O modelo é usado apenas por _prompting_: não houve ajuste fino. Na variante com MACCROBAT, os exemplos anotados entram no prompt como aprendizado em contexto. A saída é restrita por um esquema JSON, e tudo o que o modelo afirma passa pela validação em Python antes de entrar no grafo. As três variantes isolam a contribuição dos candidatos sintáticos e a dos exemplos anotados.

**No desenvolvimento**, assistentes de programação baseados em modelos de linguagem apoiaram a escrita do código, a análise dos resultados e a redação deste relatório, do passo a passo e dos slides. A referência de avaliação foi anotada pela equipe, e os números aqui reportados vêm das execuções registradas no repositório.

## Referências Bibliográficas

- Nievas Offidani, M., Roffet, F., González Galtier, M. C., Massiris, M., & Delrieux, C. (2025). An Open-Source Clinical Case Dataset for Medical Image Classification and Multimodal AI Applications. _Data_, 10(8), 123. https://doi.org/10.3390/DATA10080123
- Caufield, J. H., Zhou, Y., Bai, Y., Liem, D. A., Garlid, A. O., Chang, K.-W., Sun, Y., Ping, P., & Wang, W. (2019). A Comprehensive Typing System for Information Extraction from Clinical Narratives. _medRxiv_ 19009118. https://doi.org/10.1101/19009118
- Caufield, J. H. (2020). _MACCROBAT_, versão 2. Figshare. https://doi.org/10.6084/m9.figshare.9764942
- Agrawal, M., Hegselmann, S., Lang, H., Kim, Y., & Sontag, D. (2022). Large language models are few-shot clinical information extractors. In _Proceedings of EMNLP 2022_ (pp. 1998–2022). https://doi.org/10.18653/v1/2022.emnlp-main.130
- Brown, T. B., et al. (2020). Language Models are Few-Shot Learners. In _Advances in Neural Information Processing Systems 33_. https://arxiv.org/abs/2005.14165
- Hu, Y., et al. (2024). Improving large language models for clinical named entity recognition via prompt engineering. _Journal of the American Medical Informatics Association_, 31(9), 1812–1820. https://doi.org/10.1093/jamia/ocad259
- Wadhwa, S., Amir, S., & Wallace, B. (2023). Revisiting Relation Extraction in the era of Large Language Models. In _Proceedings of ACL 2023_ (pp. 15566–15589). https://doi.org/10.18653/v1/2023.acl-long.868
- Chapman, W. W., Bridewell, W., Hanbury, P., Cooper, G. F., & Buchanan, B. G. (2001). A simple algorithm for identifying negated findings and diseases in discharge summaries. _Journal of Biomedical Informatics_, 34(5), 301–310. https://doi.org/10.1006/jbin.2001.1029
- Pan, S., Luo, L., Wang, Y., Chen, C., Wang, J., & Wu, X. (2024). Unifying Large Language Models and Knowledge Graphs: A Roadmap. _IEEE Transactions on Knowledge and Data Engineering_, 36(7), 3580–3599. https://doi.org/10.1109/TKDE.2024.3352100
- Ji, S., Pan, S., Cambria, E., Marttinen, P., & Yu, P. S. (2022). A Survey on Knowledge Graphs: Representation, Acquisition, and Applications. _IEEE Transactions on Neural Networks and Learning Systems_, 33(2), 494–514. https://doi.org/10.1109/TNNLS.2021.3070843
- Qwen Team (2024). Qwen2.5 Technical Report. _arXiv_ 2412.15115. https://arxiv.org/abs/2412.15115
- Bird, S., Klein, E., & Loper, E. (2009). _Natural Language Processing with Python_. O'Reilly. https://www.nltk.org/book/
- Ollama. Documentação da API de chat e de saídas estruturadas. https://docs.ollama.com/api/chat

# Protocolo inicial de avaliação

`split.json` lista sete casos de desenvolvimento. `reference.json` contém 11 excertos reservados de artigos distintos. As variantes recebem somente o excerto em avaliação. Os offsets do grafo são relativos a esse excerto e `original_start` permite recuperá-los no relato completo. O conjunto pequeno mede desempenho local em trechos curtos. Antes da entrega final, a equipe deve revisar a referência de forma independente e registrar as divergências resolvidas.

## Anotação

Marque a menor expressão clínica completa sustentada pelo excerto. Use `Symptom` para queixas relatadas, `Finding` para sinais observados, `Diagnosis` para transtornos diagnosticados ou explicitamente discutidos e `ExamResult` para valores ou interpretações de testes. Use `Exam`, `Anatomy`, `Treatment` e `Outcome` para exames, estruturas anatômicas, intervenções e desfechos. Atribua `confirmed`, `negated` ou `uncertain` conforme o texto. Marque relações explícitas entre menções numeradas a partir de 1. Os tipos e as direções válidos estão em [extraction.py](../../src/extraction.py).

O avaliador calcula precisão, revocação e F1 micro para entidades por offset exato e tipo, e para relações pelos dois extremos, direção e tipo. Arestas de agrupamento do paciente ficam fora desse cálculo. Entre itens correspondentes, o relatório mede estado e sobreposição com o trecho de referência. Como a referência usa o excerto todo como evidência inicial, a sobreposição mede localização e tem pouca capacidade de distinguir qualidade semântica. Inspecione os trechos e os erros exportados antes de concluir se uma relação é sustentada.

## MACCROBAT

O importador extrai no máximo um exemplo por tipo do P3, registrando o PMID, identificador da anotação e rótulo original. Só usa menções contínuas verificadas no texto. O mapeamento usa `Diagnostic_procedure → Exam`, `Biological_structure → Anatomy`, `Disease_disorder → Diagnosis`, `Medication` e `Therapeutic_procedure → Treatment`, `Outcome → Outcome` e `Lab_value → ExamResult`. `Sign_symptom` fica de fora porque reúne sinais e sintomas. Outros rótulos sem correspondência e as relações da fonte também ficam de fora do prompt.

A exclusão por PMID usa a tabela de metadados do MultiCaRe. O filtro adicional compara sequências de oito palavras com os textos integrais dos casos reservados e descarta documentos acima de 35% de sobreposição em relação ao menor conjunto de sequências. O ZIP oficial v2 é publicado sob CC BY 4.0. [MACCROBAT no Figshare](https://figshare.com/articles/dataset/MACCROBAT2018/9764942)

# Como executar o Projeto 3

Execute os comandos a partir da raiz do repositório. A demonstração estática usa a biblioteca padrão do Python 3.11 ou superior.

```powershell
python project3/pipelines/run_p3.py demo
```

Para comparar dois casos, inicie o Ollama com o modelo instalado e execute o servidor local. A página abre na visualização original de um grafo; use **Compare two cases** para abrir a metade inferior e inserir o segundo texto. Os dois casos são processados juntos nos modos marcados na barra superior, e os grafos aparecem empilhados verticalmente. Um seletor compartilhado alterna o modo nos dois grafos. A similaridade Jaccard é mostrada no split screen por modo, comparando nós distintos com o mesmo tipo, rótulo normalizado e estado; o nó `Patient` é excluído. A opção **Highlight common nodes** destaca as entidades que correspondem. Arraste o grafo para movê-lo, use a roda do mouse ou `+`/`−` para zoom e **Center graph** para centralizar. **Filters** filtra entidades e menções; **Entities** abre relações e evidências. A medida é descritiva, não uma recomendação de tratamento, e exige revisão clínica.

O caso inicial pré-processado é `PMC4073451_01`. Para substituí-lo, edite o ID, trecho e anotações em [`data/interim/demo.json`](../data/interim/demo.json); o texto correspondente deve existir em `project2/data/raw/cases.csv`. Execute `python project3/pipelines/run_p3.py demo` para recriar `data/processed/demo/graphs.json` e a demonstração HTML. O servidor usa esse mesmo `graphs.json` ao abrir a página; não altere os arquivos gerados diretamente.

O modo `direct` dispensa candidatos sintáticos, `hybrid` usa NLTK e `hybrid_maccrobat` também usa exemplos do MACCROBAT. Para disponibilizar as três opções, informe o ZIP do MACCROBAT ao iniciar o servidor. A página abre em `http://127.0.0.1:8000`.

```powershell
python project3/pipelines/run_p3.py serve --model qwen2.5:7b --maccrobat project3/data/external/MACCROBAT2020.zip
```

O serviço fica ligado até `Ctrl+C`. Ele escuta apenas em `127.0.0.1` por padrão e aceita relatos de até 100 kB. Para alterar a porta, use `--port 8001`. O servidor não grava os textos submetidos; o resultado permanece na página aberta. Em cada execução, o código valida a localização literal das evidências e registra itens rejeitados. A extração semântica depende do modelo e deve ser revisada.

O ZIP é necessário para iniciar o servidor com `hybrid_maccrobat` habilitado; os exemplos são carregados uma vez na inicialização. A flag `--variant` continua disponível para o modo de extração em lote `extract`, mas não deve ser passada ao modo `serve`.

Para extração, instale o [Ollama](https://ollama.com/) e mantenha-o aberto. Escolha uma tag de modelo que aceite saída estruturada. Use a mesma tag e o mesmo digest nas três variantes. O exemplo usa `qwen2.5:7b`.

```powershell
ollama pull qwen2.5:7b
python -m pip install -r project3/src/requirements.txt
python -m nltk.downloader averaged_perceptron_tagger_eng
python project3/pipelines/run_p3.py extract --model qwen2.5:7b --variant hybrid --case-id PMC4073451_01
```

O modo `extract` aceita IDs de desenvolvimento. Para executar no caso da demonstração, use `--case-id PMC4073451_01`. Para executar todos os casos de desenvolvimento, omita `--case-id`. Se usar outro servidor Ollama, passe `--endpoint`.

Baixe o ZIP oficial da versão 2 e salve-o como `project3/data/external/MACCROBAT2020.zip`. [MACCROBAT no Figshare](https://figshare.com/articles/dataset/MACCROBAT2018/9764942)

```powershell
python project3/pipelines/run_p3.py evaluate --model qwen2.5:7b --maccrobat project3/data/external/MACCROBAT2020.zip
```

O comando grava `run.json`, `report.json` e uma pasta por variante em `project3/data/processed/evaluate/`. Cada pasta contém `graphs.json`, `nodes.csv`, `edges.csv` e `explorador.html`. Use `--out` para guardar execuções em diretórios distintos. `graphs.json` inclui itens rejeitados e falhas por janela. Falhas de chamada retornam código diferente de zero depois de exportar o diagnóstico. Resultados parciais devem ser identificados como tais.

O pipeline lê os CSVs locais do MultiCaRe usados no projeto anterior. `--cases` e `--metadata` permitem usar cópias equivalentes contendo os IDs do protocolo.

## Notebook de demonstração

O notebook [`pipelines/notebooks/demo_projeto3.ipynb`](../pipelines/notebooks/demo_projeto3.ipynb) reproduz as tabelas e a figura do relatório a partir das saídas salvas. Ele não precisa do Ollama. Fora do Colab, instale as dependências e abra o notebook a partir da raiz do repositório.

```bash
python -m pip install pandas matplotlib networkx jupyter
jupyter notebook project3/pipelines/notebooks/demo_projeto3.ipynb
```

As métricas relaxadas e a classificação de erros usadas no notebook estão em [`analysis.py`](analysis.py).

## Confronto com o Projeto 2

O script abaixo importa o pipeline do Projeto 2 sem alterá-lo, roda-o nos 11 excertos de `reference.json` e pontua o resultado com o mesmo avaliador do `evaluate`. Como o Projeto 2 não guarda posições, cada rótulo é localizado no excerto pela primeira ocorrência. As saídas vão para `project3/data/processed/baseline_p2/`.

```bash
python -m pip install nltk scikit-learn pandas networkx tabulate
python project3/pipelines/p2_baseline.py
```

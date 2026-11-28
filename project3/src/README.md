# Como executar o Projeto 3

Execute os comandos a partir da raiz do repositório. A demonstração estática usa a biblioteca padrão do Python 3.11 ou superior.

```powershell
python project3/pipelines/run_p3.py demo
```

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

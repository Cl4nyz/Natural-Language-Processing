# Planejamento do Projeto 3

## O que o Projeto 3 pede

Desenvolver e avaliar um pipeline que extraia um grafo de conhecimento clínico dos textos do MultiCaRe, combinando um modelo de linguagem com outras técnicas. Usar pelo menos uma fonte complementar com papel explícito e construir uma aplicação prática em saúde que consulte ou explore o grafo produzido.

O relatório deve seguir o template no `README.md` de `project3`, ficar no GitHub com participação de todos os integrantes e incluir links para a demonstração executável, a aplicação e o PDF dos slides. Os slides devem mostrar o endereço do repositório. O uso do MultiCaRe completo é opcional. Visualização, experimentos adicionais e investigação de soluções da literatura são diferenciais. [Enunciado](instrucoesP3.md) · [Template da entrega](TemplateEntregaP3.md)

## Contexto dos projetos anteriores

O P1 extraiu entidades e relações com regras e vocabulário médico. O P2 introduziu TF-IDF na classificação de entidades e manteve regras para as relações. O P3 parte desse esquema de grafo e usa o modelo de linguagem para interpretar entidades e relações no contexto de cada caso. [Relatório do P1](../README.md) · [Relatório do P2](../project2/README.md)

## Proposta técnica

**Pergunta de pesquisa.** A combinação de um modelo de linguagem com as regras do P2 melhora a extração de entidades e relações sustentadas pelo texto? Quanto do resultado vem do modelo e quanto vem das regras?

1. **Entrada.** Começar com os relatos em [cases.csv](../project2/data/raw/cases.csv). Padronizar a leitura e registrar o identificador do caso e do artigo, o texto e a posição dos trechos no original.
2. **Extração híbrida.** Usar o POS-tagging, o chunking e as regex do P2 para propor entidades, medidas e resultados de exames. Fornecer ao modelo o trecho e os candidatos para confirmar tipos, propor menções que ficaram de fora e identificar relações. Exigir saída estruturada com identificadores, tipos, direção das relações, evidências textuais e estado da afirmação, como confirmado, negado ou incerto. Começar por sentenças e incluir a vizinhança quando a relação depender de mais contexto.
3. **Construção do grafo.** Validar a estrutura da saída, conferir se a evidência ocorre no caso e aplicar regras de compatibilidade entre tipos e arestas. Registrar rejeições e deduplicar menções com critério explícito. Reaproveitar o esquema do P2, centrado no paciente, e priorizar trajetórias como `Exam → REVEALS → Finding → SUGGESTS → Diagnosis`. Associar cada nó clínico e aresta ao caso e à evidência. Manter negação e incerteza como atributos e exibi-las na aplicação. Exportar tabelas de nós e arestas e gerar a imagem do modelo lógico.
4. **Fonte complementar.** Usar as anotações manuais do MACCROBAT, versão 2, para construir exemplos de desenvolvimento e orientar a identificação de entidades. Documentar quais rótulos correspondem ao esquema do P3 e o que fica sem correspondência. Registrar versão, licença e exemplos usados. Antes de usar os exemplos, verificar sobreposição com os casos de teste do MultiCaRe por identificador do artigo e, quando necessário, por título ou similaridade textual. [MACCROBAT no Figshare](https://figshare.com/articles/dataset/MACCROBAT2018/9764942)
5. **Aplicação.** Construir um explorador educacional de casos. O usuário seleciona um caso, filtra por tipo de entidade e percorre conexões entre exames, achados e diagnósticos. Ao selecionar uma conexão, vê a frase de origem e o estado da afirmação. A aplicação lê a exportação do grafo e informa quando o caso não tem uma relação que responda à consulta. Um exemplo para a demonstração é localizar o exame que revelou um achado e mostrar a evidência.

## Avaliação

- **Amostra.** Selecionar inicialmente 15 a 20 casos do MultiCaRe com variedade clínica; usar parte para desenvolvimento e reservar o restante para teste. Separar por artigo, incluindo o caso já discutido no P2 apenas no desenvolvimento. Antes de ajustar prompts, definir os tipos e as relações avaliados, a regra de correspondência e como tratar negação e incerteza. Anotar manualmente os casos de teste, com revisão por outro integrante em um subconjunto para resolver divergências.
- **Comparações.** Avaliar três variantes do P3 nos mesmos casos e com o mesmo esquema de saída: modelo diretamente sobre o texto, pipeline híbrido e pipeline híbrido com exemplos do MACCROBAT. A primeira comparação testa a contribuição das regras e a segunda testa a contribuição da fonte complementar. Fixar modelo, versão, parâmetros e prompts antes de rodar o teste. Registrar saídas inválidas e falhas por caso. No relatório, fazer o confronto qualitativo com o P2 exigido pelo template, discutindo como o P3 lida com ambiguidades de classificação e evidências para as relações.
- **Métricas.** Calcular precisão, revocação e F1 separadamente para entidades e relações. Contar entidade como correta quando o trecho (ou a menção normalizada segundo a regra definida) e o tipo coincidirem com a referência. Contar relação como correta quando os dois extremos, o tipo e a direção coincidirem. Registrar acerto de evidência e de negação/incerteza à parte. Usar número de nós e arestas como medida descritiva de cobertura.
- **Erros e aplicação.** Inspecionar falsos positivos, omissões, tipo incorreto e vínculos sem suporte textual. Na demonstração, testar uma consulta com evidência, uma relação incerta ou negada e uma consulta sem resultado. Relatar os ganhos e as perdas de cada variante do P3.

## Ordem de execução

| Etapa | Trabalho | Critério de conclusão |
| --- | --- | --- |
| 1. Dados e esquema | Preparar os casos e definir entidades, relações e atributos de evidência no esquema do P3. | Casos de desenvolvimento disponíveis e formato de saída definido. |
| 2. Protocolo e fonte complementar | Fechar o guia de anotação, separar desenvolvimento e teste, revisar exemplos do MACCROBAT e preparar a referência manual. | Listas, rótulos e regras de avaliação registrados. |
| 3. Extração com modelo | Implementar modelo direto e híbrido, incluindo validação e registro de evidências. | Os dois métodos exportam grafos consultáveis e registram entradas rejeitadas. |
| 4. Experimentos | Rodar as variantes no teste reservado e revisar os erros. | Tabela comparativa reproduzível e exemplos documentados. |
| 5. Aplicação e entrega | Construir o explorador, demonstrar as consultas e consolidar o relatório e os slides. | Outra pessoa consegue executar a demonstração, abrir a aplicação e conferir o trecho de origem no grafo. |

## Checklist da entrega

- [ ] Preencher `project3/README.md` com títulos em português e inglês, slides, demonstração, metodologia, confronto com os projetos anteriores, fonte adicional, modelo lógico, análises possíveis, ferramentas, resultados, aplicação com capturas, uso do modelo de linguagem e referências. Incluir trabalhos estudados quando houver pesquisa bibliográfica.
- [ ] Salvar notebook ou workflow em `pipelines/`, código da aplicação e instruções de instalação e execução em `src/`, e organizar entradas, intermediários e resultados em `data/`.
- [ ] Colocar imagens em `assets/images/` e slides em PDF em `assets/slides/`. Conferir os links para o PDF, a demonstração e a aplicação.
- [ ] Confirmar a participação dos integrantes no GitHub e incluir o endereço do repositório nos slides.

O template alterna referências a “primeira entrega” e a `project2`. Este planejamento segue a indicação inicial de que o texto da Entrega 3 fica em `project3/README.md`. Os arquivos `breaking-sentences.md`, `guia-ideias.md` do P3 e o notebook de preparação da base completa, citados no enunciado, não aparecem neste checkout. O trabalho pode começar pela amostra local enquanto a equipe localiza esses materiais.

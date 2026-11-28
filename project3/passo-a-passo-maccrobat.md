# Passo a passo do pipeline com MACCROBAT

Vamos acompanhar **uma única chamada** da variante `hybrid_maccrobat`, começando pela seleção dos trechos candidatos do caso `PMC4630775_01`.

## 1. O script recebe o trecho do MultiCaRe

No `evaluate`, o script localiza no relato original o excerto reservado para avaliação. Neste caso, o excerto tem uma única sentença.

> The patient presented with desquamation of the palm and a leathery appearance of the skin to the right dorsal hand and circumferential forearm with frank ischemia to the thumb.

O script guarda a posição do excerto no relato original. Para textos maiores, ele divide a entrada em janelas de até quatro sentenças, com uma sentença de sobreposição. Aqui, a frase toda cabe numa única janela.

## 2. A regra separa a frase em tokens

Uma expressão regular separa palavras e sinais de pontuação. O trecho final, por exemplo, vira esta sequência.

```text
with | frank | ischemia | to | the | thumb | .
```

O script guarda a posição de cada token no texto. Isso permite recuperar um trecho exatamente como aparece na frase original depois de identificar quais palavras fazem parte dele.

## 3. O NLTK identifica as classes gramaticais

O *POS-tagging* atribui uma classe gramatical a cada token. Por exemplo, `the` funciona como determinante, `frank` como adjetivo e `ischemia` e `thumb` como substantivos. A classificação clínica, como `Finding` ou `Anatomy`, acontece mais adiante.

## 4. Uma regra agrupa os tokens em trechos candidatos

O script usa uma regra de *chunking* que procura **um determinante opcional seguido de um ou mais adjetivos, números ou substantivos**.

- `frank ischemia` vira um candidato, formado por adjetivo e substantivo.
- `the thumb` vira outro, formado por determinante e substantivo.
- `to` é uma preposição e fica fora dos dois candidatos.

A lista completa gerada para esse excerto foi a seguinte.

```text
The patient
desquamation
the palm
a leathery appearance
the skin
the right dorsal hand
circumferential forearm
frank ischemia
the thumb
```

Outra expressão regular procura medidas com unidades, como `20 mm` ou `138/94 mmHg`, e acrescenta esses trechos quando encontra algum. Ao final, o script remove candidatos idênticos e mantém a ordem em que foram encontrados. `The patient` entra na lista porque encaixa no padrão gramatical, e `the thumb` entra com o artigo. [Código de seleção dos candidatos](src/extraction.py#L98)

## 5. O script envia a frase, os candidatos e os exemplos ao Qwen

O Qwen recebe **a frase original inteira**, a lista de candidatos e os seis exemplos anotados do MACCROBAT. Cada exemplo traz uma frase de outro artigo, o trecho anotado e seu tipo. Um deles mostra `tricuspid` marcado como `Anatomy`.

**Os candidatos vêm do excerto do MultiCaRe, e os exemplos vêm do MACCROBAT.** A lista de candidatos é a mesma em `hybrid` e `hybrid_maccrobat`. Na segunda variante, os exemplos acrescentam ao prompt uma demonstração de como delimitar e classificar menções. [Código que monta o prompt](src/extraction.py#L62)

## 6. O Qwen decide o que extrair e como ligar as entidades

O modelo lê os candidatos no contexto da frase. Pode descartar um candidato, encurtá-lo ou extrair um trecho que ficou fora da lista. Também atribui o tipo clínico e decide quais relações o texto sustenta.

Neste caso, a variante com MACCROBAT teve esta saída.

| Sugestão das regras | Menção extraída pelo Qwen | Tipo atribuído |
| --- | --- | --- |
| `frank ischemia` | `frank ischemia` | `Finding` |
| `the thumb` | `thumb` | `Anatomy` |

O Qwen também associou as duas menções pela relação **`frank ischemia → LOCATED_AT → thumb`** e devolveu `frank ischemia to the thumb` como evidência. O Python conferiu se a evidência estava no texto, se cobria os dois extremos e se a ligação era compatível com os tipos atribuídos. O grafo extraído fica no arquivo local `data/processed/evaluate/hybrid_maccrobat/graphs.json`, gerado ao executar o modo `evaluate`.

## 7. O `evaluate` verifica se a extração coincide com a referência

A referência humana marcou `thumb`, sem o artigo. `the thumb` é um candidato válido, mas, se o Qwen devolver o candidato inteiro como entidade final, a avaliação por correspondência exata não dá o acerto. Quando o modelo devolve `thumb`, o limite e o tipo coincidem com a referência. A relação também pode contar como correta porque seus dois extremos coincidem. [Código da avaliação](src/evaluation.py#L24)

# Reducao de 3-SAT para Hitting Set

Implementacao em Python, sem bibliotecas externas, do trabalho de reducao polinomial de 3-SAT para Hitting Set. Inclui carregamento e validacao de formulas, reducao, verificador de certificados, traducoes nos dois sentidos e um harness experimental para instancias pequenas.

## Requisitos

- Python 3.10 ou superior
- Nenhuma dependencia de terceiros

## Estrutura

- `hitting_set.py`: funcoes exigidas no enunciado, avaliador de formulas e solver exato de Hitting Set para testes pequenos.
- `harness.py`: geracao deterministica de formulas e verificacao experimental da equivalencia e das traducoes.
- `tests/test_hitting_set.py`: testes unitarios e teste de ponta a ponta do harness.

## Formatos de entrada

`carregarInstancia(arquivo)` aceita JSON e DIMACS CNF. Em JSON, `n` e `clauses` sao obrigatorios; metadados extras sao ignorados, e `m` e opcional, mas precisa coincidir com a quantidade de clausulas. Variaveis sao numeradas de 1 a `n`; um inteiro positivo representa o literal positivo e um inteiro negativo, sua negacao.

```json
{
  "n": 3,
  "clauses": [
    [1, -2, 3],
    [-1, 2, 3]
  ]
}
```

O formato DIMACS usa o cabecalho `p cnf n m`, comentarios iniciados por `c` e clausulas terminadas em `0`. Em ambos os formatos, cada clausula deve ter exatamente tres literais sobre variaveis distintas dentro de `1..n`; arquivos com clausulas vazias ou de outros tamanhos nao correspondem a convencao deste trabalho.

```text
c exemplo
p cnf 3 2
1 -2 3 0
-1 2 3 0
```

## Reducao

Sejam `r` as variaveis que aparecem nas clausulas. A reducao compacta esses identificadores para `0..r-1` e cria dois elementos por variavel usada: `2j` representa o literal positivo e `2j+1` o negativo. Variaveis nao usadas nao precisam de elementos: elas nao alteram a satisfatibilidade e sao consideradas falsas na atribuicao reconstruida. A familia contem:

1. Um conjunto `{2j, 2j+1}` para cada variavel usada. Como ha `r` conjuntos disjuntos e o limite e `k = r`, qualquer hitting set precisa escolher exatamente um elemento de cada par.
2. Um conjunto por clausula, formado pelos elementos correspondentes aos seus literais. A exigencia de atingir esse conjunto garante que ao menos um literal da clausula foi escolhido.

Logo, a instancia produzida e `(2*r, familia, r)`. Existe um hitting set de tamanho no maximo `r` se, e somente se, a formula e satisfativel. Como `r` nao excede a quantidade de ocorrencias de literais, essa compactacao tambem evita alocar estruturas proporcionais a um `n` muito grande quando quase todas as variaveis estao ausentes.

`ida` e `avaliar_formula` aceitam atribuicoes como dicionario (chaves `1..n`, valores `bool` ou `0/1`), vetor de `n` valores booleanos/`0/1`, ou lista de literais assinados no formato comum de modelos SAT. Em atribuicoes esparsas, variaveis omitidas valem `False`; o avaliador ainda confere cada clausula. `volta` devolve um dicionario esparso somente com variaveis que aparecem na formula; as demais recebem implicitamente `False`. Assim, a traducao evita alocar memoria proporcional a `n` quando ha poucas variaveis usadas. Hitting sets sao listas de elementos do universo (o verificador tambem aceita tuplas).

As funcoes de traducao aceitam instancias matematicamente equivalentes mesmo com a ordem dos conjuntos/elementos alterada, listas substituidas por tuplas ou conjuntos repetidos; universo, limite `k` e familia de subconjuntos precisam continuar equivalentes. Elementos repetidos dentro de um subconjunto tambem sao normalizados como um conjunto. `verificar` retorna `False` para instancias ou certificados malformados; `avaliar_formula` retorna `False` para atribuicoes invalidas e levanta `ValueError` para uma formula malformada.

## Como executar

Na raiz do projeto, use o comando que aponta para Python 3.10 ou superior. Em macOS/Linux, normalmente e `python3`; em algumas instalacoes, o mesmo executavel se chama `python`. No Windows, costuma ser `py -3`. Confira a versao antes:

```sh
python3 --version
# ou, se python3 nao existir:
python --version
# no Windows:
py -3 --version
```

Use apenas a opcao disponivel no seu ambiente. Se `python` nao for encontrado ou mostrar Python 2, use `python3` (no seu Mac) ou instale/configure Python 3. Os comandos abaixo usam `python3`; substitua esse prefixo por `python` ou `py -3` quando esse for o nome do Python 3 no seu sistema.

```sh
# Executar os testes automatizados
python3 -m unittest discover -s tests -v

# Gerar 10 formulas e executar o protocolo experimental
python3 harness.py

# Escolher quantidade (minimo 10) e semente
python3 harness.py --count 20 --seed 7
```

O harness usa um solver exato de 3-SAT por enumeracao de atribuicoes e um solver exato de Hitting Set por busca com ramificacao. Ambos sao oraculos simples para os tamanhos pequenos gerados nos testes; nao sao destinados a instancias grandes, pois os problemas sao NP-completos. A geracao alterna formulas satisfativeis (com atribuicao plantada) e insatisfativeis (com as oito combinacoes de sinais sobre tres variaveis), tornando os dois resultados parte da validacao. A semente padrao garante execucoes reproduziveis.

Os testes que leem arquivos criam seus dados em um diretorio temporario do sistema, sem deixar arquivos no projeto. Se ocorrer erro de permissao ou escrita, o teste informa a excecao e recomenda verificar `TMPDIR`. No macOS/Linux, pode-se selecionar um diretorio proprio e gravavel:

```sh
mkdir -p "$HOME/tmp"
TMPDIR="$HOME/tmp" python3 -m unittest discover -s tests -v
```

## API principal

```python
from hitting_set import (
    carregarInstancia, reduzir, verificar, ida, volta,
)

formula = carregarInstancia("formula.json")       # (n, clausulas)
instancia = reduzir(formula)                      # (u, familia, k)
solucao = ida(*formula, instancia, atribuicao)    # lista de elementos
assert verificar(instancia, solucao)
atribuicao = volta(*formula, instancia, solucao)
```

`verificar(instancia, solucao)` valida formato, limites, ausencia de elementos duplicados, tamanho maximo `k` e intersecao com todos os conjuntos. Instancias e certificados invalidos retornam `False`.

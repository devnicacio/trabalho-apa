"""Reducao de 3-SAT para Hitting Set e funcoes de traducao."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path


Formula = tuple[int, list[list[int]]]
InstanciaHittingSet = tuple[int, Sequence[Sequence[int]], int]
Atribuicao = Mapping[int, bool | int] | Sequence[bool | int]


def _validar_formula(instancia: object) -> Formula:
    if not isinstance(instancia, (tuple, list)) or len(instancia) != 2:
        raise ValueError("A formula deve ter o formato (n, clausulas).")

    n, clausulas = instancia
    if type(n) is not int or n < 0:
        raise ValueError("O numero de variaveis deve ser um inteiro nao negativo.")
    if not isinstance(clausulas, (tuple, list)):
        raise ValueError("As clausulas devem ser uma lista.")

    normalizadas: list[list[int]] = []
    for indice, clausula in enumerate(clausulas):
        if not isinstance(clausula, (tuple, list)) or len(clausula) != 3:
            raise ValueError(f"A clausula {indice} deve conter exatamente 3 literais.")
        if any(type(literal) is not int for literal in clausula):
            raise ValueError(f"A clausula {indice} contem um literal que nao e inteiro.")
        if any(literal == 0 or abs(literal) > n for literal in clausula):
            raise ValueError(f"A clausula {indice} referencia uma variavel invalida.")
        if len({abs(literal) for literal in clausula}) != 3:
            raise ValueError(f"A clausula {indice} deve usar variaveis distintas.")
        normalizadas.append(list(clausula))
    return n, normalizadas


def carregarInstancia(arquivo: str | Path) -> Formula:
    """Le JSON ou DIMACS CNF; em ambos, clausulas devem ter exatamente 3 literais."""
    texto = Path(arquivo).read_text(encoding="utf-8")
    linhas_significativas = [
        linha.strip() for linha in texto.splitlines()
        if linha.strip() and not linha.lstrip().startswith("c")
    ]
    if linhas_significativas:
        primeiro_cabecalho = linhas_significativas[0].split()
        if (
            len(primeiro_cabecalho) >= 2
            and [campo.lower() for campo in primeiro_cabecalho[:2]] == ["p", "cnf"]
        ):
            return _carregar_dimacs(linhas_significativas)

    dados = json.loads(texto)
    if not isinstance(dados, dict) or not {"n", "clauses"}.issubset(dados):
        raise ValueError('O JSON deve conter as chaves "n" e "clauses".')
    formula = _validar_formula((dados["n"], dados["clauses"]))
    if "m" in dados and (type(dados["m"]) is not int or dados["m"] != len(formula[1])):
        raise ValueError('A chave "m" deve corresponder a quantidade de clausulas.')
    return formula


def _carregar_dimacs(linhas: list[str]) -> Formula:
    cabecalho: tuple[int, int] | None = None
    clausulas: list[list[int]] = []
    atual: list[int] = []
    for linha in linhas:
        campos = linha.split()
        if campos and campos[0].lower() == "p":
            if (
                cabecalho is not None
                or len(campos) != 4
                or [campo.lower() for campo in campos[:2]] != ["p", "cnf"]
            ):
                raise ValueError("Cabecalho DIMACS invalido; esperado: p cnf <n> <m>.")
            try:
                n, m = int(campos[2]), int(campos[3])
            except ValueError as erro:
                raise ValueError("n e m no cabecalho DIMACS devem ser inteiros.") from erro
            if n < 0 or m < 0:
                raise ValueError("n e m no cabecalho DIMACS devem ser nao negativos.")
            cabecalho = n, m
            continue
        if cabecalho is None:
            raise ValueError("O cabecalho DIMACS deve preceder as clausulas.")
        for campo in linha.split():
            try:
                literal = int(campo)
            except ValueError as erro:
                raise ValueError(f"Literal DIMACS invalido: {campo!r}.") from erro
            if literal == 0:
                clausulas.append(atual)
                atual = []
            else:
                atual.append(literal)

    if cabecalho is None:
        raise ValueError("Cabecalho DIMACS ausente.")
    if atual:
        raise ValueError("A ultima clausula DIMACS nao termina com 0.")
    n, m = cabecalho
    if len(clausulas) != m:
        raise ValueError("A quantidade de clausulas diverge do cabecalho DIMACS.")
    return _validar_formula((n, clausulas))


def reduzir(instancia: Formula) -> InstanciaHittingSet:
    """Reduz a formula usando pares apenas para variaveis que aparecem nela."""
    _, clausulas = _validar_formula(instancia)
    variaveis = sorted({abs(literal) for clausula in clausulas for literal in clausula})
    indice = {variavel: i for i, variavel in enumerate(variaveis)}
    familia = [[2 * i, 2 * i + 1] for i in range(len(variaveis))]
    for clausula in clausulas:
        familia.append(
            [2 * indice[abs(literal)] + (literal < 0) for literal in clausula]
        )
    return 2 * len(variaveis), familia, len(variaveis)


def _validar_instancia(instancia: object) -> tuple[int, list[frozenset[int]], int]:
    if not isinstance(instancia, (tuple, list)) or len(instancia) != 3:
        raise ValueError("A instancia deve ter o formato (u, familia, k).")
    universo, familia, k = instancia
    if type(universo) is not int or universo < 0:
        raise ValueError("O tamanho do universo deve ser um inteiro nao negativo.")
    if type(k) is not int or k < 0:
        raise ValueError("k deve ser um inteiro nao negativo.")
    if not isinstance(familia, (tuple, list)):
        raise ValueError("A familia deve ser uma lista de subconjuntos.")

    normalizada: list[frozenset[int]] = []
    for indice, conjunto in enumerate(familia):
        if not isinstance(conjunto, (tuple, list)):
            raise ValueError(f"O conjunto {indice} deve ser uma lista.")
        if any(type(elemento) is not int for elemento in conjunto):
            raise ValueError(f"O conjunto {indice} contem um elemento nao inteiro.")
        if any(elemento < 0 or elemento >= universo for elemento in conjunto):
            raise ValueError(f"O conjunto {indice} contem elemento fora do universo.")
        normalizada.append(frozenset(conjunto))
    return universo, normalizada, k


def _instancias_equivalentes(primeira: object, segunda: object) -> bool:
    universo_a, familia_a, k_a = _validar_instancia(primeira)
    universo_b, familia_b, k_b = _validar_instancia(segunda)
    return (
        universo_a == universo_b
        and k_a == k_b
        and frozenset(familia_a) == frozenset(familia_b)
    )


def verificar(instancia: InstanciaHittingSet, solucao: object) -> bool:
    """Verificador polinomial; entradas malformadas nao sao aceitas."""
    try:
        universo, familia, k = _validar_instancia(instancia)
    except (TypeError, ValueError):
        return False
    if not isinstance(solucao, (tuple, list)):
        return False
    if any(type(elemento) is not int for elemento in solucao):
        return False
    if any(elemento < 0 or elemento >= universo for elemento in solucao):
        return False
    escolhidos = set(solucao)
    return (
        len(escolhidos) == len(solucao)
        and len(escolhidos) <= k
        and all(escolhidos.intersection(conjunto) for conjunto in familia)
    )


def _normalizar_atribuicao(instancia: Formula, atribuicao: object) -> dict[int, bool] | None:
    n, clausulas = _validar_formula(instancia)
    if isinstance(atribuicao, Mapping):
        if any(type(variavel) is not int or not 1 <= variavel <= n for variavel in atribuicao):
            return None
        if any(type(valor) not in (bool, int) or valor not in (False, True) for valor in atribuicao.values()):
            return None
        return {variavel: bool(valor) for variavel, valor in atribuicao.items()}

    if not isinstance(atribuicao, Sequence) or isinstance(atribuicao, (str, bytes)):
        return None
    if len(atribuicao) == n and all(type(valor) is bool for valor in atribuicao):
        return {indice + 1: valor for indice, valor in enumerate(atribuicao)}
    if len(atribuicao) == n and all(
        type(valor) is int and valor in (0, 1) for valor in atribuicao
    ):
        return {indice + 1: bool(valor) for indice, valor in enumerate(atribuicao)}

    # Tambem aceita modelos SAT como lista de literais assinados, um por variavel.
    if any(type(literal) is not int or literal == 0 or abs(literal) > n for literal in atribuicao):
        return None
    if len({abs(literal) for literal in atribuicao}) != len(atribuicao):
        return None
    return {abs(literal): literal > 0 for literal in atribuicao}


def avaliar_formula(instancia: Formula, atribuicao: Atribuicao) -> bool:
    """Avalia com dict, vetor de bits ou literais SAT; variaveis omitidas valem False."""
    normalizada = _normalizar_atribuicao(instancia, atribuicao)
    if normalizada is None:
        return False
    _, clausulas = _validar_formula(instancia)
    for clausula in clausulas:
        satisfeita = False
        for literal in clausula:
            valor = normalizada.get(abs(literal), False)
            if (literal > 0 and valor) or (literal < 0 and not valor):
                satisfeita = True
                break
        if not satisfeita:
            return False
    return True


def ida(
    n: int,
    clausulas: list[list[int]],
    instancia: InstanciaHittingSet,
    atribuicao: Atribuicao,
) -> list[int]:
    """Converte uma atribuicao satisfatoria em um hitting set."""
    formula = _validar_formula((n, clausulas))
    if not _instancias_equivalentes(instancia, reduzir(formula)):
        raise ValueError("A instancia nao corresponde a reducao da formula informada.")
    normalizada = _normalizar_atribuicao(formula, atribuicao)
    if normalizada is None or not avaliar_formula(formula, normalizada):
        raise ValueError("A atribuicao deve ser valida e satisfazer a formula.")

    variaveis = sorted({abs(literal) for clausula in formula[1] for literal in clausula})
    indice = {variavel: i for i, variavel in enumerate(variaveis)}
    solucao = [
        2 * indice[variavel] + (not normalizada.get(variavel, False))
        for variavel in variaveis
    ]
    if not verificar(instancia, solucao):
        raise RuntimeError("Erro interno: ida produziu uma solucao invalida.")
    return solucao


def volta(
    n: int,
    clausulas: list[list[int]],
    instancia: InstanciaHittingSet,
    solucao: list[int],
) -> dict[int, bool]:
    """Reconstrui a atribuicao a partir de qualquer hitting set valido."""
    formula = _validar_formula((n, clausulas))
    if not _instancias_equivalentes(instancia, reduzir(formula)):
        raise ValueError("A instancia nao corresponde a reducao da formula informada.")
    if not verificar(instancia, solucao):
        raise ValueError("A solucao deve ser um hitting set valido.")

    escolhidos = set(solucao)
    atribuicao: dict[int, bool] = {}
    variaveis = sorted({abs(literal) for clausula in formula[1] for literal in clausula})
    for indice, variavel in enumerate(variaveis):
        positivo = 2 * indice
        negativo = positivo + 1
        if (positivo in escolhidos) == (negativo in escolhidos):
            raise RuntimeError("Erro interno: o par de uma variavel nao foi escolhido uma vez.")
        atribuicao[variavel] = positivo in escolhidos
    if not avaliar_formula(formula, atribuicao):
        raise RuntimeError("Erro interno: volta produziu uma atribuicao insatisfatoria.")
    return atribuicao


def resolver_hitting_set(instancia: InstanciaHittingSet) -> list[int] | None:
    """Resolve exatamente instancias pequenas por busca com ramificacao."""
    _, familia, k = _validar_instancia(instancia)
    visitados: set[frozenset[int]] = set()

    def buscar(escolhidos: frozenset[int]) -> frozenset[int] | None:
        if escolhidos in visitados:
            return None
        visitados.add(escolhidos)

        nao_atingidos = [conjunto for conjunto in familia if not escolhidos.intersection(conjunto)]
        if not nao_atingidos:
            return escolhidos
        if len(escolhidos) >= k:
            return None

        proximo = min(nao_atingidos, key=lambda conjunto: (len(conjunto), sorted(conjunto)))
        for elemento in sorted(proximo):
            resultado = buscar(escolhidos | {elemento})
            if resultado is not None:
                return resultado
        return None

    resultado = buscar(frozenset())
    return sorted(resultado) if resultado is not None else None

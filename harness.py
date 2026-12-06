"""Harness experimental reproduzivel para a reducao de 3-SAT."""

from __future__ import annotations

import argparse
import itertools
import json
import random

from hitting_set import (
    Formula,
    avaliar_formula,
    ida,
    reduzir,
    resolver_hitting_set,
    verificar,
    volta,
)


def resolver_3sat(instancia: Formula) -> dict[int, bool] | None:
    """Oraculo exato por enumeracao, adequado aos tamanhos pequenos do harness."""
    n, clausulas = instancia
    for valores in itertools.product((False, True), repeat=n):
        atribuicao = {indice + 1: valor for indice, valor in enumerate(valores)}
        if all(
            any(
                (literal > 0 and atribuicao[abs(literal)])
                or (literal < 0 and not atribuicao[abs(literal)])
                for literal in clausula
            )
            for clausula in clausulas
        ):
            return atribuicao
    return None


def gerar_formulas(quantidade: int = 10, semente: int = 42) -> list[Formula]:
    """Gera formulas variadas, incluindo casos satisfativeis e insatisfativeis."""
    if type(quantidade) is not int or quantidade < 10:
        raise ValueError("O harness deve gerar pelo menos 10 formulas.")
    if type(semente) is not int:
        raise ValueError("A semente deve ser um inteiro.")

    gerador = random.Random(semente)
    formulas: list[Formula] = []
    for indice in range(quantidade):
        n = gerador.randint(3, 8)
        clausulas: list[list[int]] = []
        if indice % 2 == 0:
            # Plantar uma atribuicao garante uma amostra satisfativel.
            atribuicao = {variavel: bool(gerador.getrandbits(1)) for variavel in range(1, n + 1)}
            for _ in range(gerador.randint(1, 2 * n)):
                variaveis = gerador.sample(range(1, n + 1), 3)
                sinais = [gerador.choice((False, True)) for _ in variaveis]
                if not any(atribuicao[v] == sinal for v, sinal in zip(variaveis, sinais)):
                    sinais[0] = atribuicao[variaveis[0]]
                clausulas.append([v if sinal else -v for v, sinal in zip(variaveis, sinais)])
        else:
            # As oito combinacoes de sinais sobre tres variaveis tornam a formula UNSAT.
            variaveis = gerador.sample(range(1, n + 1), 3)
            for sinais in itertools.product((False, True), repeat=3):
                clausulas.append([v if sinal else -v for v, sinal in zip(variaveis, sinais)])
            for _ in range(gerador.randint(0, n)):
                outras = gerador.sample(range(1, n + 1), 3)
                clausulas.append(
                    [v if gerador.getrandbits(1) else -v for v in outras]
                )
            gerador.shuffle(clausulas)
        formulas.append((n, clausulas))
    return formulas


def executar_harness(quantidade: int = 10, semente: int = 42) -> dict[str, int | bool]:
    formulas = gerar_formulas(quantidade, semente)
    satisfativeis = 0
    insatisfativeis = 0
    traducoes_ida_volta = 0

    for numero, formula in enumerate(formulas, start=1):
        atribuicao_satisfatoria = resolver_3sat(formula)
        instancia = reduzir(formula)
        solucao_alvo = resolver_hitting_set(instancia)
        formula_sim = atribuicao_satisfatoria is not None
        alvo_sim = solucao_alvo is not None
        if formula_sim != alvo_sim:
            raise AssertionError(f"Falha de equivalencia na formula {numero}.")
        if solucao_alvo is not None and not verificar(instancia, solucao_alvo):
            raise AssertionError(f"Solucao do alvo invalida na formula {numero}.")

        if formula_sim:
            satisfativeis += 1
            solucao_ida = ida(*formula, instancia, atribuicao_satisfatoria)
            if not verificar(instancia, solucao_ida):
                raise AssertionError(f"Falha na ida da formula {numero}.")
            atribuicao_volta = volta(*formula, instancia, solucao_alvo)
            if not avaliar_formula(formula, atribuicao_volta):
                raise AssertionError(f"Falha na volta da formula {numero}.")
            traducoes_ida_volta += 1
        else:
            insatisfativeis += 1

    return {
        "total": len(formulas),
        "satisfativeis": satisfativeis,
        "insatisfativeis": insatisfativeis,
        "equivalencia_confirmada": True,
        "idas_e_voltas_confirmadas": traducoes_ida_volta,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Testa a reducao de 3-SAT para Hitting Set.")
    parser.add_argument("--count", type=int, default=10, help="Quantidade de formulas (minimo: 10).")
    parser.add_argument("--seed", type=int, default=42, help="Semente para reproducibilidade.")
    argumentos = parser.parse_args()
    try:
        resultado = executar_harness(argumentos.count, argumentos.seed)
    except (ValueError, AssertionError) as erro:
        parser.error(str(erro))
    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

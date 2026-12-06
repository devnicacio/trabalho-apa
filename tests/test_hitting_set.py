import json
import tempfile
import unittest
from pathlib import Path

from harness import executar_harness
from hitting_set import (
    avaliar_formula,
    carregarInstancia,
    ida,
    reduzir,
    resolver_hitting_set,
    verificar,
    volta,
)


class ReducaoHittingSetTests(unittest.TestCase):
    def test_reducao_e_traducoes_para_formula_satisfativel(self):
        formula = (3, [[1, -2, 3], [-1, 2, 3]])
        instancia = reduzir(formula)
        atribuicao = {1: True, 2: False, 3: True}

        solucao = ida(*formula, instancia, atribuicao)
        self.assertTrue(verificar(instancia, solucao))
        solucao_alvo = resolver_hitting_set(instancia)
        self.assertIsNotNone(solucao_alvo)
        self.assertTrue(avaliar_formula(formula, volta(*formula, instancia, solucao_alvo)))

    def test_atribuicoes_em_formatos_comuns(self):
        formula = (3, [[1, -2, 3], [-1, 2, 3]])
        instancia = reduzir(formula)
        formatos = (
            {1: True, 2: False, 3: True},
            {1: 1, 2: 0, 3: 1},
            [True, False, True],
            [1, 0, 1],
            [1, -2, 3],
        )
        for atribuicao in formatos:
            with self.subTest(atribuicao=atribuicao):
                self.assertTrue(avaliar_formula(formula, atribuicao))
                self.assertTrue(verificar(instancia, ida(*formula, instancia, atribuicao)))

    def test_traducoes_aceitam_instancia_equivalente_em_tuplas(self):
        formula = (3, [[1, -2, 3], [-1, 2, 3]])
        universo, familia, k = reduzir(formula)
        familia_reordenada = tuple(
            tuple(reversed(conjunto)) for conjunto in reversed(familia)
        )
        equivalente = (
            universo,
            familia_reordenada + (familia_reordenada[0],),
            k,
        )
        atribuicao = {1: True, 2: False, 3: True}

        solucao = ida(*formula, equivalente, atribuicao)
        self.assertTrue(verificar(equivalente, solucao))
        reconstruida = volta(*formula, equivalente, solucao)
        self.assertTrue(avaliar_formula(formula, reconstruida))

        familia_alterada = list(familia_reordenada)
        familia_alterada.pop()
        with self.assertRaises(ValueError):
            ida(*formula, (universo, familia_alterada, k), atribuicao)

    def test_formula_insatisfativel_nao_tem_hitting_set(self):
        clausulas = [
            [1, 2, 3], [1, 2, -3], [1, -2, 3], [1, -2, -3],
            [-1, 2, 3], [-1, 2, -3], [-1, -2, 3], [-1, -2, -3],
        ]
        instancia = reduzir((3, clausulas))
        self.assertIsNone(resolver_hitting_set(instancia))

    def test_verificador_rejeita_solucao_malformada(self):
        instancia = (3, [[0, 1], [1, 2]], 1)
        self.assertTrue(verificar(instancia, [1]))
        self.assertFalse(verificar(instancia, [1, 1]))
        self.assertFalse(verificar(instancia, [True]))
        self.assertFalse(verificar(instancia, [3]))
        self.assertFalse(verificar((2, [[]], 1), []))

    def test_carregamento_json_e_validacao_das_clausulas(self):
        try:
            with tempfile.TemporaryDirectory() as diretorio:
                caminho = Path(diretorio) / "formula.json"
                caminho.write_text(
                    json.dumps({"n": 3, "m": 1, "clauses": [[1, -2, 3]], "metadata": "teste"}),
                    encoding="utf-8",
                )
                self.assertEqual(carregarInstancia(caminho), (3, [[1, -2, 3]]))
                caminho.write_text(
                    json.dumps({"n": 3, "m": 2, "clauses": [[1, -2, 3]]}),
                    encoding="utf-8",
                )
                with self.assertRaises(ValueError):
                    carregarInstancia(caminho)
                caminho.write_text(
                    json.dumps({"n": 3, "clauses": [[1, 1, 3]]}), encoding="utf-8"
                )
                with self.assertRaises(ValueError):
                    carregarInstancia(caminho)
        except OSError as erro:
            self.fail(
                f"Falha de I/O no teste de JSON ({type(erro).__name__}): {erro}. "
                "Verifique permissao e espaco no diretorio temporario; "
                "se necessario, defina TMPDIR para um diretorio gravavel."
            )

    def test_carregamento_dimacs_e_reducao_com_variaveis_esparsas(self):
        try:
            with tempfile.TemporaryDirectory() as diretorio:
                caminho = Path(diretorio) / "formula.cnf"
                caminho.write_text(
                    "c exemplo DIMACS\np\tcnf   1000000000\t1\n1 -5\n1000000000 0\n",
                    encoding="utf-8",
                )
                formula = carregarInstancia(caminho)
        except OSError as erro:
            self.fail(
                f"Falha de I/O no teste DIMACS ({type(erro).__name__}): {erro}. "
                "Verifique permissao e espaco no diretorio temporario; "
                "se necessario, defina TMPDIR para um diretorio gravavel."
            )
        instancia = reduzir(formula)
        self.assertEqual(instancia[0], 6)
        self.assertEqual(instancia[2], 3)
        self.assertEqual(reduzir((10**9, [])), (0, [], 0))

        solucao = ida(*formula, instancia, [1, -5, 1000000000])
        self.assertTrue(verificar(instancia, solucao))
        atribuicao = volta(*formula, instancia, solucao)
        self.assertEqual(set(atribuicao), {1, 5, 1000000000})
        self.assertTrue(avaliar_formula(formula, atribuicao))

        sem_clausulas = (10**9, [])
        instancia_vazia = reduzir(sem_clausulas)
        self.assertEqual(ida(*sem_clausulas, instancia_vazia, []), [])
        self.assertEqual(volta(*sem_clausulas, instancia_vazia, []), {})

    def test_volta_atribui_falso_as_variaveis_sem_ocorrencia(self):
        formula = (4, [[1, -2, 3]])
        instancia = reduzir(formula)
        solucao = resolver_hitting_set(instancia)
        self.assertIsNotNone(solucao)

        atribuicao = volta(*formula, instancia, solucao)
        self.assertEqual(set(atribuicao), {1, 2, 3})
        self.assertFalse(atribuicao.get(4, False))
        self.assertTrue(avaliar_formula(formula, atribuicao))

    def test_harness_aleatorio_cobre_os_dois_resultados(self):
        resultado = executar_harness(10, 123)
        self.assertEqual(resultado["total"], 10)
        self.assertGreater(resultado["satisfativeis"], 0)
        self.assertGreater(resultado["insatisfativeis"], 0)
        self.assertEqual(resultado["idas_e_voltas_confirmadas"], resultado["satisfativeis"])


if __name__ == "__main__":
    unittest.main()

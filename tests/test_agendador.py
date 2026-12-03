import unittest
from copy import deepcopy

from agendador import (
    buscar_sugestoes,
    gerar_candidatos,
    horario_para_minutos,
    minutos_para_horario,
    obter_intervalos_livres,
)


class TestAgendador(unittest.TestCase):
    def setUp(self):
        """Cria uma rotina independente antes de cada teste."""
        self.rotina = {
            "disponibilidade": {
                "segunda": {"inicio": "08:00", "fim": "22:00"},
                "terca": {"inicio": "08:00", "fim": "22:00"},
            },
            "compromissos": [
                {
                    "nome": "Trabalho",
                    "dias": ["segunda", "terca"],
                    "inicio": "13:00",
                    "fim": "19:00",
                },
                {
                    "nome": "Academia",
                    "dias": ["segunda"],
                    "inicio": "20:00",
                    "fim": "21:00",
                },
            ],
        }

    def test_conversao_de_horarios(self):
        self.assertEqual(horario_para_minutos("8:30"), 510)
        self.assertEqual(horario_para_minutos("08:30"), 510)
        self.assertEqual(minutos_para_horario(510), "08:30")

        with self.assertRaises(ValueError):
            horario_para_minutos("08:60")

    def test_intervalos_livres(self):
        livres = obter_intervalos_livres(self.rotina, "segunda")

        self.assertEqual(
            livres,
            [(480, 780), (1140, 1200), (1260, 1320)],
        )

    def test_compromisso_aplicado_em_varios_dias(self):
        livres = obter_intervalos_livres(self.rotina, "terca")

        # O trabalho também ocupa a terça, mas a academia não.
        self.assertEqual(livres, [(480, 780), (1140, 1320)])

    def test_compromissos_sobrepostos(self):
        self.rotina["compromissos"].append({
            "nome": "Reunião",
            "dias": ["segunda"],
            "inicio": "18:00",
            "fim": "20:30",
        })

        livres = obter_intervalos_livres(self.rotina, "segunda")

        # Trabalho, reunião e academia ocupam juntos 13:00–21:00.
        self.assertEqual(livres, [(480, 780), (1260, 1320)])

    def test_sessao_pode_encostar_em_compromisso(self):
        candidatos = gerar_candidatos(
            self.rotina, "segunda", 60, "qualquer"
        )

        horarios = {
            (sessao["inicio"], sessao["fim"])
            for sessao in candidatos
        }

        # Terminar quando outro começa não é uma sobreposição.
        self.assertIn(("12:00", "13:00"), horarios)
        self.assertIn(("19:00", "20:00"), horarios)
        self.assertNotIn(("12:30", "13:30"), horarios)

    def test_sugestoes_respeitam_restricoes(self):
        sugestoes = buscar_sugestoes(
            self.rotina, duracao=60, frequencia=2, periodo="noite"
        )

        self.assertEqual(len(sugestoes), 3)

        for sugestao in sugestoes:
            sessoes = sugestao["sessoes"]

            self.assertEqual(len(sessoes), 2)
            self.assertEqual(len({s["dia"] for s in sessoes}), 2)

            for sessao in sessoes:
                inicio = horario_para_minutos(sessao["inicio"])
                fim = horario_para_minutos(sessao["fim"])

                self.assertEqual(fim - inicio, 60)
                self.assertGreaterEqual(inicio, 8 * 60)
                self.assertLessEqual(fim, 22 * 60)

                for compromisso in self.rotina["compromissos"]:
                    if sessao["dia"] not in compromisso["dias"]:
                        continue

                    ocupado_inicio = horario_para_minutos(
                        compromisso["inicio"]
                    )
                    ocupado_fim = horario_para_minutos(
                        compromisso["fim"]
                    )

                    self.assertTrue(
                        fim <= ocupado_inicio or inicio >= ocupado_fim
                    )

    def test_prioriza_periodo_preferido(self):
        sugestoes = buscar_sugestoes(
            self.rotina, duracao=60, frequencia=2, periodo="noite"
        )

        self.assertTrue(sugestoes)
        self.assertEqual(sugestoes[0]["pontuacao"], 20)

        for sessao in sugestoes[0]["sessoes"]:
            self.assertGreaterEqual(
                horario_para_minutos(sessao["inicio"]), 18 * 60
            )

    def test_preferencia_nao_e_obrigatoria(self):
        # Quatro horas cabem de manhã, mas não à tarde.
        sugestoes = buscar_sugestoes(
            self.rotina, duracao=240, frequencia=2, periodo="tarde"
        )

        self.assertTrue(sugestoes)

        for sugestao in sugestoes:
            self.assertEqual(sugestao["pontuacao"], 0)
            self.assertTrue(
                all(
                    not sessao["preferencia_atendida"]
                    for sessao in sugestao["sessoes"]
                )
            )

    def test_pedido_impossivel(self):
        # Nenhum dia comporta uma sessão de 24 horas.
        self.assertEqual(
            buscar_sugestoes(self.rotina, 1440, 1),
            [],
        )

        # A rotina de teste possui somente dois dias disponíveis.
        self.assertEqual(
            buscar_sugestoes(self.rotina, 60, 3),
            [],
        )

    def test_rejeita_parametros_invalidos(self):
        casos = [
            (0, 2, "manha"),
            (60, 0, "manha"),
            (60, 8, "manha"),
            (60, 2, "madrugada"),
        ]

        for duracao, frequencia, periodo in casos:
            with self.subTest(
                duracao=duracao,
                frequencia=frequencia,
                periodo=periodo,
            ):
                with self.assertRaises(ValueError):
                    buscar_sugestoes(
                        self.rotina, duracao, frequencia, periodo
                    )

    def test_busca_nao_modifica_rotina(self):
        original = deepcopy(self.rotina)

        buscar_sugestoes(self.rotina, 60, 2, "noite")

        self.assertEqual(self.rotina, original)


if __name__ == "__main__":
    unittest.main()
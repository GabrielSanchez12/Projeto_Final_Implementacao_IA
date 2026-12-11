import unittest
from unittest.mock import patch

from main import solicitar_atividade_ia


class TestFluxoIA(unittest.TestCase):
    def setUp(self):
        self.rotina = {
            "disponibilidade": {},
            "compromissos": [],
        }

        self.pedido = {
            "pedido_valido": True,
            "nome": "Inglês",
            "duracao": 90,
            "frequencia": 2,
            "periodo": "manha",
            "restricoes_nao_suportadas": [],
        }

        # Substitui a API por uma resposta controlada, sem acessar a internet.
        mock_ia = patch(
            "interpretador.interpretar_pedido",
            return_value=self.pedido,
        )
        self.ia = mock_ia.start()
        self.addCleanup(mock_ia.stop)

        mock_busca = patch("main.buscar_sugestoes", return_value=[])
        self.busca = mock_busca.start()
        self.addCleanup(mock_busca.stop)

        mock_print = patch("builtins.print")
        mock_print.start()
        self.addCleanup(mock_print.stop)

    def test_pedido_completo_chega_ao_agendador(self):
        with patch(
            "builtins.input",
            side_effect=["Quero fazer inglês.", "s"],
        ):
            solicitar_atividade_ia(self.rotina)

        self.busca.assert_called_once_with(
            self.rotina, 90, 2, "manha"
        )

    def test_pergunta_campos_faltantes(self):
        self.pedido.update({
            "nome": "Cerâmica",
            "duracao": None,
            "frequencia": None,
            "periodo": None,
        })

        with patch(
            "builtins.input",
            side_effect=[
                "Quero fazer cerâmica.",
                "60",
                "2",
                "3",
                "s",
            ],
        ):
            solicitar_atividade_ia(self.rotina)

        self.busca.assert_called_once_with(
            self.rotina, 60, 2, "noite"
        )

    def test_cancelamento_impede_busca(self):
        with patch(
            "builtins.input",
            side_effect=["Quero fazer inglês.", "n"],
        ):
            solicitar_atividade_ia(self.rotina)

        self.busca.assert_not_called()
        self.assertEqual(self.rotina["compromissos"], [])

    def test_restricao_nao_suportada_impede_busca(self):
        self.pedido["restricoes_nao_suportadas"] = [
            "Somente às terças-feiras"
        ]

        with patch(
            "builtins.input",
            return_value="Quero fazer inglês somente às terças.",
        ):
            solicitar_atividade_ia(self.rotina)

        self.busca.assert_not_called()
        self.assertEqual(self.rotina["compromissos"], [])

    def test_falha_da_api_nao_altera_rotina(self):
        self.ia.side_effect = RuntimeError("Serviço indisponível.")

        with patch("builtins.input", return_value="Quero fazer inglês."):
            solicitar_atividade_ia(self.rotina)

        self.busca.assert_not_called()
        self.assertEqual(self.rotina["compromissos"], [])


if __name__ == "__main__":
    unittest.main()
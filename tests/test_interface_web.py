"""Testes da interface com rotina temporária; não chamam a API real."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from app import create_app, revisao


class TestInterfaceWeb(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.caminho = Path(self.pasta.name) / 'rotina.json'
        self.rotina = {
            'disponibilidade': {d: {'inicio': '08:00', 'fim': '22:00'}
                               for d in ('segunda', 'terca', 'quarta')},
            'compromissos': [{'nome': 'Trabalho', 'dias': ['segunda', 'terca'],
                             'inicio': '13:00', 'fim': '19:00'}],
        }
        self.gravar(self.rotina)
        self.ia = Mock(return_value={'pedido_valido': True, 'nome': 'Cerâmica',
                                    'duracao': 60, 'frequencia': 2, 'periodo': 'noite',
                                    'restricoes_nao_suportadas': []})
        self.app = create_app(self.caminho, interpretar=self.ia)
        self.app.config['TESTING'] = True
        self.cliente = self.app.test_client()
        self.cliente.get('/')

    def gravar(self, rotina):
        self.caminho.write_text(json.dumps(rotina, ensure_ascii=False), encoding='utf-8')

    def ler(self):
        return json.loads(self.caminho.read_text(encoding='utf-8'))

    def post(self, rota, **dados):
        with self.cliente.session_transaction() as sessao:
            dados['csrf'] = sessao['csrf']
        return self.cliente.post(rota, data=dados, follow_redirects=True)

    def buscar(self):
        resposta = self.post('/buscar', nome='Cerâmica', duracao='60', frequencia='2', periodo='noite')
        token = re.search(r'name="token" value="([^"]+)"', resposta.get_data(as_text=True)).group(1)
        return token

    def test_pagina_exibe_rotina_sem_alterar_arquivo(self):
        antes = self.caminho.read_bytes()
        resposta = self.cliente.get('/')
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('Trabalho', resposta.get_data(as_text=True))
        self.assertEqual(self.caminho.read_bytes(), antes)

    def test_pedido_incompleto_abre_revisao_sem_salvar(self):
        self.ia.return_value.update(duracao=None, frequencia=None, periodo=None)
        resposta = self.post('/interpretar', texto='Quero fazer cerâmica.')
        self.assertIn('Está tudo certo?', resposta.get_data(as_text=True))
        self.assertEqual(self.ler(), self.rotina)

    def test_restricao_nao_suportada_bloqueia_revisao(self):
        self.ia.return_value['restricoes_nao_suportadas'] = ['Somente terça']
        resposta = self.post('/interpretar', texto='Somente terça.')
        texto = resposta.get_data(as_text=True)
        self.assertIn('Somente terça', texto)
        self.assertNotIn('Confirmar dados e buscar', texto)
        self.assertEqual(self.ler(), self.rotina)

    def test_api_indisponivel_preserva_entrada_manual(self):
        self.ia.side_effect = RuntimeError('Serviço indisponível.')
        resposta = self.post('/interpretar', texto='Quero inglês.')
        self.assertIn('Serviço indisponível.', resposta.get_data(as_text=True))
        resposta = self.post('/manual')
        self.assertIn('Confirmar dados e buscar', resposta.get_data(as_text=True))
        self.assertEqual(self.ler(), self.rotina)

    def test_buscar_so_salva_apos_escolha_e_persiste(self):
        token = self.buscar()
        self.assertEqual(self.ler(), self.rotina)
        self.post('/salvar', indice='0', token=token)
        self.assertEqual(len(self.ler()['compromissos']), 3)
        novo_cliente = create_app(self.caminho, interpretar=self.ia).test_client()
        self.assertIn('Cerâmica', novo_cliente.get('/').get_data(as_text=True))

    def test_duplo_envio_nao_duplica_atividade(self):
        token = self.buscar()
        self.post('/salvar', indice='0', token=token)
        antes = self.caminho.read_bytes()
        self.post('/salvar', indice='0', token=token)
        self.assertEqual(self.caminho.read_bytes(), antes)

    def test_conflito_novo_impede_salvar_sugestao_antiga(self):
        token = self.buscar()
        rotina = self.ler()
        rotina['compromissos'].append({'nome': 'Novo bloqueio', 'dias': ['segunda', 'terca', 'quarta'],
                                      'inicio': '08:00', 'fim': '22:00'})
        self.gravar(rotina)
        resposta = self.post('/salvar', indice='0', token=token)
        self.assertIn('não está mais disponível', resposta.get_data(as_text=True))
        self.assertEqual(self.ler(), rotina)

    def test_formulario_invalido_nao_busca_nem_salva(self):
        for duracao in ('0', '-1', 'abc', '1441'):
            with self.subTest(duracao=duracao):
                resposta = self.post('/buscar', nome='Teste', duracao=duracao, frequencia='2', periodo='noite')
                self.assertNotIn('Escolher e salvar', resposta.get_data(as_text=True))
                self.assertEqual(self.ler(), self.rotina)

    def test_cancelar_descarta_sugestoes_sem_modificar_rotina(self):
        token = self.buscar()
        self.post('/cancelar')
        self.post('/salvar', indice='0', token=token)
        self.assertEqual(self.ler(), self.rotina)

    def test_remocao_exige_confirmacao_e_persiste(self):
        resposta = self.cliente.get('/?remover=0')
        self.assertIn('Confirmar remoção', resposta.get_data(as_text=True))
        self.assertEqual(self.ler(), self.rotina)
        self.post('/remover', indice='0', revisao=revisao(self.rotina), confirmado='sim')
        self.assertEqual(self.ler()['compromissos'], [])

    def test_remocao_antiga_nao_remove_entrada_errada(self):
        antiga = revisao(self.rotina)
        nova = self.ler()
        nova['compromissos'].insert(0, {'nome': 'Nova entrada', 'dias': ['quarta'], 'inicio': '08:00', 'fim': '09:00'})
        self.gravar(nova)
        resposta = self.post('/remover', indice='0', revisao=antiga, confirmado='sim')
        self.assertIn('A rotina mudou', resposta.get_data(as_text=True))
        self.assertEqual(self.ler(), nova)

    def test_post_sem_token_e_rejeitado(self):
        resposta = self.cliente.post('/remover', data={'indice': '0', 'confirmado': 'sim', 'revisao': revisao(self.rotina)})
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(self.ler(), self.rotina)

    def test_nomes_sao_exibidos_como_texto(self):
        self.rotina['compromissos'][0]['nome'] = '<script>alert(1)</script>'
        self.gravar(self.rotina)
        texto = self.cliente.get('/').get_data(as_text=True)
        self.assertNotIn('<script>alert(1)</script>', texto)
        self.assertIn('&lt;script&gt;', texto)


if __name__ == '__main__':
    unittest.main()

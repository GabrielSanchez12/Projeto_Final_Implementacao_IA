"""Interface local do assistente. Execute este arquivo ao lado de agendador.py."""
import hashlib
import importlib
import json
import secrets
from pathlib import Path
from threading import RLock
from time import monotonic

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

DIAS = ('segunda', 'terca', 'quarta', 'quinta', 'sexta', 'sabado', 'domingo')
NOMES_DIAS = dict(zip(DIAS, ('Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo')))
PERIODOS = {'manha': 'Manhã', 'tarde': 'Tarde', 'noite': 'Noite', 'qualquer': 'Sem preferência'}


def revisao(rotina):
    texto = json.dumps(rotina, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode('utf-8')).hexdigest()


def create_app(rotina_path=None, interpretar=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=secrets.token_hex(32), MAX_CONTENT_LENGTH=16384,
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict')
    motor = importlib.import_module('agendador')
    caminho = Path(rotina_path) if rotina_path else Path(__file__).with_name('rotina.json')
    pendentes = {}
    trava = RLock()

    def estado():
        sid = session.setdefault('sid', secrets.token_urlsafe(24))
        agora = monotonic()
        with trava:
            for chave in list(pendentes):
                if agora - pendentes[chave]['acesso'] > 3600:
                    del pendentes[chave]
            atual = pendentes.setdefault(sid, {'acesso': agora})
            atual['acesso'] = agora
            return atual

    def limpar():
        with trava:
            pendentes.pop(session.get('sid'), None)

    def ler_rotina():
        return motor.carregar_rotina(caminho)

    def chamar_ia(texto):
        if interpretar is not None:
            return interpretar(texto)
        from interpretador import interpretar_pedido
        return interpretar_pedido(texto)

    @app.before_request
    def proteger_formularios():
        session.setdefault('csrf', secrets.token_urlsafe(24))
        if request.method == 'POST':
            recebido = request.form.get('csrf', '')
            if not secrets.compare_digest(recebido, session['csrf']):
                abort(400, description='A página expirou. Atualize e tente novamente.')

    @app.get('/')
    def index():
        rotina = ler_rotina()
        dias = []
        minutos_livres = 0
        for dia in DIAS:
            eventos = []
            for indice, compromisso in enumerate(rotina['compromissos']):
                if dia in compromisso['dias']:
                    eventos.append(dict(compromisso, indice=indice))
            eventos.sort(key=lambda evento: motor.horario_para_minutos(evento['inicio']))
            livres = motor.obter_intervalos_livres(rotina, dia)
            minutos_livres += sum(fim - inicio for inicio, fim in livres)
            dias.append({'codigo': dia, 'nome': NOMES_DIAS[dia], 'eventos': eventos,
                         'disponibilidade': rotina['disponibilidade'].get(dia),
                         'livres': [(motor.minutos_para_horario(a), motor.minutos_para_horario(b))
                                    for a, b in livres]})
        excluir = None
        if request.args.get('remover') is not None:
            try:
                indice = int(request.args['remover'])
                if not 0 <= indice < len(rotina['compromissos']):
                    raise ValueError()
                excluir = dict(rotina['compromissos'][indice], indice=indice)
            except ValueError:
                flash('Esse compromisso não existe mais.', 'erro')
        return render_template('index.html', dias=dias, rotina=rotina, estado=estado(),
                               nomes=NOMES_DIAS, periodos=PERIODOS, revisao=revisao(rotina),
                               excluir=excluir, sessoes=sum(len(d['eventos']) for d in dias),
                               horas_livres=f'{minutos_livres / 60:.1f}'.replace('.', ','))

    @app.post('/manual')
    def manual():
        limpar()
        estado()['rascunho'] = {'nome': '', 'duracao': None, 'frequencia': None, 'periodo': None}
        return redirect(url_for('index', _anchor='revisar'))

    @app.post('/interpretar')
    def interpretar_pedido_web():
        limpar()
        texto = request.form.get('texto', '').strip()
        if not texto or len(texto) > 2000:
            flash('Escreva um pedido de até 2000 caracteres.', 'erro')
            return redirect(url_for('index'))
        estado()['texto'] = texto
        try:
            pedido = chamar_ia(texto)
            if not pedido.get('pedido_valido'):
                raise ValueError('Peça uma única atividade por vez.')
            restricoes = pedido.get('restricoes_nao_suportadas', [])
            if restricoes:
                estado()['restricoes'] = restricoes[:8]
                flash('Revise as condições abaixo antes de fazer um novo pedido. Nada foi alterado.', 'erro')
            else:
                estado()['rascunho'] = {campo: pedido.get(campo)
                                       for campo in ('nome', 'duracao', 'frequencia', 'periodo')}
        except ImportError:
            flash('Instale as dependências da IA ou use o preenchimento manual.', 'erro')
        except (ValueError, RuntimeError) as erro:
            flash(str(erro), 'erro')
        return redirect(url_for('index', _anchor='revisar'))

    @app.post('/buscar')
    def buscar():
        atual = estado()
        atual.pop('sugestoes', None)
        atual.pop('token', None)
        dados = {campo: request.form.get(campo, '').strip()
                 for campo in ('nome', 'duracao', 'frequencia', 'periodo')}
        atual['rascunho'] = dados
        atual.pop('restricoes', None)
        try:
            if not dados['nome'] or len(dados['nome']) > 100:
                raise ValueError('Informe um nome de até 100 caracteres.')
            duracao, frequencia = int(dados['duracao']), int(dados['frequencia'])
            if dados['periodo'] not in PERIODOS:
                raise ValueError('Escolha o período preferido.')
            sugestoes = motor.buscar_sugestoes(ler_rotina(), duracao, frequencia, dados['periodo'])
            atual['rascunho'].update(duracao=duracao, frequencia=frequencia)
            atual['sugestoes'] = sugestoes
            atual['token'] = secrets.token_urlsafe(24)
            if not sugestoes:
                flash('Não há horários para todas as sessões em dias diferentes. '
                      'Tente outra duração ou frequência. Os inícios são a cada 30 minutos.', 'aviso')
        except (ValueError, TypeError) as erro:
            mensagem = str(erro) if str(erro).startswith(('Informe', 'Escolha', 'A duração', 'A frequência')) else 'Confira a duração e a frequência: use números inteiros válidos.'
            flash(mensagem, 'erro')
        return redirect(url_for('index', _anchor='sugestoes'))

    @app.post('/salvar')
    def salvar():
        with trava:
            atual = estado()
            if not atual.get('token') or not secrets.compare_digest(
                    request.form.get('token', ''), atual['token']):
                flash('A sugestão expirou ou já foi salva. Faça uma nova busca.', 'aviso')
                return redirect(url_for('index'))
            try:
                indice = int(request.form.get('indice', '-1'))
                sugestoes = atual.get('sugestoes', [])
                if not 0 <= indice < len(sugestoes):
                    raise ValueError('Escolha uma sugestão válida.')
                # Recarrega e revalida no motor: outras ações podem ter ocupado o horário.
                rotina = ler_rotina()
                nome = atual['rascunho']['nome']
                motor.confirmar_sugestao(rotina, nome, sugestoes[indice], caminho=caminho)
            except (ValueError, OSError) as erro:
                flash(str(erro), 'erro')
            else:
                limpar()
                flash(f'{nome} foi adicionada à sua rotina.', 'sucesso')
        return redirect(url_for('index', _anchor='semana'))

    @app.post('/remover')
    def remover():
        with trava:
            rotina = ler_rotina()
            if request.form.get('revisao') != revisao(rotina):
                flash('A rotina mudou. Escolha novamente o compromisso que deseja remover.', 'aviso')
                return redirect(url_for('index', _anchor='compromissos'))
            if request.form.get('confirmado') != 'sim':
                flash('A remoção não foi confirmada.', 'aviso')
                return redirect(url_for('index'))
            try:
                indice = int(request.form.get('indice', '-1'))
                removido = motor.remover_compromisso(rotina, indice, caminho=caminho)
            except (ValueError, OSError) as erro:
                flash(str(erro), 'erro')
            else:
                limpar()
                flash(f'{removido["nome"]} foi removido.', 'sucesso')
        return redirect(url_for('index', _anchor='compromissos'))

    @app.post('/cancelar')
    def cancelar():
        limpar()
        return redirect(url_for('index'))

    @app.errorhandler(OSError)
    def erro_arquivo(erro):
        return render_template('erro.html', mensagem='Não foi possível ler ou salvar rotina.json. '
                               'Confira se o arquivo está na pasta do projeto e pode ser acessado.'), 500

    @app.errorhandler(400)
    @app.errorhandler(413)
    def erro_pedido(erro):
        return render_template('erro.html', mensagem='Este formulário expirou ou é muito grande. '
                               'Volte à página inicial e tente novamente.'), erro.code

    return app


if __name__ == '__main__':
    print('Abra http://127.0.0.1:5000 no navegador. Ctrl+C encerra a interface.')
    create_app().run(host='127.0.0.1', port=5000, debug=False)

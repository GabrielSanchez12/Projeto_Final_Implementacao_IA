import json
from itertools import combinations, product
from pathlib import Path
import tempfile
from copy import deepcopy

DIAS = (
    "segunda",
    "terca",
    "quarta",
    "quinta",
    "sexta",
    "sabado",
    "domingo",
)

PERIODOS = {
    "manha": (6 * 60, 12 * 60),
    "tarde": (12 * 60, 18 * 60),
    "noite": (18 * 60, 24 * 60),
}


def horario_para_minutos(horario):
    """Converte um horário, como '08:30', para minutos."""
    horas, minutos = map(int, horario.split(":"))

    if not (0 <= horas <= 23 and 0 <= minutos <= 59):
        raise ValueError(f"Horário inválido: {horario}")

    return horas * 60 + minutos


def minutos_para_horario(minutos):
    """Converte minutos para o formato HH:MM."""
    horas, minutos = divmod(minutos, 60)
    return f"{horas:02d}:{minutos:02d}"


def carregar_rotina(caminho=None):
    """Lê a rotina salva no arquivo JSON."""
    if caminho is None:
        caminho = Path(__file__).resolve().with_name("rotina.json")

    with open(caminho, "r", encoding="utf-8-sig") as arquivo:
        return json.load(arquivo)


def obter_intervalos_livres(rotina, dia):
    """Retorna os intervalos livres de um dia, em minutos."""
    disponibilidade = rotina["disponibilidade"].get(dia)

    if disponibilidade is None:
        return []

    inicio_dia = horario_para_minutos(disponibilidade["inicio"])
    fim_dia = horario_para_minutos(disponibilidade["fim"])

    if inicio_dia >= fim_dia:
        raise ValueError(f"Disponibilidade inválida em {dia}.")

    ocupados = []

    for compromisso in rotina["compromissos"]:
        if dia not in compromisso["dias"]:
            continue

        inicio = horario_para_minutos(compromisso["inicio"])
        fim = horario_para_minutos(compromisso["fim"])

        if inicio >= fim:
            raise ValueError(
                f"Horário inválido no compromisso: {compromisso['nome']}"
            )

        # Considera somente a parte dentro da disponibilidade.
        inicio = max(inicio, inicio_dia)
        fim = min(fim, fim_dia)

        if inicio < fim:
            ocupados.append((inicio, fim))

    ocupados.sort()
    livres = []
    cursor = inicio_dia

    for inicio, fim in ocupados:
        if cursor < inicio:
            livres.append((cursor, inicio))

        # Também trata compromissos que se sobrepõem.
        cursor = max(cursor, fim)

    if cursor < fim_dia:
        livres.append((cursor, fim_dia))

    return livres


def atende_periodo(inicio, fim, periodo):
    """Verifica se a sessão inteira está no período preferido."""
    if periodo == "qualquer":
        return True

    inicio_periodo, fim_periodo = PERIODOS[periodo]
    return inicio >= inicio_periodo and fim <= fim_periodo


def gerar_candidatos(rotina, dia, duracao, periodo):
    """Gera sessões possíveis com inícios a cada meia hora."""
    candidatos = []

    for inicio_livre, fim_livre in obter_intervalos_livres(rotina, dia):
        # Arredonda para o próximo horário cheio ou meia hora.
        primeiro_inicio = ((inicio_livre + 29) // 30) * 30

        for inicio in range(
            primeiro_inicio,
            fim_livre - duracao + 1,
            30,
        ):
            fim = inicio + duracao
            preferencia_atendida = atende_periodo(inicio, fim, periodo)

            candidatos.append({
                "dia": dia,
                "inicio": minutos_para_horario(inicio),
                "fim": minutos_para_horario(fim),
                "preferencia_atendida": preferencia_atendida,
                "pontuacao": 10 if preferencia_atendida else 0,
            })

    candidatos.sort(
        key=lambda sessao: (-sessao["pontuacao"], sessao["inicio"])
    )

    return candidatos


def buscar_sugestoes(rotina, duracao, frequencia, periodo="qualquer"):
    """Busca até três sugestões completas para a semana."""
    if not isinstance(duracao, int) or not 1 <= duracao <= 1440:
        raise ValueError("A duração deve ser de 1 a 1440 minutos.")

    if not isinstance(frequencia, int) or not 1 <= frequencia <= 7:
        raise ValueError("A frequência deve ser de 1 a 7 vezes por semana.")

    if periodo not in (*PERIODOS, "qualquer"):
        raise ValueError("Período inválido. Use manha, tarde, noite ou qualquer.")

    candidatos_por_dia = {}

    for dia in DIAS:
        candidatos = gerar_candidatos(rotina, dia, duracao, periodo)

        if candidatos:
            # Para retornar as três melhores sugestões, bastam
            # os três melhores candidatos de cada dia neste modelo.
            candidatos_por_dia[dia] = candidatos[:3]

    if len(candidatos_por_dia) < frequencia:
        return []

    sugestoes = []

    # Cada combinação contém dias diferentes.
    for dias_escolhidos in combinations(candidatos_por_dia, frequencia):
        opcoes = [candidatos_por_dia[dia] for dia in dias_escolhidos]

        # Monta agendas completas com uma sessão em cada dia escolhido.
        for sessoes in product(*opcoes):
            pontuacao = sum(sessao["pontuacao"] for sessao in sessoes)

            sugestoes.append({
                "sessoes": list(sessoes),
                "pontuacao": pontuacao,
            })

    sugestoes.sort(key=lambda sugestao: -sugestao["pontuacao"])

    return sugestoes[:3]

def salvar_rotina(rotina, caminho=None):
    """Salva primeiro em um arquivo temporário e depois substitui o original."""
    if caminho is None:
        caminho = Path(__file__).resolve().with_name("rotina.json")
    else:
        caminho = Path(caminho)

    temporario = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=caminho.parent,
            suffix=".tmp",
            delete=False,
        ) as arquivo:
            temporario = Path(arquivo.name)
            json.dump(rotina, arquivo, ensure_ascii=False, indent=2)
            arquivo.write("\n")

        temporario.replace(caminho)

    finally:
        if temporario is not None:
            temporario.unlink(missing_ok=True)


def confirmar_sugestao(rotina, nome, sugestao, caminho=None):
    """Valida as sessões novamente e salva a atividade na rotina."""
    nome = nome.strip()

    if not nome:
        raise ValueError("O nome da atividade não pode ficar vazio.")

    sessoes = sugestao.get("sessoes", [])

    if not sessoes:
        raise ValueError("A sugestão não contém sessões.")

    # Só alteramos a rotina original depois de salvar com sucesso.
    nova_rotina = deepcopy(rotina)
    dias_utilizados = set()

    for sessao in sessoes:
        dia = sessao["dia"]

        if dia not in DIAS:
            raise ValueError("A sugestão contém um dia inválido.")

        if dia in dias_utilizados:
            raise ValueError("As sessões devem ocorrer em dias diferentes.")

        inicio = horario_para_minutos(sessao["inicio"])
        fim = horario_para_minutos(sessao["fim"])

        if inicio >= fim:
            raise ValueError("A sessão deve começar antes de terminar.")

        livres = obter_intervalos_livres(nova_rotina, dia)

        cabe_no_intervalo = any(
            inicio_livre <= inicio and fim <= fim_livre
            for inicio_livre, fim_livre in livres
        )

        if not cabe_no_intervalo:
            raise ValueError(
                f"A sessão de {dia} não está mais disponível. "
                "Faça uma nova busca."
            )

        nova_rotina["compromissos"].append({
            "nome": nome,
            "dias": [dia],
            "inicio": minutos_para_horario(inicio),
            "fim": minutos_para_horario(fim),
        })

        dias_utilizados.add(dia)

    salvar_rotina(nova_rotina, caminho)

    rotina.clear()
    rotina.update(nova_rotina)

def remover_compromisso(rotina, indice, caminho=None):
    """Remove uma entrada e salva antes de atualizar a rotina em memória."""
    compromissos = rotina["compromissos"]

    if type(indice) is not int or not 0 <= indice < len(compromissos):
        raise ValueError("Compromisso inválido.")

    nova_rotina = deepcopy(rotina)
    removido = nova_rotina["compromissos"].pop(indice)

    salvar_rotina(nova_rotina, caminho)

    rotina.clear()
    rotina.update(nova_rotina)

    return removido
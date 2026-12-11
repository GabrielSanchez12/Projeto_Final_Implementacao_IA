from agendador import (
    DIAS,
    buscar_sugestoes,
    carregar_rotina,
    confirmar_sugestao,
    minutos_para_horario,
    obter_intervalos_livres,
    remover_compromisso,
)


NOMES_DIAS = {
    "segunda": "Segunda-feira",
    "terca": "Terça-feira",
    "quarta": "Quarta-feira",
    "quinta": "Quinta-feira",
    "sexta": "Sexta-feira",
    "sabado": "Sábado",
    "domingo": "Domingo",
}

OPCOES_PERIODO = {
    1: "manha",
    2: "tarde",
    3: "noite",
    4: "qualquer",
}


def ler_inteiro(mensagem, minimo, maximo):
    """Repete a pergunta até receber um inteiro dentro dos limites."""
    while True:
        try:
            valor = int(input(mensagem))

            if minimo <= valor <= maximo:
                return valor

            print(f"Digite um número entre {minimo} e {maximo}.")

        except ValueError:
            print("Digite um número inteiro válido.")


def mostrar_rotina(rotina):
    """Exibe os compromissos e os intervalos livres de cada dia."""
    for dia in DIAS:
        print(f"\n--- {NOMES_DIAS[dia]} ---")

        disponibilidade = rotina["disponibilidade"].get(dia)

        if disponibilidade is None:
            print("Dia indisponível para novas atividades.")
            continue

        print(
            f"Disponibilidade: {disponibilidade['inicio']} "
            f"às {disponibilidade['fim']}"
        )

        compromissos = [
            compromisso
            for compromisso in rotina["compromissos"]
            if dia in compromisso["dias"]
        ]

        # Ordena numericamente para aceitar tanto "8:00" quanto "08:00".
        compromissos.sort(
            key=lambda item: tuple(map(int, item["inicio"].split(":")))
        )

        print("Compromissos:")

        if not compromissos:
            print("  Nenhum compromisso cadastrado.")

        for compromisso in compromissos:
            print(
                f"  {compromisso['inicio']} às {compromisso['fim']}"
                f" - {compromisso['nome']}"
            )

        print("Horários livres:")
        intervalos = obter_intervalos_livres(rotina, dia)

        if not intervalos:
            print("  Nenhum horário livre.")

        for inicio, fim in intervalos:
            print(
                f"  {minutos_para_horario(inicio)} "
                f"às {minutos_para_horario(fim)}"
            )


def solicitar_atividade(rotina, pedido=None):
    """Completa os dados, confirma o pedido e apresenta sugestões."""
    pedido = pedido or {}

    print("\n--- Nova atividade ---")

    nome = pedido.get("nome")

    if nome is None:
        nome = input("Nome da atividade: ").strip()

    while not nome.strip():
        print("O nome não pode ficar vazio.")
        nome = input("Nome da atividade: ").strip()

    nome = nome.strip()

    duracao = pedido.get("duracao")

    if duracao is None:
        duracao = ler_inteiro(
            "Duração de cada sessão, em minutos: ", 1, 1440
        )

    frequencia = pedido.get("frequencia")

    if frequencia is None:
        frequencia = ler_inteiro(
            "Quantas vezes por semana? (1 a 7): ", 1, 7
        )

    periodo = pedido.get("periodo")

    if periodo is None:
        print("\nPeríodo preferido:")
        print("1 - Manhã (06:00 às 12:00)")
        print("2 - Tarde (12:00 às 18:00)")
        print("3 - Noite (18:00 às 24:00)")
        print("4 - Sem preferência")

        escolha = ler_inteiro("Escolha uma opção: ", 1, 4)
        periodo = OPCOES_PERIODO[escolha]

    nomes_periodos = {
        "manha": "Manhã",
        "tarde": "Tarde",
        "noite": "Noite",
        "qualquer": "Sem preferência",
    }

    print("\nConfira os dados antes de buscar:")
    print(f"Atividade: {nome}")
    print(f"Duração por sessão: {duracao} minutos")
    print(f"Frequência semanal: {frequencia}")
    print(f"Período preferido: {nomes_periodos[periodo]}")
    print("As sessões serão distribuídas em dias diferentes.")
    print("O período é uma preferência, não uma restrição obrigatória.")

    confirmacao = input("Os dados estão corretos? (s/n): ").strip().lower()

    if confirmacao != "s":
        print("Busca cancelada. Faça um novo pedido com os dados corretos.")
        return

    sugestoes = buscar_sugestoes(
        rotina,
        duracao,
        frequencia,
        periodo,
    )

    if not sugestoes:
        print(
            "\nNão foi possível encaixar todas as sessões "
            "em dias diferentes."
        )
        print(
            "A busca considera inícios a cada meia hora. "
            "Tente reduzir a duração ou a frequência."
        )
        return

    print(f"\nSugestões para: {nome}")
    print(f"{frequencia} sessão(ões) de {duracao} minutos por semana.")

    for numero, sugestao in enumerate(sugestoes, start=1):
        print(f"\nOpção {numero}:")

        for sessao in sugestao["sessoes"]:
            dia = NOMES_DIAS[sessao["dia"]]

            observacao = ""

            if periodo != "qualquer":
                if sessao["preferencia_atendida"]:
                    observacao = " | Dentro do período preferido"
                else:
                    observacao = " | Fora do período preferido"

            print(
                f"  {dia}: {sessao['inicio']} às {sessao['fim']}"
                f"{observacao}"
            )

        if periodo != "qualquer":
            atendidas = sum(
                sessao["preferencia_atendida"]
                for sessao in sugestao["sessoes"]
            )

            print(
                f"  Preferência atendida em {atendidas} "
                f"de {frequencia} sessões."
            )
            print(
                f"  Pontuação: {sugestao['pontuacao']}"
                f"/{frequencia * 10}"
            )

    print("\nDigite o número da sugestão que deseja salvar.")
    print("0 - Cancelar")

    escolha = ler_inteiro("Sua escolha: ", 0, len(sugestoes))

    if escolha == 0:
        print("Operação cancelada. A rotina não foi alterada.")
        return

    sugestao_escolhida = sugestoes[escolha - 1]

    try:
        confirmar_sugestao(rotina, nome, sugestao_escolhida)

    except (OSError, ValueError) as erro:
        print(f"Não foi possível salvar a atividade: {erro}")
        return

    print(f"\nAtividade '{nome}' adicionada à rotina!")
    print("As próximas buscas já considerarão esses horários ocupados.")

def solicitar_remocao(rotina):
    """Lista os compromissos e pede confirmação antes de remover."""
    compromissos = rotina["compromissos"]

    if not compromissos:
        print("\nNão há compromissos cadastrados.")
        return

    print("\n--- Remover compromisso ---")

    for numero, compromisso in enumerate(compromissos, start=1):
        dias = ", ".join(
            NOMES_DIAS[dia] for dia in compromisso["dias"]
        )

        print(
            f"{numero} - {compromisso['nome']} | {dias} | "
            f"{compromisso['inicio']} às {compromisso['fim']}"
        )

    print("0 - Cancelar")

    escolha = ler_inteiro(
        "Qual entrada deseja remover? ", 0, len(compromissos)
    )

    if escolha == 0:
        print("Operação cancelada.")
        return

    indice = escolha - 1
    compromisso = compromissos[indice]
    dias = ", ".join(NOMES_DIAS[dia] for dia in compromisso["dias"])

    print(f"\nAtividade: {compromisso['nome']}")
    print(f"Dias: {dias}")
    print(f"Horário: {compromisso['inicio']} às {compromisso['fim']}")
    print("A remoção vale para todos os dias desta entrada.")

    confirmacao = input("Confirmar remoção? (s/n): ").strip().lower()

    if confirmacao != "s":
        print("Operação cancelada. A rotina não foi alterada.")
        return

    try:
        removido = remover_compromisso(rotina, indice)

    except (OSError, ValueError) as erro:
        print(f"Não foi possível remover o compromisso: {erro}")
        return

    print(f"\nCompromisso '{removido['nome']}' removido!")

def solicitar_atividade_ia(rotina):
    """Interpreta um pedido escrito e encaminha para o agendador."""
    print("\n--- Nova atividade com IA ---")
    print(
        "Exemplo: Quero fazer inglês duas vezes por semana, "
        "uma hora e meia por aula, de preferência de manhã."
    )

    texto = input("\nDescreva o que deseja fazer: ").strip()

    if not texto:
        print("Pedido vazio. Nenhuma alteração foi realizada.")
        return

    print("\nInterpretando o pedido...")

    try:
        # A entrada manual continua disponível mesmo sem as dependências da IA.
        from interpretador import interpretar_pedido

        pedido = interpretar_pedido(texto)

    except ImportError:
        print("As dependências da IA não estão instaladas.")
        print("Instale requirements.txt ou use a opção 2 do menu.")
        return

    except (ValueError, RuntimeError) as erro:
        print(f"\nNão foi possível interpretar: {erro}")
        print("Você pode tentar novamente ou usar a opção 2 do menu.")
        return

    restricoes = pedido["restricoes_nao_suportadas"]

    if restricoes:
        print("\nO pedido contém condições ainda não suportadas:")

        for restricao in restricoes:
            print(f"  - {restricao}")

        print(
            "Nenhuma busca ou alteração foi realizada. "
            "Reformule o pedido considerando as limitações atuais."
        )
        return

    solicitar_atividade(rotina, pedido=pedido)

def main():
    try:
        rotina = carregar_rotina()
    except (OSError, ValueError) as erro:
        print(f"Não foi possível carregar rotina.json: {erro}")
        return

    while True:
        print("\n=== ASSISTENTE DE ROTINA ===")
        print("1 - Visualizar rotina e horários livres")
        print("2 - Buscar horários preenchendo os dados")
        print("3 - Remover compromisso")
        print("4 - Solicitar uma atividade com IA")
        print("0 - Sair")

        opcao = ler_inteiro("Escolha uma opção: ", 0, 4)

        if opcao == 1:
            mostrar_rotina(rotina)
        elif opcao == 2:
            solicitar_atividade(rotina)
        elif opcao == 3:
            solicitar_remocao(rotina)
        elif opcao == 4:
            solicitar_atividade_ia(rotina)
        else:
            print("Até a próxima!")
            break

if __name__ == "__main__":
    main()
from agendador import (
    DIAS,
    buscar_sugestoes,
    carregar_rotina,
    minutos_para_horario,
    obter_intervalos_livres,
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


def solicitar_atividade(rotina):
    """Recebe uma atividade e apresenta sugestões de horários."""
    print("\n--- Nova atividade ---")

    nome = input("Nome da atividade: ").strip()

    while not nome:
        print("O nome não pode ficar vazio.")
        nome = input("Nome da atividade: ").strip()

    duracao = ler_inteiro(
        "Duração de cada sessão, em minutos: ", 1, 1440
    )
    frequencia = ler_inteiro(
        "Quantas vezes por semana? (1 a 7): ", 1, 7
    )

    print("\nPeríodo preferido:")
    print("1 - Manhã (06:00 às 12:00)")
    print("2 - Tarde (12:00 às 18:00)")
    print("3 - Noite (18:00 às 24:00)")
    print("4 - Sem preferência")

    escolha = ler_inteiro("Escolha uma opção: ", 1, 4)
    periodo = OPCOES_PERIODO[escolha]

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

    print("\nEstas sugestões ainda não foram adicionadas à rotina.")


def main():
    try:
        rotina = carregar_rotina()
    except (OSError, ValueError) as erro:
        print(f"Não foi possível carregar rotina.json: {erro}")
        return

    while True:
        print("\n=== ASSISTENTE DE ROTINA ===")
        print("1 - Visualizar rotina e horários livres")
        print("2 - Buscar horários para uma nova atividade")
        print("0 - Sair")

        opcao = ler_inteiro("Escolha uma opção: ", 0, 2)

        if opcao == 1:
            mostrar_rotina(rotina)
        elif opcao == 2:
            solicitar_atividade(rotina)
        else:
            print("Até a próxima!")
            break


if __name__ == "__main__":
    main()
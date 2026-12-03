# Assistente de Rotina

Protótipo desenvolvido para o projeto final da aula de Inteligência Artificial.

O projeto tem como objetivo ajudar o usuário a encaixar novas atividades em sua rotina, considerando os compromissos existentes, os horários disponíveis e suas preferências.

## Funcionalidades do protótipo

- Visualizar a rotina semanal e os horários livres.
- Informar uma nova atividade, sua duração e frequência semanal.
- Selecionar um período preferido: manhã, tarde, noite ou sem preferência.
- Receber até três sugestões de organização semanal.
- Identificar quando não é possível encaixar todas as sessões.

## Tecnologias utilizadas

- Python
- JSON para armazenamento da rotina
- `unittest` para testes automatizados

O projeto utiliza apenas a biblioteca padrão do Python, sem necessidade de instalar pacotes adicionais.

## Como executar

O protótipo foi executado e testado com Python 3.14.

1. Baixe ou clone este repositório.
2. Abra um terminal na pasta principal do projeto.
3. Execute:

```bash
python main.py
```

Também é possível abrir `main.py` no VS Code, selecionar o interpretador Python instalado e utilizar a opção **Run Python File**.

Se o comando `python` não for reconhecido, verifique a configuração do Python no terminal ou utilize a opção de execução do VS Code.

### Menu principal

```text
1 - Visualizar rotina e horários livres
2 - Buscar horários para uma nova atividade
0 - Sair
```

### Exemplo de uso

Selecione a opção `2` e informe:

| Campo | Exemplo |
|---|---|
| Nome da atividade | Cerâmica |
| Duração de cada sessão | 60 minutos |
| Frequência semanal | 2 vezes |
| Período preferido | Noite |

O sistema apresentará até três sugestões, cada uma com duas sessões em dias diferentes, respeitando a disponibilidade e os compromissos cadastrados.

As sugestões são alternativas entre si. Elas não são adicionadas automaticamente à rotina.

## Como editar a rotina

Edite o arquivo `rotina.json`.

- `disponibilidade`: define os limites de horário para novas atividades em cada dia.
- `compromissos`: registra as atividades que ocupam parte desses horários.
- `dias`: permite repetir um compromisso em vários dias com o mesmo horário.

Exemplo de um compromisso:

```json
{
  "nome": "Trabalho",
  "dias": ["segunda", "terca", "quarta", "quinta", "sexta"],
  "inicio": "13:00",
  "fim": "19:00"
}
```

Use as seguintes identificações para os dias:

`segunda`, `terca`, `quarta`, `quinta`, `sexta`, `sabado` e `domingo`.

Os horários devem usar o formato de 24 horas, como `"08:00"` e `"19:00"`.

Após editar o arquivo, reinicie o programa para carregar as alterações.

## Testes automatizados

Na pasta principal do projeto, execute:

```bash
python -m unittest discover -s tests -v
```

A estrutura passou por 11 testes que verificam:

- Conversão e validação de horários.
- Identificação dos intervalos livres.
- Compromissos recorrentes em vários dias.
- Tratamento de compromissos sobrepostos.
- Sessões que terminam exatamente quando outro compromisso começa.
- Respeito à duração, frequência e disponibilidade.
- Priorização do período escolhido.
- Sugestões fora do período preferido quando necessário.
- Pedidos impossíveis.
- Rejeição de parâmetros inválidos.
- Preservação da rotina original durante a busca.

Os testes utilizam uma rotina própria, independente do arquivo `rotina.json`.

##

*Apenas um lembrete que essa versão é um protótipo e não atende a todos os requisitos do projeto atualmente.
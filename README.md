# Assistente de Rotina

Protótipo desenvolvido para o projeto final da disciplina de Inteligência Artificial.

O projeto ajuda o usuário a encaixar novas atividades em sua rotina, considerando os compromissos existentes, os horários disponíveis e suas preferências. A IA interpreta o pedido em linguagem natural; o código Python calcula os horários livres e gera as sugestões.

## Funcionalidades

- Visualizar a rotina semanal e os horários livres.
- Solicitar uma atividade em linguagem natural ou preencher os dados manualmente.
- Informar duração, frequência semanal e período preferido.
- Receber até três sugestões, com uma sessão por dia.
- Salvar uma sugestão escolhida e remover compromissos com confirmação.
- Manter a rotina salva entre execuções.
- Identificar quando não é possível encaixar todas as sessões.

## Tecnologias utilizadas

- Python
- Flask, HTML e CSS para a interface web
- API Gemini para interpretação dos pedidos
- Pydantic para validação das respostas da IA
- python-dotenv para carregar a configuração local
- JSON para armazenamento da rotina
- `unittest` para testes automatizados

## Instalação

O projeto foi executado com Python 3.14.

1. Baixe ou clone este repositório.
2. Abra um terminal na pasta principal do projeto.
3. Instale as dependências:

```bash
python -m pip install -r requirements_ui.txt
```

Para usar a IA, copie `.env.example` para um arquivo chamado `.env` e preencha `GEMINI_API_KEY` com sua chave da API Gemini. Mantenha a configuração de modelo indicada no exemplo. Não publique o arquivo `.env` no repositório.

A interpretação por IA precisa de internet e de uma chave válida. O preenchimento manual funciona sem a API.

## Executar no terminal

Como alternativa à interface web, execute:

```bash
python main.py
```

O menu oferece as seguintes opções:

```text
1 - Visualizar rotina e horários livres
2 - Buscar horários preenchendo os dados
3 - Remover compromisso
4 - Solicitar uma atividade com IA
0 - Sair
```

Também é possível abrir `app.py` ou `main.py` no VS Code, selecionar o interpretador Python instalado e usar **Run Python File**. Execute apenas uma das interfaces por vez, pois ambas utilizam o mesmo arquivo de rotina.

## Executar a interface web

Na pasta principal do projeto, execute:

```bash
python app.py
```

Abra **http://127.0.0.1:5000** no navegador. Mantenha o programa em execução enquanto usa a página; para encerrá-lo, pressione `Ctrl+C` no terminal.

### Como usar

1. Escreva um pedido no painel do assistente ou escolha o preenchimento manual.
2. Confira os dados interpretados, complete os campos em branco e corrija o que precisar.
3. Clique em **Confirmar dados e buscar**.
4. Escolha uma das sugestões e clique em **Escolher e salvar**.
5. Confira a atividade na agenda semanal. Ela continuará salva após reiniciar o programa.
6. Para remover uma atividade, encontre a entrada em **Compromissos salvos** e confirme a remoção. A remoção afeta todos os dias daquela entrada.

Exemplo de pedido:

> Quero fazer cerâmica duas vezes por semana, uma hora por aula, de preferência à noite.

As sugestões são alternativas entre si e só são adicionadas à rotina após a escolha do usuário.

## Configurar a rotina

A rotina fica armazenada em `rotina.json`:

- `disponibilidade`: limites de horário disponíveis em cada dia.
- `compromissos`: atividades que ocupam esses horários.
- `dias`: dias em que um compromisso se repete no mesmo horário.

Exemplo de compromisso:

```json
{
  "nome": "Trabalho",
  "dias": ["segunda", "terca", "quarta", "quinta", "sexta"],
  "inicio": "13:00",
  "fim": "19:00"
}
```

Use `segunda`, `terca`, `quarta`, `quinta`, `sexta`, `sabado` e `domingo` para identificar os dias. Os horários usam o formato de 24 horas, como `"08:00"` e `"19:00"`.

Para editar o JSON manualmente, encerre o programa, faça as alterações e execute-o novamente. Para restaurar a rotina de demonstração, substitua o conteúdo de `rotina.json` pelo de `rotina_exemplo.json`; isso descarta as alterações salvas na rotina atual.

## Testes automatizados

Na pasta principal do projeto, execute:

```bash
python -m unittest discover -s tests -v
```

O projeto possui **35 testes**, que verificam o agendamento, a gravação e remoção de compromissos, o fluxo dos pedidos com IA e a interface web.

Os testes usam dados próprios e arquivos temporários. As respostas da IA são simuladas, sem chamadas à API ou alterações na rotina real.

## Limitações do protótipo

A agenda representa uma semana recorrente, sem datas específicas. Os horários sugeridos começam a cada 30 minutos, e o período escolhido é uma preferência: sugestões em outros períodos podem aparecer quando necessário.

Pedidos com dias ou horários exatos, períodos obrigatórios ou alterações em compromissos existentes ainda não são suportados pela interpretação com IA. A edição de compromissos e da disponibilidade é feita diretamente no JSON.

O protótipo ainda não atende a todos os requisitos definidos para o projeto.

# Breakout Bot

Bot em Python para o [Block Breaker da Busca Google](https://www.google.com/search?q=block+breaker). Ele reconhece a bola e a raquete na imagem e controla as setas esquerda e direita.

## Como executar

Instale Python 3.11 ou superior e Google Chrome estável. Na raiz do projeto, execute no Linux ou macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python bot.py
```

No Windows, use o PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe bot.py
```

1. Na janela do Chrome aberta pelo bot, clique em **Jogar**. Aguarde o campo aparecer, sem lançar a bola.
2. Volte ao terminal e pressione **Enter**. O bot procura o campo, clica na bola se ela estiver pronta para o primeiro lançamento e começa a controlar a raquete.
3. **Só se aparecer a instrução de seleção**, arraste do canto superior esquerdo do campo, abaixo do placar, até o canto inferior direito, abaixo da raquete. Inclua toda a largura do campo. Um clique simples não seleciona a área.
4. Mantenha o jogo visível, sem mudar o zoom nem o tamanho da janela. Se a bola continuar parada ou se perder uma vida, clique no campo para lançá-la.
5. Para parar, feche a janela do Chrome ou pressione **Ctrl+C** no terminal.

O terminal mostra a posição horizontal da raquete, o número de bolas e a seta pressionada. Se a raquete não responder às setas, clique no jogo para dar foco. Se o campo estiver cortado, reinicie o bot com o jogo inteiro visível.

## Como funciona

O bot recebe do Chrome um fluxo de imagens da área visível da aba do jogo. Ele usa o primeiro quadro para localizar o campo e excluir o placar. Durante a partida, recorta o campo em memória e analisa o quadro mais recente disponível. O OpenCV identifica a raquete branca pelo formato alongado e procura discos por brilho, tamanho e proporção. Com duas observações, o bot estima onde a bola vai chegar, considerando rebotes laterais. Quando há várias bolas, prioriza a que deve chegar primeiro.

A previsão é recalculada a cada captura. Colisões com blocos, efeitos visuais e atrasos de captura podem causar erros. O bot não garante vitória.

O navegador usa um perfil temporário. Não é preciso fazer login. O código processa as imagens em memória, sem gravá-las em disco ou enviá-las a serviços externos.

## Testes

Com o ambiente virtual ativo, execute `python -m unittest -v`. Os testes usam imagens sintéticas e dispensam acesso à internet.

Referência de estudo — [Duck Hunt JS da UniPDS](https://github.com/unipds-engenharia-de-ia-aplicada/engenharia-de-software-com-ia-aplicada/tree/main/modulo01-fundamentos-de-ia-e-llms-para-programadores/exemplo-02-vencendo-qualquer-jogo/DuckHunt-JS-parte02).

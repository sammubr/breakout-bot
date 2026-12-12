from base64 import b64decode
from time import monotonic
from urllib.parse import urlsplit

import cv2
import numpy as np
from playwright.sync_api import Error, sync_playwright

from vision import detect, locate_field, steer

URL = "https://www.google.com/search?q=block+breaker"


def select_field(page):
    return page.evaluate("""
        () => new Promise(resolve => {
            const layer = document.createElement('div');
            layer.style.cssText = 'position:fixed;inset:0;z-index:2147483647;cursor:crosshair;user-select:none;background:#0002';
            const box = document.createElement('div');
            box.style.cssText = 'position:absolute;outline:2px solid cyan';
            layer.append(box);
            const hint = document.createElement('div');
            hint.textContent = 'Arraste para marcar o campo inteiro, sem o placar';
            hint.style.cssText = 'background:black;color:white;text-align:center;padding:8px';
            layer.append(hint);
            (document.querySelector('dialog[open]') || document.body).append(layer);
            layer.onpointerdown = start => {
                layer.setPointerCapture(start.pointerId);
                const rect = e => ({
                    x: Math.min(start.clientX, e.clientX),
                    y: Math.min(start.clientY, e.clientY),
                    width: Math.abs(start.clientX - e.clientX),
                    height: Math.abs(start.clientY - e.clientY)
                });
                layer.onpointermove = e => {
                    const {x, y, width, height} = rect(e);
                    Object.assign(box.style, {left:x+'px', top:y+'px',
                        width:width+'px', height:height+'px'});
                };
                layer.onpointerup = e => {
                    const field = rect(e);
                    if (field.width < 100 || field.height < 100) return;
                    layer.remove();
                    resolve(field);
                };
            };
        })
    """)


def frames(page):
    """Recebe os quadros do Chrome sem alterar a área de renderização."""
    width, height = page.evaluate("() => [innerWidth, innerHeight]")
    session = page.context.new_cdp_session(page)
    pending = []
    session.on("Page.screencastFrame", pending.append)
    session.send("Page.startScreencast", {
        "format": "jpeg", "quality": 85, "maxWidth": width, "maxHeight": height,
    })
    try:
        while not page.is_closed() and urlsplit(page.url).path == "/search":
            if not pending:
                page.wait_for_timeout(5)
                continue

            # Confirma todos os quadros recebidos e processa apenas o mais recente.
            batch = pending.copy()
            pending.clear()
            for event in batch:
                session.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})
            data = b64decode(batch[-1]["data"])
            image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            if image.shape[:2] != (height, width):
                image = cv2.resize(image, (width, height))
            yield image
    finally:
        if not page.is_closed():
            session.send("Page.stopScreencast")
            session.detach()


def find_field(page, image):
    field = locate_field(image)
    if field:
        print("Campo encontrado automaticamente.")
        return field
    print("Campo não encontrado. Arraste sobre o jogo para marcar a área, sem o placar.")
    return select_field(page)


def ready_ball(paddle, balls):
    if paddle:
        x, y, width, _ = paddle
        for ball in balls:
            if abs(ball.x - (x + width / 2)) < ball.radius and 0 < y - ball.y < 3 * ball.radius:
                return ball
    return None


def play(page):
    stream = frames(page)
    field = None
    previous = []
    held = None
    launched = False
    next_report = 0
    start_x = None
    pressed_at = 0
    try:
        for image in stream:
            if field is None:
                field = find_field(page, image)
                x, y = field["x"], field["y"]
                w, h = field["width"], field["height"]
            frame = image[y:y + h, x:x + w]
            paddle, balls = detect(frame)
            now = monotonic()
            ball = ready_ball(paddle, balls)
            if ball and not launched:
                page.mouse.click(field["x"] + ball.x, field["y"] + ball.y)
                print("Bola na raquete. Clique de lançamento enviado.")
                launched = True
                continue

            direction = steer(paddle, balls, previous, frame.shape[1])
            previous = balls
            if direction != held:
                if held:
                    page.keyboard.up(held)
                held = direction
                if held:
                    page.keyboard.down(held)
                    pressed_at = now
                    start_x = paddle[0]

            if now >= next_report:
                if not paddle:
                    print("Raquete não encontrada. Verifique se o campo inteiro está visível.")
                elif not balls:
                    print("Raquete encontrada. Procurando a bola...")
                elif held and now - pressed_at > 0.4 and abs(paddle[0] - start_x) < 2:
                    print("A raquete não respondeu às setas. Clique no jogo para dar foco.")
                else:
                    command = {None: "soltas", "ArrowLeft": "esquerda", "ArrowRight": "direita"}
                    print(f"Raquete x={paddle[0]} | Bolas={len(balls)} | Setas={command[held]}")
                next_report = now + 1
    finally:
        if held and not page.is_closed():
            page.keyboard.up(held)
        stream.close()


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=False, chromium_sandbox=True)
        page = browser.new_page(no_viewport=True)
        try:
            page.goto(URL, wait_until="domcontentloaded")
            input("Abra o jogo em Jogar. Antes de lançar a bola, volte aqui e aperte Enter. ")
            page.bring_to_front()
            print("Procurando o campo...")
            play(page)
        except Error:
            if not page.is_closed() and browser.is_connected():
                raise
        finally:
            browser.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass

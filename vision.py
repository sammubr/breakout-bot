from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class Ball:
    x: float
    y: float
    radius: float


def locate_field(image):
    """Encontra o fundo do jogo no desktop e descarta o placar superior."""
    mask = cv2.inRange(image, (27, 20, 24), (37, 29, 33))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        x, y, w, h = cv2.boundingRect(contour)
        if w < 150 or not 0.8 < h / w < 1.8:
            continue
        header = round(h * 0.09)
        paddle, _ = detect(image[y + header:y + h, x:x + w])
        if paddle:
            return dict(x=x, y=y + header, width=w, height=h - header)
    return None


def detect(frame):
    """Localiza a raquete branca e os discos claros ou coloridos no campo."""
    height, width = frame.shape[:2]
    white = cv2.inRange(frame, (195, 195, 195), (255, 255, 255))
    contours, _ = cv2.findContours(white, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    paddles = [
        (x, y, w, h)
        for x, y, w, h in map(cv2.boundingRect, contours)
        if y > height * 0.65 and 0.08 * width < w < 0.6 * width and w >= 3 * h
    ]
    if not paddles:
        return None, []

    paddle = max(paddles, key=lambda box: box[2])
    field = frame[:paddle[1]]
    bright = cv2.bitwise_not(cv2.inRange(field, (0, 0, 0), (145, 145, 145)))
    contours, _ = cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    balls = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if not (0.018 * width < w < 0.085 * width and 0.78 < w / h < 1.28):
            continue
        if 0.52 < cv2.contourArea(contour) / (w * h) < 0.9:
            balls.append(Ball(x + w / 2, y + h / 2, w / 2))
    return paddle, balls


def landing(x, dx, dy, distance, radius, width):
    """Reflete a trajetória nas paredes, descontando o raio da bola."""
    span = width - 2 * radius
    projected = x - radius + dx * distance / dy
    return radius + span - abs(projected % (2 * span) - span)


def steer(paddle, balls, previous, width):
    if not balls:
        return None
    left, top, size, _ = paddle
    # Sem movimento confirmado, acompanha a bola mais baixa.
    target = max(balls, key=lambda ball: ball.y).x
    earliest = float("inf")
    for ball in balls:
        if not previous:
            break
        old = min(previous, key=lambda p: np.hypot(ball.x - p.x, ball.y - p.y))
        dx, dy = ball.x - old.x, ball.y - old.y
        if dy <= 0 or np.hypot(dx, dy) > width * 0.22:
            continue
        distance = max(0, top - ball.radius - ball.y)
        if distance / dy < earliest:
            earliest = distance / dy
            target = landing(ball.x, dx, dy, distance, ball.radius, width)

    error = target - (left + size / 2)
    if abs(error) < size * 0.2:
        return None
    return "ArrowRight" if error > 0 else "ArrowLeft"

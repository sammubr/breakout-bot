import unittest

import cv2
import numpy as np

from vision import Ball, detect, landing, locate_field, steer


def scene():
    frame = np.zeros((600, 400, 3), dtype=np.uint8)
    cv2.rectangle(frame, (160, 550), (240, 560), (255, 255, 255), -1)
    cv2.rectangle(frame, (30, 50), (100, 80), (30, 70, 200), -1)
    return frame


class VisionTests(unittest.TestCase):
    def test_locate_field_excludes_lives(self):
        page = np.zeros((700, 900, 3), dtype=np.uint8)
        field = page[100:600, 200:700]
        field[:] = (31, 24, 28)
        for x in (25, 50, 75):
            cv2.circle(field, (x, 25), 10, (255, 255, 255), -1)
        cv2.rectangle(field, (200, 460), (300, 470), (255, 255, 255), -1)
        cv2.circle(field, (440, 300), 10, (255, 255, 255), -1)
        box = locate_field(page)
        self.assertEqual(box, dict(x=200, y=145, width=500, height=455))
        paddle, balls = detect(page[145:600, 200:700])
        self.assertEqual(len(balls), 1)
        self.assertEqual(steer(paddle, balls, [], 500), "ArrowRight")

    def test_no_field(self):
        self.assertIsNone(locate_field(np.zeros((600, 800, 3), dtype=np.uint8)))

    def test_reflections(self):
        self.assertEqual(landing(350, 1, 1, 80, 10, 400), 350)
        self.assertEqual(landing(50, -1, 1, 80, 10, 400), 50)
        self.assertEqual(landing(100, 1, 1, 760, 10, 400), 100)

    def test_no_ball_or_paddle(self):
        self.assertEqual(detect(scene())[1], [])
        frame = scene()
        frame[500:] = 0
        cv2.circle(frame, (300, 300), 10, (255, 255, 255), -1)
        self.assertEqual(detect(frame), (None, []))

    def test_prioritizes_descending_ball(self):
        frame = scene()
        cv2.circle(frame, (280, 400), 10, (10, 20, 200), -1)
        cv2.circle(frame, (80, 480), 10, (255, 255, 255), -1)
        self.assertEqual(len(detect(frame)[1]), 2)
        previous = [Ball(280, 390, 10), Ball(80, 490, 10)]
        self.assertEqual(steer(*detect(frame), previous, 400), "ArrowRight")

    def test_anticipates_crossing(self):
        frame = scene()
        cv2.circle(frame, (240, 400), 10, (255, 255, 255), -1)
        self.assertEqual(steer(*detect(frame), [Ball(250, 390, 10)], 400), "ArrowLeft")

    def test_aligned(self):
        frame = scene()
        cv2.circle(frame, (200, 400), 10, (255, 255, 255), -1)
        self.assertIsNone(steer(*detect(frame), [], 400))

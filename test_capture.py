import unittest
from base64 import b64encode
from unittest.mock import Mock, call

import cv2
import numpy as np

from bot import frames


class CaptureTests(unittest.TestCase):
    def test_latest_frame_and_cleanup(self):
        page = Mock(url="https://www.google.com/search?q=block+breaker")
        page.is_closed.return_value = False
        page.evaluate.return_value = (120, 80)
        session = page.context.new_cdp_session.return_value

        def emit_frames(event, receive):
            self.assertEqual(event, "Page.screencastFrame")
            for index, color in enumerate((0, 255)):
                image = np.full((160, 240, 3), color, np.uint8)
                data = cv2.imencode(".jpg", image)[1]
                receive({"sessionId": index, "data": b64encode(data)})

        session.on.side_effect = emit_frames
        stream = frames(page)
        image = next(stream)
        stream.close()

        self.assertEqual(image.shape, (80, 120, 3))
        self.assertTrue(np.all(image == 255))
        page.screenshot.assert_not_called()
        session.send.assert_has_calls([
            call("Page.screencastFrameAck", {"sessionId": 0}),
            call("Page.screencastFrameAck", {"sessionId": 1}),
            call("Page.stopScreencast"),
        ])
        session.detach.assert_called_once()

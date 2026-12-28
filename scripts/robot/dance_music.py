"""The song of a dance on the robot's speaker, together with the moves; the mic is off until the dance is over.

The robot starts a dance LEAD_IN_S after our dance program got the motors (dance.cpp). The song (song.wav beside the
dance's policy, 16 kHz mono) begins at the first moment of the dance. It is sent to the speaker service a little ahead,
piece by piece: when the dance stops early, the song stops too, within about a second.
"""

from __future__ import annotations

import base64
import json
import os
import threading
import time
import urllib.request
import wave
from pathlib import Path

LEAD_IN_S = 3.0  # dance.cpp: kSettle + kMove + kHold
ROBOT_LATE_S = 0.03  # the robot's arms are this much behind the wanted motion (runs of 2026-12-28)
SPEAKER_LATE_S = float(os.environ.get("G1_SPEAKER_LATE_S", "0.40"))  # from sending to hearing, seen by the mic's echo canceller
NEWS_LATE_S = 0.05  # the switch program tells its state every 0.1 s
AHEAD_S, PIECE_S = 0.5, 0.25
STREAM = "mouth-dance"  # the speaker never shortens streams named mouth*, and background music waits for them
DANCES_DIR = Path(os.environ.get("G1_DANCES_DIR") or Path(__file__).resolve().parent / "dances")
SPEAKER_URL = (os.environ.get("G1_SPEAKER_URL") or "http://127.0.0.1:8085").rstrip("/")
MIC_URL = (os.environ.get("G1_MIC_URL") or "http://127.0.0.1:8087").rstrip("/")
MIC_OFF_NOTE = Path(os.environ.get("G1_MIC_OFF_NOTE") or Path.home() / ".g1-controller-robot/mic_off_for_dance")


def call(url: str, body: dict | None = None, timeout: float = 2.0) -> dict:
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as answer:
        return json.loads(answer.read() or b"{}")


class DanceMusic:
    def __init__(self, dancing) -> None:
        self.dancing = dancing  # () -> bool: does the dance still have the robot
        self.note = ""

    def started(self, dance: str, at: float) -> None:
        """The dance got the robot; at = time.monotonic() of that news."""
        threading.Thread(target=self._run, args=(dance, at - NEWS_LATE_S), name="dance-music", daemon=True).start()

    def after_restart(self) -> None:
        """The controller was restarted in the middle of a dance: the mic must not stay off."""
        if MIC_OFF_NOTE.exists() and not self.dancing():
            self._mic_on()

    def _run(self, dance: str, began: float) -> None:
        self.note = ""
        off = self._mic_off()
        try:
            self._play(DANCES_DIR / dance / "song.wav", began + LEAD_IN_S + ROBOT_LATE_S - SPEAKER_LATE_S)
            while self.dancing():
                time.sleep(0.1)
            time.sleep(0.6)  # what the speaker still has
        except Exception as exc:
            self._say(f"no music: {exc}")
            while self.dancing():
                time.sleep(0.1)
        finally:
            if off:
                self._mic_on()

    def _play(self, path: Path, start: float) -> None:
        """Send the song so that its first sample leaves at start (time.monotonic())."""
        if not path.exists():
            return self._say(f"no song for this dance ({path})")
        with wave.open(str(path)) as song:
            rate, channels = song.getframerate(), song.getnchannels()
            piece, sent = int(rate * PIECE_S), 0
            while pcm := song.readframes(piece):
                due = start + max(0.0, sent / rate - AHEAD_S)
                while (left := due - time.monotonic()) > 0:
                    if not self.dancing():
                        return
                    time.sleep(min(left, 0.05))
                if not self.dancing():
                    return
                if sent == 0 and left < -0.1:
                    self._say(f"music {-left:.2f} s late")
                body = {"sample_rate": rate, "channels": channels, "stream_id": STREAM, "pcm_base64": base64.b64encode(pcm).decode()}
                call(SPEAKER_URL + "/pcm", body)
                sent += piece

    def _mic_off(self) -> bool:
        """True: we switched it off and must switch it on again. A mic that is off already stays off."""
        try:
            if call(MIC_URL + "/health").get("muted"):
                return MIC_OFF_NOTE.exists()
            MIC_OFF_NOTE.parent.mkdir(parents=True, exist_ok=True)
            MIC_OFF_NOTE.touch()
            call(MIC_URL + "/mute", {"on": True})
            return True
        except Exception as exc:
            self._say(f"mic not switched off: {exc}")
            return MIC_OFF_NOTE.exists()

    def _mic_on(self) -> None:
        for _ in range(10):
            try:
                call(MIC_URL + "/mute", {"on": False})
                MIC_OFF_NOTE.unlink(missing_ok=True)
                return
            except Exception as exc:
                self._say(f"mic not switched on again: {exc}")
                time.sleep(1.0)

    def _say(self, note: str) -> None:
        self.note = note
        print(f"[dance music] {note}", flush=True)

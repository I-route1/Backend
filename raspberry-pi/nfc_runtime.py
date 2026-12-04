"""Shared PN532 configuration and one-event-per-card-presentation handling."""
import os
from pathlib import Path


def load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def create_reader():
    import board
    import busio
    from digitalio import DigitalInOut
    from adafruit_pn532.spi import PN532_SPI

    gpio = int(os.getenv("NFC_CS_GPIO", "5"))
    if gpio in (7, 8, 9, 10, 11):
        raise ValueError("NFC_CS_GPIO must use a free GPIO, such as 5; SPI0 owns GPIO7–11")
    pin = getattr(board, f"D{gpio}", None)
    if pin is None:
        raise ValueError(f"Unsupported NFC_CS_GPIO: {gpio}")
    spi = busio.SPI(board.SCK, board.MOSI, board.MISO)
    return PN532_SPI(spi, DigitalInOut(pin), debug=False)


class CardPresence:
    """Require a stable removal before the same card can produce another event."""

    def __init__(self, release_seconds=0.75, cooldown_seconds=3.0):
        self.release_seconds = release_seconds
        self.cooldown_seconds = cooldown_seconds
        self.last_uid = None
        self.last_seen = 0.0
        self.accepted_at = {}

    def accept(self, uid, now):
        if uid is None:
            if now - self.last_seen >= self.release_seconds:
                self.last_uid = None
            return False
        self.last_seen = now
        if uid == self.last_uid:
            return False
        self.last_uid = uid
        previous = self.accepted_at.get(uid)
        if previous is not None and now - previous < self.cooldown_seconds:
            return False
        self.accepted_at[uid] = now
        return True

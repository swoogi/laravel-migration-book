import argparse
import struct
import wave
from pathlib import Path


SAMPLE_RATE = 16_000
DURATION_SECONDS = 8
PERIOD = 40


def write_tone(path):
    frames = bytearray()
    for index in range(SAMPLE_RATE * DURATION_SECONDS):
        step = index % PERIOD
        sample = (PERIOD // 4 - abs(step - PERIOD // 2)) * 500
        frames.extend(struct.pack("<h", sample))

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(SAMPLE_RATE)
        audio.writeframes(frames)


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic WAV fixture.")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_tone(args.output)


if __name__ == "__main__":
    main()

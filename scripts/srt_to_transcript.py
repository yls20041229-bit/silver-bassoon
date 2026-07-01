import argparse
import json
import re
from pathlib import Path


TIME_RE = re.compile(
    r"(?P<sh>\d{2}):(?P<sm>\d{2}):(?P<ss>\d{2}),(?P<sms>\d{3})"
    r"\s+-->\s+"
    r"(?P<eh>\d{2}):(?P<em>\d{2}):(?P<es>\d{2}),(?P<ems>\d{3})"
)


def seconds(hours: str, minutes: str, whole: str, millis: str) -> float:
    return int(hours) * 3600 + int(minutes) * 60 + int(whole) + int(millis) / 1000


def parse_srt(path: Path) -> list[dict]:
    content = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    cues = []
    for block in re.split(r"\n\s*\n", content.strip()):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) < 3:
            continue
        match = TIME_RE.fullmatch(lines[1])
        if not match:
            continue
        groups = match.groupdict()
        cues.append(
            {
                "id": f"w{len(cues)}",
                "text": "".join(lines[2:]),
                "start": seconds(groups["sh"], groups["sm"], groups["ss"], groups["sms"]),
                "end": seconds(groups["eh"], groups["em"], groups["es"], groups["ems"]),
            }
        )
    if not cues:
        raise ValueError(f"No SRT cues found in {path}")
    return cues


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(
        json.dumps(parse_srt(args.input), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()

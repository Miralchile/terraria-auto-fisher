import csv
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Catch:
    id: int
    group: str
    zh: str
    en: str


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).replace("’", "'").casefold()
    return "".join(text.split())


with Path(__file__).with_name("catches.csv").open(encoding="utf-8", newline="") as file:
    CATCHES = tuple(
        Catch(int(row["id"]), row["group"], row["zh"], row["en"]) for row in csv.DictReader(file)
    )

GROUPS = {
    group: tuple(c for c in CATCHES if c.group == group)
    for group in dict.fromkeys(c.group for c in CATCHES)
}
BY_NAME = {normalize(name): c for c in CATCHES for name in (c.zh, c.en)}
DEFAULT_IDS = frozenset(c.id for c in GROUPS["宝匣"] + GROUPS["任务鱼"])


def identify(text: str) -> Catch | None:
    # The pickup label can end in a stack size. Preserve the entire name.
    return BY_NAME.get(re.sub(r"\([0-9]+\)$", "", normalize(text)))

"""junta2.py, unchanged, without the jobs that only return maps (p1-onh-i*, the people of MS3SEG): their rows hold no decision and no name of a tool. Same arguments as junta2.py."""
import sys
from pathlib import Path

text = (Path(__file__).parent / "junta2.py").read_text(encoding="utf-8"); old = 'd.name.startswith("p1-onh-")'; assert text.count(old) == 1
exec(compile(text.replace(old, old + ' and not d.name.startswith("p1-onh-i")'), "junta2.py", "exec"), {"__name__": "__main__"})

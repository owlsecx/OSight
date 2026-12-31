from __future__ import annotations

import sys

from .colours import C, color

def clear() -> None:
    if sys.stdout.isatty():
        print("\033[H\033[2J\033[3J", end="", flush=True)


def pause() -> None:
    input(color("\n  [↩] Press Enter to return to main menu…", C.YELLOW))


SEP = color("─" * 62, C.CYAN)


def _ok(msg: str)   -> None: print(f"  {color('[✔]', C.GREEN)}   {color(msg, C.WHITE)}")
def _warn(msg: str) -> None: print(f"  {color('[!]', C.ORANGE)}  {color(msg, C.YELLOW)}")
def _err(msg: str)  -> None: print(f"  {color('[✘]', C.RED)}   {color(msg, C.RED)}")
def _info(msg: str) -> None: print(f"  {color('[*]', C.CYAN)}   {color(msg, C.DIM + C.WHITE)}")
def _prompt(msg: str, prompt_color: str = C.CYAN) -> str:
    """Styled input helper; Ctrl+D ends the program."""
    return input(color(f"  [»] {msg}", prompt_color)).strip()

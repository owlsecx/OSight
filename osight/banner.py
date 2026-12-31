from __future__ import annotations

from .constants import VERSION
from .colours import C, color
from .ui import SEP, clear

def banner() -> None:
    clear()
    print(color(r"""
  ██████╗ ███████╗██╗ ██████╗ ██╗  ██╗████████╗
 ██╔═══██╗██╔════╝██║██╔════╝ ██║  ██║╚══██╔══╝
 ██║   ██║███████╗██║██║  ███╗███████║   ██║
 ██║   ██║╚════██║██║██║   ██║██╔══██║   ██║
 ╚██████╔╝███████║██║╚██████╔╝██║  ██║   ██║
  ╚═════╝ ╚══════╝╚═╝ ╚═════╝ ╚═╝  ╚═╝   ╚═╝""", C.CYAN))
    print(color("  OSight", C.MAGENTA) +
          color("  —  Endpoint Visibility & SQL Query Engine  " + VERSION, C.WHITE))
    print(color("  khaled.s.haddad", C.CYAN) +
          color("  ·  owlsec.org", C.DIM + C.CYAN))
    print(SEP)

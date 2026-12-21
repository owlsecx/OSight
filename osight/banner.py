from __future__ import annotations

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
          color("  —  Endpoint Visibility & SQL Query Engine  v1.0", C.WHITE))
    print(color("  khaled.s.haddad", C.CYAN) +
          color("  ·  owlsec.org", C.DIM + C.CYAN))
    print(SEP)

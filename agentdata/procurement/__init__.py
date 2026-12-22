"""procurement domain package — flat provider adapters (one file per source) + faces/cli (0.3.0, seventh package).

PNCP/SECOP passed the admission gate, ruled 2026-10-29. 0.3.111 (E45) adds the developed-economy
procurement sources: Canada's open-data catalogue (ca_opencanada), Finland's Hilma (fi_hilma),
France's BOAMP (fr_boamp) and Norway's DOFFIN (no_doffin). 0.3.117 (E51) adds the United Kingdom's
Contracts Finder (gb_cf — the site's search session, the API's v2 notice detail, the OCDS releases).
"""
from . import br_pncp, ca_opencanada, co_secop, fi_hilma, fr_boamp, gb_cf, no_doffin  # noqa: F401

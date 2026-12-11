"""economy domain package — flat provider adapters (one file per source) + faces/cli.

The eighth domain (0.3.23): the country-level denominator layer — macro indicators, reference
rates, official statistics and the trade mirror. The subject is the country (ISO code), never the
company: these faces emit no company fact and occupy no rec_type; they exist so the other five
domains can normalise against real numbers (TAM denominators, amount conversion, income-band
buyer screens).
"""
from . import (abs, au_aemo, au_nemweb, bis, bls, cbs, comext, ecb, elexon_bmrs, esco,  # noqa: F401
               eurostat, fred, gdelt, ilo_stat, imf_sdmx, oecd_sdmx, ons, statcan, un_comtrade,
               unsd_sdg, wb, who_xmart)
# 0.3.104 E38: au_aemo / au_nemweb (abs < au_* < bis) and elexon_bmrs (ecb < elexon_bmrs < esco) in alphabetical slots.
# 0.3.91: gdelt added in alphabetical slot (fred < gdelt < ilo_stat — 'fr'<'gd'<'il').
# 0.3.95: esco added in alphabetical slot (ecb < esco < eurostat — 'c'<'s') — the EU
# skills/occupations taxonomy search (ec.europa.eu/esco/api; THE HOST LAW in the module).
# 0.3.98 E35: abs (alphabetical head, 'a'<'b'), cbs (bls < cbs < comext), ons + statcan
# (oecd_sdmx < ons < statcan < un_comtrade) — the booklet-764 economy depth four-pack
# (statcan zip-only lane / ons dead-search / abs robots-4xx / cbs case law, in the modules).

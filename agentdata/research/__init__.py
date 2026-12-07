"""research domain package — flat provider adapters (one file per source) + faces/cli (0.2.6 domain reorg).
"""
from . import (ar5iv, biorxiv, crossref, datacite, doaj, econstor, epmc, gb_gtr, hf,  # noqa: F401
               icite, nih_reporter, nsf, openalex, opencitations, unpaywall)
# 0.3.91: econstor added in alphabetical slot (doaj < econstor < epmc — 'do'<'ec'<'ep').

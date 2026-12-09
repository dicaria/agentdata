"""research domain package — flat provider adapters (one file per source) + faces/cli (0.2.6 domain reorg).
"""
from . import (ar5iv, biorxiv, crossref, datacite, doaj, ebi, econstor, epmc,  # noqa: F401
               gb_gtr, hf, icite, nih_reporter, nsf, openalex, opencitations, pubchem,  # noqa: F401
               stackexchange, unpaywall, wikidata)  # noqa: F401
# 0.3.91: econstor added in alphabetical slot (doaj < econstor < epmc — 'do'<'ec'<'ep').
# 0.3.95: stackexchange added in alphabetical slot (opencitations < stackexchange <
# unpaywall — 'o'<'s'<'u') — the /2.3/search/advanced face (THE QUOTA/GZIP/LICENSE LAWS
# in the module).
# 0.3.97 E34: ebi / pubchem / wikidata in alphabetical slots — the entity/compound/
# protein trio (THE ENTITYDATA/PUG-VIEW/TWO-LANE LAWS in the modules; pubmed_eutils
# stays OUT on the robots blanket ban, the E28 negative re-checked 2026-12-08).

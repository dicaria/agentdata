"""training domain package — flat provider adapters (one file per source) + faces/cli.

The tenth local domain (0.3.124 founding, batch E58): the education / skills / qualification cluster
consolidated from company (IPEDS, College Scorecard, DOL Registered Apprenticeship sponsors, Ofqual) and
economy (ESCO search + bulk, France compétences RNCP/RS, O*NET) — seventeen faces, zero renames, only the
domain prefix of the command changed (the us_fmcsa_carriers precedent, 0.3.54). The same domain code also
carries the Hub training.* content tools (registry training, RFC-004): the local faces are the public
reference data, the Hub faces are the hosted training-content library.
"""
from . import esco, eu_esco, fr_rncp, gb_ofqual, us_dapip, us_ipeds, us_onet, us_ra, us_scorecard  # noqa: F401

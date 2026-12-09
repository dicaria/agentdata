"""esg domain package — flat provider adapters (one file per source) + faces/cli (0.2.6 domain reorg).

One domain per package: provider adapters laid flat (one source per file) + faces/cli.
"""
from . import climatetrace, copernicus_cdse, eiti, epa_frs, eutl, gb_environment_agency, met_no, mx_sgm, uk_fhrs  # noqa: F401
# 0.3.53: uk_fhrs added in alphabetical slot (thetis_mrv < uk_fhrs — tail).
# 0.3.54: euasl/paris_mou/thetis_mrv migrated to the transportation domain package (domain founding).
# 0.3.55: mx_sgm added in alphabetical slot (eutl < mx_sgm < uk_fhrs).
# 0.3.100 E36: copernicus_cdse + gb_environment_agency + met_no in alphabetical slots
#         (climatetrace < copernicus_cdse < eiti; eutl < gb_environment_agency < met_no < mx_sgm < uk_fhrs).
#         Naming (command-naming.md §一/§二.1/§三.1): the booklet-765 labels uk_env_agency / met_no_weather
#         were research nicknames — gb_environment_agency (ISO alpha-2 + meta.publisher "Environment Agency"
#         verbatim), met_no + the /weatherapi/ path family in the surface (met_no_weatherapi_*).

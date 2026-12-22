"""esg domain package — flat provider adapters (one file per source) + faces/cli (0.2.6 domain reorg).

One domain per package: provider adapters laid flat (one source per file) + faces/cli.
"""
from . import climatetrace, copernicus_cdse, de_dwd, eiti, epa_frs, eutl, gb_carbon_intensity, \
    gb_environment_agency, gbif, met_no, mx_sgm, uk_fhrs, us_ncei, us_nws  # noqa: F401
# 0.3.105 E39: de_dwd (copernicus_cdse < de_dwd < eiti), gbif (gb_environment_agency < gbif < met_no),
# us_nws (tail) in alphabetical slots — booklet 783 esg fill.
# 0.3.104 E38: gb_carbon_intensity added in alphabetical slot (eutl < gb_carbon_intensity < gb_environment_agency).
# 0.3.53: uk_fhrs added in alphabetical slot (thetis_mrv < uk_fhrs — tail).
# 0.3.54: euasl/paris_mou/thetis_mrv migrated to the transportation domain package (domain founding).
# 0.3.55: mx_sgm added in alphabetical slot (eutl < mx_sgm < uk_fhrs).
# 0.3.100 E36: copernicus_cdse + gb_environment_agency + met_no in alphabetical slots
#         (climatetrace < copernicus_cdse < eiti; eutl < gb_environment_agency < met_no < mx_sgm < uk_fhrs).
#         Naming (command-naming.md §一/§二.1/§三.1): the booklet-765 labels uk_env_agency / met_no_weather
#         were research nicknames — gb_environment_agency (ISO alpha-2 + meta.publisher "Environment Agency"
#         verbatim), met_no + the /weatherapi/ path family in the surface (met_no_weatherapi_*).

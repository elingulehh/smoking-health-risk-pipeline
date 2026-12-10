"""WHO Global Health Observatory indicators ingested by the pipeline.

Exposure = tobacco/smoking prevalence. Outcome = health burden linked to smoking.
To track another indicator, add it here and to transform/seeds/indicators.csv.
"""

EXPOSURE_INDICATORS = {
    "M_Est_tob_curr_std": "Current tobacco use prevalence, age-standardized (%)",
    "M_Est_smk_curr_std": "Current tobacco smoking prevalence, age-standardized (%)",
    "M_Est_smk_daily_std": "Daily tobacco smoking prevalence, age-standardized (%)",
}

OUTCOME_INDICATORS = {
    "NCDMORT3070": "Probability (%) of dying age 30-70 from CVD, cancer, diabetes or chronic respiratory disease",
    "WHS2_131": "Age-standardized NCD mortality rate (per 100 000 population)",
    "WHOSIS_000001": "Life expectancy at birth (years)",
}

INDICATORS = {**EXPOSURE_INDICATORS, **OUTCOME_INDICATORS}

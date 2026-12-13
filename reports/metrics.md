# ScamShield GH evaluation

| Test | Precision | Recall | F1 | n |
|---|---|---|---|---|
| uci_holdout_model | 0.973 | 0.96 | 0.966 | 1115 |
| gh_leave_template_out_model_only | 0.745 | 0.91 | 0.819 | 748 |
| gh_leave_template_out_rules_plus_model | 1.0 | 0.974 | 0.987 | 748 |

## Ghana templates held out one at a time (rules + model)

| Template | Type | n | Result |
|---|---|---|---|
| everyday_chat | ham | 28 | false alarms 0% |
| fake_bank_utility | scam | 42 | caught 100% |
| fake_receipt | scam | 42 | caught 74% |
| family_money_real | ham | 36 | false alarms 0% |
| investment_double | scam | 42 | caught 100% |
| job_fee | scam | 42 | caught 100% |
| legit_business_ad | ham | 120 | false alarms 0% |
| legit_otp | ham | 36 | false alarms 0% |
| legit_promo | ham | 36 | false alarms 0% |
| loan_fee | scam | 42 | caught 100% |
| new_number_family | scam | 42 | caught 100% |
| pin_otp_request | scam | 42 | caught 100% |
| promo_winner | scam | 42 | caught 100% |
| real_receipt | ham | 36 | false alarms 0% |
| reversal_plea | scam | 42 | caught 100% |
| sim_ghanacard | scam | 42 | caught 100% |
| work_school | ham | 36 | false alarms 0% |

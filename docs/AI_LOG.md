# AI usage log

| Date | Tool | Purpose | Files concerned |
|---|---|---|---|
| 30/11/2026 | Claude (Anthropic) | Environment setup help (Docker, WSL, Python)| docs/, requirements.txt |
| 01/12/2026 | Claude (Anthropic) | Checked T1 to T3 against the workshop code, wrote sections 4 to 7 of the validation form, installed test tools | docs/, requirements.txt |
| 27/12/2026 | Claude (Anthropic) | Wrote the pytest API tests for F1 (sign up) and F2 (login), the probe.py reconnaissance script and the defect entries DEF-09 to DEF-12. Tests run and results checked by Cindia (7 passed, 3 xfailed); defects observed on screen and by script by Cindia | tests/api/conftest.py, tests/api/test_f1_signup.py, tests/api/test_f2_login.py, docs/defects.csv |
| 01/01/2027 | Claude (Anthropic) | Wrote the Playwright UI tests for F1 (sign up) and F2 (login) and the ui-tests.yaml workflow. Tests run and checked by Roaa on her Mac (6 passed) | tests/ui/test_ui_auth.py, .github/workflows/ui-tests.yaml |
| 02/01/2027 | Claude (Anthropic) | Wrote the pytest API tests for F5 (shop and orders) and F6 (coupons) and the checks of DEF-01 to DEF-07 and DEF-13. Tests run and checked by Roaa on her Mac (7 passed, 8 xfailed: all suspected defects confirmed) | tests/api/test_f5_shop.py, tests/api/test_f6_coupons.py |
| 02/01/2027 | Claude (Anthropic) | Wrote the pytest API tests for F8 (mechanic service request) and the checks of DEF-08; TC-F8-03 found DEF-14 and DEF-15, then marked xfail. Tests run and checked by Roaa on her Mac (2 passed, 4 xfailed) | tests/api/test_f8_mechanic.py |

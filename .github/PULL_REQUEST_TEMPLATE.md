## Summary / 변경 요약
- Describe the change clearly in 1-3 lines.

## Gate Classification / 게이트 구분
- [ ] `D1 AUTO_PR_MERGE` (only `BRAND.md`, `DESIGN.md`, `README.md`, `dist/**`, or `tests/**`, <= 10 files)
- [ ] `D2_HARD_GATE` (touches `.github/**`, `scripts/**`, compiler/linter source, packaging, license, or `SECURITY.md` — manual review required)

## Local Verification / 로컬 검증
- [ ] `python3 -m unittest discover -s tests -v`
- [ ] `python3 brand_os.py && git diff --exit-code dist/`
- [ ] `python3 brand_lint.py dist/`
- [ ] `python3 scripts/safety_gate.py`

## Rollback / 복구 기준
- `ROLLBACK_SHA`: `<commit sha on main before merge>`

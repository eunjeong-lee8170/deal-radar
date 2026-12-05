"""User-facing text in English (default) and Korean.

Code, logs and comments stay in English; only alert text, card labels and
pipeline step descriptions are translated. Select with `lang = "ko"` in config.toml.
"""
from __future__ import annotations

MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "band.deal": "PRICE DROP",
        "band.unit_deal": "UNIT PRICE DEAL",
        "usual": "usual",
        "per_unit": "{price} / unit",
        "total": "Total {price} · {units} units",
        "tone.great": "Great price",
        "tone.good": "Good price",
        "tone.soso": "Slightly cheaper",
        "tone.usual": "About usual",
        "tone.bad": "More expensive",
        "tone.unknown": "No reference yet",
        "unit.cheaper": "{diff} ({pct}%) below the usual {ref} per unit",
        "unit.same": "About the usual {ref} per unit",
        "unit.dearer": "{diff} above the usual {ref} per unit",
        "unit.no_ref": "No usual per-unit price recorded yet",
        "unit.record": "lowest per-unit price in 90 days",
        "unit.to_limit": "{diff} more to reach the alert price {limit}",
        "gauge.now": "now {price}",
        "gauge.low": "low {price}",
        "gauge.limit": "alert {price}",
        "gauge.ref": "usual {price}",
        "detail.usual": "90-day average {usual} · 90-day low {low}",
        "detail.record": "New 90-day low",
        "detail.elsewhere": "Cheapest elsewhere {price} ({seller})",
        "detail.recheck": "Re-checked just now: {price} at {seller}",
        "detail.resale": "Resale estimate {profit} (market {market})",
        "detail.ai": "AI check: {text}",
        "chart.title": "90-day lowest price",
        "chart.avg": "avg {price}",
        "chart.low": "low {price}",
        "chart.now": "now {price}",
        "step.exclude": "Exclusion words",
        "step.rules": "Discount rules",
        "step.unit": "Per-unit price",
        "step.crosscheck": "Cross-check other stores",
        "step.reverify": "Live re-check & seller filter",
        "step.resale": "Resale profit",
        "step.ai": "AI sanity check",
        "ok.exclude": "no refurbished / used / open-box words",
        "no.exclude": "excluded word: '{word}'",
        "ok.rules": "{rule}: {pct}% below the 90-day average {usual}",
        "ok.rules_record": "{rule}: new 90-day low, {pct}% below average",
        "no.rules": "{rule}: only {pct}% below the 90-day average (needs {need}%)",
        "no.rules_cheap": "{rule}: usual price {usual} is below the minimum {min}",
        "no.history": "no price history or watchlist reference to compare with",
        "ok.unit": "{units} units → {unit} per unit, {msg}",
        "no.unit": "{units} units → {unit} per unit, {msg}",
        "no.units": "could not read the unit count from the title",
        "ok.crosscheck": "no cheaper offer for the same product",
        "ok.crosscheck_min": "cheapest elsewhere is {price} ({seller})",
        "no.crosscheck": "cheaper elsewhere: {price} at {seller}",
        "skip.reverify": "the source gave no live seller list",
        "ok.reverify": "still {price} at {seller}",
        "no.reverify_gone": "listed {listed} is gone; cheapest trustworthy seller now {price}",
        "no.reverify_none": "no trustworthy seller has it now",
        "no.suspect": "suspicious seller {seller} {price}: {why}",
        "why.words": "listing text contains '{word}'",
        "why.alone": "{pct}% below other sellers ({ref}) with no seller near that price",
        "skip.resale": "not checked for this category",
        "ok.resale": "estimated profit {profit} (market {market})",
        "no.resale": "estimated profit {profit} is below {min} (market {market})",
        "skip.ai": "no API key configured",
        "ok.ai": "{reason}",
        "no.ai": "{reason}",
        "rule.premium": "Premium brand",
        "rule.laptop": "Laptop",
        "rule.pc_parts": "PC part",
        "rule.general": "General",
        "health.title": "deal-radar daily status",
        "health.body": "Checked {checked} candidates · {alerts} alerts · {errors} errors",
        "ai.warn": "AI check failed {n} times in a row: {err}",
    },
    "ko": {
        "band.deal": "특가",
        "band.unit_deal": "단위 가격 특가",
        "usual": "평소",
        "per_unit": "1개 {price}",
        "total": "총 {price} · {units}개",
        "tone.great": "아주 싸요",
        "tone.good": "싸요",
        "tone.soso": "조금 싸요",
        "tone.usual": "평소와 비슷해요",
        "tone.bad": "비싸요",
        "tone.unknown": "비교 기록 부족",
        "unit.cheaper": "평소 1개 {ref}보다 {diff}({pct}%) 쌈",
        "unit.same": "평소 1개 {ref}과 거의 같음",
        "unit.dearer": "평소 1개 {ref}보다 {diff} 비쌈",
        "unit.no_ref": "평소 1개 가격 기록이 아직 없어요",
        "unit.record": "최근 90일 1개 가격 최저",
        "unit.to_limit": "알림 기준 {limit}까지 {diff} 더",
        "gauge.now": "지금 {price}",
        "gauge.low": "최저 {price}",
        "gauge.limit": "기준 {price}",
        "gauge.ref": "평소 {price}",
        "detail.usual": "90일 평균 {usual} · 90일 최저 {low}",
        "detail.record": "90일 최저가 갱신",
        "detail.elsewhere": "다른 곳 최저 {price} ({seller})",
        "detail.recheck": "방금 다시 확인: {seller} {price}",
        "detail.resale": "되팔기 예상 수익 {profit} (시세 {market})",
        "detail.ai": "AI 확인: {text}",
        "chart.title": "최근 90일 최저가",
        "chart.avg": "평균 {price}",
        "chart.low": "최저 {price}",
        "chart.now": "지금 {price}",
        "step.exclude": "제외 단어",
        "step.rules": "할인 기준",
        "step.unit": "단위 가격",
        "step.crosscheck": "다른 쇼핑몰 비교",
        "step.reverify": "가격 재확인·판매자 확인",
        "step.resale": "되팔기 수익",
        "step.ai": "AI 확인",
        "ok.exclude": "리퍼·중고·개봉 단어 없음",
        "no.exclude": "제외 단어 '{word}'",
        "ok.rules": "{rule}: 90일 평균 {usual}보다 {pct}% 쌈",
        "ok.rules_record": "{rule}: 90일 최저가 갱신, 평균보다 {pct}% 쌈",
        "no.rules": "{rule}: 90일 평균보다 {pct}%만 쌈 (기준 {need}%)",
        "no.rules_cheap": "{rule}: 평소가 {usual}이 최소 {min}보다 낮음",
        "no.history": "비교할 가격 기록이나 관심 목록 기준가가 없음",
        "ok.unit": "{units}개 → 1개 {unit}, {msg}",
        "no.unit": "{units}개 → 1개 {unit}, {msg}",
        "no.units": "상품명에서 개수를 읽지 못함",
        "ok.crosscheck": "같은 상품이 더 싼 곳 없음",
        "ok.crosscheck_min": "다른 곳 최저 {price} ({seller})",
        "no.crosscheck": "다른 곳이 더 쌈: {seller} {price}",
        "skip.reverify": "출처가 판매처 목록을 주지 않음",
        "ok.reverify": "{seller}에서 아직 {price}",
        "no.reverify_gone": "목록 가격 {listed}은 사라짐, 지금 믿을 만한 최저 {price}",
        "no.reverify_none": "지금 믿을 만한 판매처가 없음",
        "no.suspect": "의심 판매자 {seller} {price}: {why}",
        "why.words": "상품명에 '{word}'",
        "why.alone": "다른 판매처({ref})보다 {pct}% 싼데 비슷한 가격의 다른 판매처가 없음",
        "skip.resale": "이 품목은 확인 안 함",
        "ok.resale": "예상 수익 {profit} (시세 {market})",
        "no.resale": "예상 수익 {profit}이 기준 {min}보다 적음 (시세 {market})",
        "skip.ai": "API 키 없음",
        "ok.ai": "{reason}",
        "no.ai": "{reason}",
        "rule.premium": "프리미엄 브랜드",
        "rule.laptop": "노트북",
        "rule.pc_parts": "PC 부품",
        "rule.general": "일반",
        "health.title": "deal-radar 오늘 상태",
        "health.body": "후보 {checked}개 확인 · 알림 {alerts}건 · 오류 {errors}회",
        "ai.warn": "AI 확인이 연속 {n}번 실패: {err}",
    },
}

CURRENCY = {"KRW": ("₩", 0), "USD": ("$", 2), "EUR": ("€", 2), "JPY": ("¥", 0)}


class Translator:
    def __init__(self, lang: str = "en", currency: str = "KRW") -> None:
        self.lang = lang if lang in MESSAGES else "en"
        self.symbol, self.decimals = CURRENCY.get(currency, (currency + " ", 0))

    def __call__(self, key: str, **kw: object) -> str:
        text = MESSAGES[self.lang].get(key) or MESSAGES["en"].get(key) or key
        return text.format(**kw)

    def round(self, value: float) -> float | int:
        """Round to the currency's precision: ₩332 for KRW, $0.33 for USD."""
        return round(value, self.decimals) if self.decimals else round(value)

    def tidy(self, value: float) -> float | int:
        """Rounder figure for averages: ₩2,397,900 rather than ₩2,397,867 (only for large whole-unit amounts)."""
        if not self.decimals and abs(value) >= 10_000:
            return round(value, -2)
        return self.round(value)

    def money(self, value: float | int | None) -> str:
        if value is None:
            return "–"
        sign = "-" if value < 0 else ""
        return f"{sign}{self.symbol}{abs(value):,.{self.decimals}f}"

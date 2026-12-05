"""The judging pipeline: one candidate in, one Decision (with every step explained) out.

    exclusion words → discount rules / per-unit price → cross-check other stores
    → live re-check + suspicious-seller filter → resale profit → optional AI check → alert

Each step either passes, rejects (and stops the pipeline) or is skipped. The steps are
kept on the Decision so demo mode and logs can show *why* something was or wasn't sent.
"""
from __future__ import annotations

from typing import Protocol

from .config import Settings
from .engine import crosscheck, resale, rules, suspect, unit_price
from .engine.matching import same_product
from .i18n import Translator
from .models import Candidate, Decision, Offer, Step


class Verifier(Protocol):
    def check(self, candidate: Candidate, decision: Decision) -> tuple[bool | None, str]: ...


REVERIFY_TOLERANCE = 1.03   # the listed price may be up to 3% off the live price


def _reject(d: Decision, step: Step) -> Decision:
    d.steps.append(step)
    d.alert, d.kind, d.reason = False, "rejected", f"{step.name}: {step.detail}"
    return d


def watch_reference(candidate: Candidate, settings: Settings) -> int | None:
    """Usual price from the watchlist, for sources (like RSS) that carry no price history."""
    for w in settings.watchlist:
        if same_product(candidate.title, w.name):
            return w.usual_price
    return None


def _why(s: suspect.Suspect, t: Translator) -> str:
    if s.code == "words":
        return t("why.words", word=s.word)
    return t("why.alone", pct=s.pct, ref=t.money(s.reference))


def evaluate(c: Candidate, settings: Settings, t: Translator, verifier: Verifier | None = None) -> Decision:
    d = Decision(alert=False, kind="rejected", reason="")
    cfg = settings.rules

    # 1. exclusion words (refurbished, used, open box ...)
    word = rules.excluded_word(c.title, cfg.exclude_words)
    if word:
        return _reject(d, Step(t("step.exclude"), False, t("no.exclude", word=word)))
    d.steps.append(Step(t("step.exclude"), True, t("ok.exclude")))

    # 2a. consumables: judge the price per unit, never the bundle total
    crule = rules.consumable_rule(c.title, cfg)
    if crule:
        units = unit_price.parse_units(c.title)
        if not units:
            return _reject(d, Step(t("step.unit"), False, t("no.units")))
        view = unit_price.assess(c.price, units, crule.reference_unit_price, crule.min_discount, c.unit_low)
        d.unit, d.rule = view, crule.name
        msg = unit_message(view, t)
        detail = t("ok.unit" if unit_price.is_alert_tone(view) else "no.unit",
                   units=units, unit=t.money(t.round(view.unit_price)), msg=msg)
        if not unit_price.is_alert_tone(view):
            return _reject(d, Step(t("step.unit"), False, detail))
        d.steps.append(Step(t("step.unit"), True, detail))
        d.kind, d.discount = "unit_deal", (view.pct or 0) / 100
    # 2b. everything else: discount against the 90-day average (or the watchlist price)
    else:
        usual, low = rules.baseline(c.history)
        usual = usual or watch_reference(c, settings)
        r = rules.judge(c.title, c.price, usual, low, cfg)
        d.rule, d.usual, d.low, d.discount, d.record_low = r.rule, r.usual, r.low, r.discount, r.record_low
        rule_name = t(f"rule.{r.rule}")
        if not r.usual:
            return _reject(d, Step(t("step.rules"), False, t("no.history")))
        if r.usual < r.min_usual:
            return _reject(d, Step(t("step.rules"), False, t("no.rules_cheap", rule=rule_name,
                                                             usual=t.money(r.usual), min=t.money(r.min_usual))))
        pct = round(r.discount * 100)
        if not r.passed:
            return _reject(d, Step(t("step.rules"), False,
                                   t("no.rules", rule=rule_name, pct=pct, need=round(r.need * 100))))
        key = "ok.rules_record" if r.record_low and r.discount < r.need else "ok.rules"
        d.steps.append(Step(t("step.rules"), True, t(key, rule=rule_name, pct=pct, usual=t.money(r.usual))))
        d.kind = "deal"

    # 3. cross-check: same product cheaper at another store?
    cc = crosscheck.cross_check(c, c.elsewhere)
    d.other_min = cc.cheapest
    if not cc.ok and cc.cheapest:
        return _reject(d, Step(t("step.crosscheck"), False,
                               t("no.crosscheck", price=t.money(cc.cheapest.price), seller=cc.cheapest.seller)))
    d.steps.append(Step(t("step.crosscheck"), True,
                        t("ok.crosscheck_min", price=t.money(cc.cheapest.price), seller=cc.cheapest.seller)
                        if cc.cheapest else t("ok.crosscheck")))

    # 4. live re-check of the seller list, dropping bait listings first
    if c.live_offers is None:
        d.steps.append(Step(t("step.reverify"), None, t("skip.reverify")))
    else:
        strict = c.category in settings.suspect.categories
        clean, suspects = suspect.split_offers(c.live_offers, settings.suspect) if strict else (c.live_offers, [])
        bait = [s for s in suspects if s.offer.price <= c.price * 1.02]
        if bait:
            s = bait[0]
            return _reject(d, Step(t("step.reverify"), False, t("no.suspect", seller=s.offer.seller,
                                                                 price=t.money(s.offer.price), why=_why(s, t))))
        if not clean:
            return _reject(d, Step(t("step.reverify"), False, t("no.reverify_none")))
        best: Offer = min(clean, key=lambda o: o.price)
        if best.price > c.price * REVERIFY_TOLERANCE:
            return _reject(d, Step(t("step.reverify"), False,
                                   t("no.reverify_gone", listed=t.money(c.price), price=t.money(best.price))))
        d.seller = best.seller
        d.steps.append(Step(t("step.reverify"), True, t("ok.reverify", price=t.money(best.price), seller=best.seller)))

    # 5. resale profit (only for categories you would resell)
    if c.category in settings.resale.categories and d.kind == "deal":
        market = resale.market_price(c.market_price, d.usual, cc.cheapest.price if cc.cheapest else None,
                                     d.rule, settings.resale)
        if market:
            est = resale.estimate(c.price, market, settings.resale)
            d.resale = est
            args = dict(profit=t.money(est.profit), market=t.money(est.market), min=t.money(settings.resale.min_profit))
            if est.profit < settings.resale.min_profit:
                return _reject(d, Step(t("step.resale"), False, t("no.resale", **args)))
            d.steps.append(Step(t("step.resale"), True, t("ok.resale", **args)))
    else:
        d.steps.append(Step(t("step.resale"), None, t("skip.resale")))

    # 6. optional AI sanity check
    if verifier is None:
        d.steps.append(Step(t("step.ai"), None, t("skip.ai")))
    else:
        ok, why = verifier.check(c, d)
        if ok is False:
            return _reject(d, Step(t("step.ai"), False, t("no.ai", reason=why)))
        d.steps.append(Step(t("step.ai"), ok, t("ok.ai", reason=why) if ok else why))

    d.alert, d.reason = True, d.steps[1].detail
    return d


def unit_message(view, t: Translator) -> str:
    """One-line explanation of a per-unit price, e.g. '53 (16%) below the usual 330 per unit'."""
    if view.reference is None:
        return t("unit.no_ref")
    unit, ref = t.round(view.unit_price), t.round(view.reference)
    diff = ref - unit
    if view.pct is not None and view.pct >= 2:
        msg = t("unit.cheaper", diff=t.money(diff), pct=view.pct, ref=t.money(ref))
    elif diff >= 0:
        msg = t("unit.same", ref=t.money(ref))
    else:
        msg = t("unit.dearer", diff=t.money(-diff), ref=t.money(ref))
    if view.tone == "great":
        msg += " · " + t("unit.record")
    elif view.tone == "soso" and view.limit:
        msg += " · " + t("unit.to_limit", diff=t.money(t.round(unit - view.limit)), limit=t.money(t.round(view.limit)))
    return msg

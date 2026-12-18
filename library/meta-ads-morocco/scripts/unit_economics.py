#!/usr/bin/env python3
"""
Unit economics for Moroccan Meta ads, in MAD.

Four models, because "a purchase" means different things:
  cod       order form now, cash at the door later (confirmation + delivery losses)
  whatsapp  click-to-WhatsApp chat, then a COD order
  leadgen   lead form or call request for a service, closed by a person
  prepaid   card payment on the site

The output answers one question: what is the most I can pay Meta per RESULT
(the event the ad set optimizes for) and still make money?

Examples
  python3 unit_economics.py cod --price 249 --cogs 70 --shipping 35 --return-cost 20 \
      --confirm-rate 0.60 --delivery-rate 0.75
  python3 unit_economics.py whatsapp --price 249 --cogs 70 --shipping 35 --return-cost 20 \
      --chat-to-order 0.25 --confirm-rate 0.9 --delivery-rate 0.8
  python3 unit_economics.py leadgen --deal-value 6000 --margin 0.5 --qualify-rate 0.4 --close-rate 0.25
  python3 unit_economics.py prepaid --price 400 --cogs 150 --shipping 35 --fee-rate 0.03
Add --json for machine output. Add --profit-share 0.35 to change how much of
the break-even you want to keep as profit (default 0.35).
"""
import argparse
import json
import sys


def _rate(name, v):
    if not 0 < v <= 1:
        sys.exit(f"error: --{name} must be a rate between 0 and 1 (got {v}). 60% is 0.60.")
    return v


def cod(a):
    c = _rate("confirm-rate", a.confirm_rate)
    d = _rate("delivery-rate", a.delivery_rate)
    aov = a.price * a.units_per_order + a.upsell_value
    margin_delivered = aov - a.cogs * a.units_per_order - a.shipping - a.packaging - aov * a.cod_fee_rate
    # per order-form lead
    delivered_per_lead = c * d
    returned_per_lead = c * (1 - d)
    value_per_lead = (delivered_per_lead * margin_delivered
                      - returned_per_lead * a.return_cost
                      - a.confirm_cost)
    be_per_delivered = value_per_lead / delivered_per_lead if delivered_per_lead else 0
    return {
        "model": "cod",
        "result_event": "order form submitted (Lead or Purchase event on the thank-you step)",
        "inputs": {"aov": round(aov, 2), "confirm_rate": c, "delivery_rate": d},
        "margin_per_delivered_order": round(margin_delivered, 2),
        "delivered_orders_per_100_results": round(delivered_per_lead * 100, 1),
        "returned_parcels_per_100_results": round(returned_per_lead * 100, 1),
        "breakeven_cost_per_result": round(value_per_lead, 2),
        "breakeven_cost_per_delivered_order": round(be_per_delivered, 2),
        "sensitivity": _cod_sensitivity(a, c, d, margin_delivered),
    }


def _cod_sensitivity(a, c, d, margin):
    """Break-even cost per result if confirmation or delivery moves by 10 points."""
    out = {}
    for label, cc, dd in [("confirm -10pts", c - 0.10, d), ("confirm +10pts", c + 0.10, d),
                          ("delivery -10pts", c, d - 0.10), ("delivery +10pts", c, d + 0.10)]:
        cc, dd = min(max(cc, 0.01), 1), min(max(dd, 0.01), 1)
        out[label] = round(cc * dd * margin - cc * (1 - dd) * a.return_cost - a.confirm_cost, 2)
    return out


def whatsapp(a):
    k = _rate("chat-to-order", a.chat_to_order)
    base = cod(a)
    per_chat = k * base["breakeven_cost_per_result"] - a.chat_cost
    base.update({
        "model": "whatsapp",
        "result_event": "messaging conversation started",
        "chat_to_order_rate": k,
        "breakeven_cost_per_order": base["breakeven_cost_per_result"],
        "breakeven_cost_per_result": round(per_chat, 2),
        "breakeven_cost_per_delivered_order": round(
            per_chat / (k * base["delivered_orders_per_100_results"] / 100), 2),
        "delivered_orders_per_100_results": round(k * base["delivered_orders_per_100_results"], 1),
        "returned_parcels_per_100_results": round(k * base["returned_parcels_per_100_results"], 1),
    })
    base.pop("sensitivity", None)
    return base


def leadgen(a):
    q = _rate("qualify-rate", a.qualify_rate)
    cl = _rate("close-rate", a.close_rate)
    m = _rate("margin", a.margin)
    profit_per_deal = a.deal_value * m
    per_lead = q * cl * profit_per_deal - a.handling_cost
    return {
        "model": "leadgen",
        "result_event": "lead (instant form or site form)",
        "profit_per_closed_deal": round(profit_per_deal, 2),
        "deals_per_100_results": round(q * cl * 100, 1),
        "breakeven_cost_per_result": round(per_lead, 2),
        "breakeven_cost_per_qualified_lead": round(cl * profit_per_deal - a.handling_cost / q, 2),
    }


def prepaid(a):
    aov = a.price * a.units_per_order + a.upsell_value
    margin = aov - a.cogs * a.units_per_order - a.shipping - a.packaging - aov * a.fee_rate
    margin_after_refunds = margin * (1 - a.refund_rate) - a.refund_rate * a.return_cost
    return {
        "model": "prepaid",
        "result_event": "paid purchase",
        "inputs": {"aov": round(aov, 2)},
        "margin_per_order": round(margin, 2),
        "breakeven_cost_per_result": round(margin_after_refunds, 2),
        "breakeven_roas": round(aov / margin_after_refunds, 2) if margin_after_refunds > 0 else None,
    }


def finish(r, profit_share):
    be = r["breakeven_cost_per_result"]
    r["profit_share_kept"] = profit_share
    r["target_cost_per_result"] = round(be * (1 - profit_share), 2) if be > 0 else 0
    r["viable"] = be > 0
    notes = []
    if be <= 0:
        notes.append("Break-even is zero or negative: no ad can make this profitable. Fix price, "
                     "cost, confirmation or delivery before spending.")
    elif be < 15:
        notes.append("Break-even cost per result is very low (under 15 MAD). Expect most tests "
                     "to fail; raise order value (bundle, upsell) or improve confirmation first.")
    if r["model"] in ("cod", "whatsapp") and r.get("inputs", {}).get("delivery_rate", 1) < 0.6:
        notes.append("Delivery rate under 60%: returns are eating the margin. Tighten "
                     "confirmation calls and delivery zones before scaling.")
    r["notes"] = notes
    return r


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="model", required=True)

    def common(sp, product=True):
        sp.add_argument("--profit-share", type=float, default=0.35,
                        help="share of break-even kept as profit (default 0.35)")
        sp.add_argument("--json", action="store_true")
        if product:
            sp.add_argument("--price", type=float, required=True, help="selling price per unit, MAD")
            sp.add_argument("--cogs", type=float, required=True, help="product cost per unit, MAD")
            sp.add_argument("--units-per-order", type=float, default=1.0)
            sp.add_argument("--upsell-value", type=float, default=0.0, help="average extra revenue per order")
            sp.add_argument("--shipping", type=float, default=0.0, help="delivery fee you pay per delivered parcel")
            sp.add_argument("--packaging", type=float, default=0.0)
            sp.add_argument("--return-cost", type=float, default=0.0, help="what a refused/returned parcel costs you")

    s = sub.add_parser("cod"); common(s)
    s.add_argument("--confirm-rate", type=float, required=True, help="confirmed orders / order forms")
    s.add_argument("--delivery-rate", type=float, required=True, help="delivered and paid / confirmed")
    s.add_argument("--confirm-cost", type=float, default=0.0, help="call-centre cost per order form")
    s.add_argument("--cod-fee-rate", type=float, default=0.0, help="carrier COD commission as a rate of order value")

    s = sub.add_parser("whatsapp"); common(s)
    s.add_argument("--chat-to-order", type=float, required=True, help="orders / conversations started")
    s.add_argument("--confirm-rate", type=float, default=0.95, help="orders still valid at dispatch")
    s.add_argument("--delivery-rate", type=float, required=True)
    s.add_argument("--confirm-cost", type=float, default=0.0)
    s.add_argument("--chat-cost", type=float, default=0.0, help="agent time cost per conversation")
    s.add_argument("--cod-fee-rate", type=float, default=0.0)

    s = sub.add_parser("leadgen"); common(s, product=False)
    s.add_argument("--deal-value", type=float, required=True, help="average revenue per closed deal, MAD")
    s.add_argument("--margin", type=float, required=True, help="profit rate on a deal, 0-1")
    s.add_argument("--qualify-rate", type=float, required=True, help="reachable + qualified leads / leads")
    s.add_argument("--close-rate", type=float, required=True, help="closed deals / qualified leads")
    s.add_argument("--handling-cost", type=float, default=0.0, help="sales time cost per lead")

    s = sub.add_parser("prepaid"); common(s)
    s.add_argument("--fee-rate", type=float, default=0.0, help="payment gateway fee rate")
    s.add_argument("--refund-rate", type=float, default=0.0)

    a = p.parse_args()
    if not 0 <= a.profit_share < 1:
        sys.exit("error: --profit-share must be between 0 and 1")
    r = finish({"cod": cod, "whatsapp": whatsapp, "leadgen": leadgen, "prepaid": prepaid}[a.model](a),
               a.profit_share)

    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
        return
    print(f"\nUNIT ECONOMICS ({r['model']})  all amounts in MAD")
    print("-" * 62)
    for k, v in r.items():
        if k in ("notes", "sensitivity", "inputs", "model"):
            continue
        print(f"  {k.replace('_', ' '):42s} {v}")
    if r.get("sensitivity"):
        print("\n  Break-even cost per result if rates move:")
        for k, v in r["sensitivity"].items():
            print(f"    {k:20s} {v}")
    for n in r["notes"]:
        print(f"\n  ! {n}")
    print()


if __name__ == "__main__":
    main()

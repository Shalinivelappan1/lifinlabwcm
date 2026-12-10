"""
Working Capital Management · Dr. Shalini Velappan, IIM Tiruchirappalli

Operating cycle = RM days + WIP days + FG days + Debtor days
Cash cycle = Operating cycle − Creditor days
"""
import re as _re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

NAVY, ORG, GRN, RED, GREY, GOLD = "#213F9A", "#B05C1A", "#1E7A45", "#B23A48", "#5B6075", "#E0A800"

st.set_page_config(page_title="Working Capital Management", page_icon="🔄", layout="wide")
st.markdown(f"""
<style>
h1, h2, h3 {{ color: {NAVY}; }}
div[data-testid="stMetricValue"] {{ color: {NAVY}; }}
</style>""", unsafe_allow_html=True)

STICKY_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Patrick+Hand&display=swap');
.sticky {font-family:'Patrick Hand','Comic Sans MS','Segoe Print',cursive; font-size:1.22rem; line-height:1.35;
  color:#2b2b2b; padding:14px 18px 16px 18px; margin:10px 6px 16px 6px; border-radius:3px;
  box-shadow:3px 5px 10px rgba(0,0,0,0.18); position:relative;}
.sticky:before {content:''; position:absolute; top:-9px; left:50%; width:70px; height:18px; margin-left:-35px;
  background:rgba(255,255,255,0.55); box-shadow:0 1px 2px rgba(0,0,0,0.12); transform:rotate(-2deg);}
.s-yel {background:#FFF59D; transform:rotate(-1deg);}
.s-pink {background:#F8BBD0; transform:rotate(1.2deg);}
.s-blue {background:#BBDEFB; transform:rotate(-0.8deg);}
.s-grn {background:#C8E6C9; transform:rotate(0.9deg);}
.s-org {background:#FFE0B2; transform:rotate(-1.3deg);}
.s-big {font-size:1.35rem;}
.pin-title {font-family:'Patrick Hand',cursive; font-size:1.5rem; color:#213F9A; margin:4px 0 0 4px;}
.vis {text-align:center; margin:6px 0 4px 0;}
.vis svg {max-width:100%; height:auto;}
</style>"""


def sticky(text, color="yel", big=False):
    text = _re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    st.markdown(f"<div class='sticky s-{color}{' s-big' if big else ''}'>{text}</div>", unsafe_allow_html=True)


def sticky_md(text, color="yel"):
    sticky(text.replace("\n\n", "<br><br>"), color, big=True)


def svg(s):
    st.markdown(f"<div class='vis'>{s}</div>", unsafe_allow_html=True)


def pin(title):
    st.markdown(f"<div class='pin-title'>📌 {title}</div>", unsafe_allow_html=True)


def trail(items):
    cols_ = st.columns(len(items))
    for k, (txt, col) in enumerate(items):
        with cols_[k]:
            sticky(txt, col)


def rs(v, d=2):
    s = f"{v:,.{d}f}"
    if d and s.endswith("0" * d):
        s = s[:-(d + 1)]
    return "₹" + s




def stepper(key, steps):
    n = st.session_state.get(key, 0)
    for i in range(min(n, len(steps))):
        sticky(f"<b>Step {i + 1}.</b> {steps[i]}", ["blue", "grn", "pink", "yel"][i % 4])
    c1, c2, c3 = st.columns([1, 1, 4])
    if n < len(steps):
        if c1.button("Show next step", key=key + "_n"):
            st.session_state[key] = n + 1; st.rerun()
        if c2.button("Show all", key=key + "_a"):
            st.session_state[key] = len(steps); st.rerun()
    elif c1.button("Hide solution", key=key + "_r"):
        st.session_state[key] = 0; st.rerun()


def checker(key, label, correct, tol, unit=""):
    v = st.number_input(label, value=None, step=0.01, format="%.2f", key=key, placeholder="Your answer")
    if v is not None:
        if abs(v - correct) <= tol:
            st.success(f"Correct: {correct:,.2f}{unit}")
        else:
            st.error("Not yet. Try again, or reveal the steps below.")




def rsi(v, d=0):
    """Indian digit grouping: 12,34,567"""
    neg = v < 0; v = abs(v)
    s = f"{v:.{d}f}"
    whole, _, frac = s.partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        whole = ",".join(parts + [tail])
    out = whole + ("." + frac if frac else "")
    return ("−" if neg else "") + "₹" + out


# ================================================================== engines
def cycle(rm, wip, fg, debt, rm_cons, prod_cost, cogs, sales, cred_days, D=360):
    d = dict(rm=rm / rm_cons * D, wip=wip / prod_cost * D, fg=fg / cogs * D, debt=debt / sales * D)
    d["oc"] = d["rm"] + d["wip"] + d["fg"] + d["debt"]
    d["cc"] = d["oc"] - cred_days
    d["cycles"] = D / d["cc"] if d["cc"] > 0 else float("nan")
    d["wc_cycle"] = cogs * d["cc"] / D
    d["creditors"] = rm_cons * cred_days / D
    d["wc_items"] = rm + wip + fg + debt - d["creditors"]
    return d


def project(p):
    """Two-year projected P&L and working capital statement (Madura-style)."""
    cap = p["cap"]
    fixed = p["fixed"] * cap; dep = p["dep"] * cap
    sell_var = p["sell"] * p["sell_var"]; sell_fixed = p["sell"] * (1 - p["sell_var"]) * cap
    out = []; open_units = 0; open_val = 0.0; open_cash = 0.0; open_rm = 0.0
    for y in range(2):
        q, s = p["prod"][y], p["sales"][y]
        mat = p["mat"] * q; lab = p["lab"] * q
        prod_cost = mat + lab + fixed + dep
        prod_cash = prod_cost - dep
        close_units = open_units + q - s
        close_val = close_units * prod_cost / q          # FIFO: closing from this year's output
        close_cash = close_units * prod_cash / q
        cogs = open_val + prod_cost - close_val
        cogs_cash = open_cash + prod_cash - close_cash
        rev = s * p["price"]
        selling = sell_var * s + sell_fixed
        profit = rev - cogs - selling
        rm_stock = mat * p["rm_m"] / 12
        purchases = mat + rm_stock - open_rm
        fg_stock = close_val if p["fg_basis"] == "total" else close_cash
        debt_base = rev if p["debt_basis"] == "sales" else (cogs if p["fg_basis"] == "total" else cogs_cash) + selling
        debtors = debt_base * p["debt_m"] / 12
        cash_exp = lab + fixed + selling
        cr_rm = purchases * p["cr_m"] / 12
        cr_exp = cash_exp * p["crx_m"] / 12
        ca = rm_stock + fg_stock + debtors + p["cash"]
        cl = cr_rm + cr_exp
        out.append(dict(q=q, s=s, rev=rev, mat=mat, lab=lab, fixed=fixed, dep=dep, prod_cost=prod_cost, unit=prod_cost / q,
                        open_val=open_val, close_units=close_units, close_val=close_val, cogs=cogs, selling=selling, profit=profit,
                        rm_stock=rm_stock, purchases=purchases, fg_stock=fg_stock, debtors=debtors, cash=p["cash"], ca=ca,
                        cr_rm=cr_rm, cash_exp=cash_exp, cr_exp=cr_exp, cl=cl, nwc=ca - cl))
        open_units, open_val, open_cash, open_rm = close_units, close_val, close_cash, rm_stock
    return out


MADURA = dict(cap=24000, price=200, mat=80, lab=40, fixed=20, dep=10, sell=10, sell_var=0.8, prod=[15000, 20000], sales=[14000, 18000],
              rm_m=3, debt_m=1, cr_m=2, crx_m=1, cash=20000, fg_basis="total", debt_basis="sales")
ABCL = dict(rm=320, wip=350, fg=260, debt=480, rm_cons=4400, prod_cost=10000, cogs=10500, sales=16000, cred_days=16)


# ================================================================== visuals
def fig_cycle(d, cred_days, title="The operating cycle"):
    segs = [("Raw material", d["rm"], "#213F9A"), ("Work in progress", d["wip"], "#4F6BC4"), ("Finished goods", d["fg"], "#B05C1A"), ("Debtors", d["debt"], "#1E7A45")]
    fig = go.Figure()
    x0 = 0
    for name, v, c in segs:
        fig.add_trace(go.Bar(y=["Operating cycle"], x=[v], base=x0, orientation="h", marker_color=c, name=f"{name}: {v:.1f} days",
                             text=f"{name}<br>{v:.1f} d", textposition="inside", insidetextanchor="middle"))
        x0 += v
    fig.add_trace(go.Bar(y=["Supplier credit"], x=[cred_days], base=0, orientation="h", marker_color="#B23A48", name=f"Creditors: {cred_days:.1f} days",
                         text=f"Suppliers wait<br>{cred_days:.1f} d", textposition="inside"))
    fig.add_trace(go.Bar(y=["Cash cycle"], x=[max(d["cc"], 0)], base=cred_days, orientation="h", marker_color="#E0A800", name=f"Cash cycle: {d['cc']:.1f} days",
                         text=f"Your money is stuck<br>{d['cc']:.1f} d", textposition="inside"))
    fig.update_layout(barmode="overlay", height=300, margin=dict(l=10, r=10, t=40, b=10), title=title,
                      xaxis_title="Days", yaxis=dict(categoryorder="array", categoryarray=["Cash cycle", "Supplier credit", "Operating cycle"]),
                      legend=dict(orientation="h", y=-0.35), font=dict(size=14))
    return fig


def cycle_svg():
    return """<svg viewBox="0 0 720 260" xmlns="http://www.w3.org/2000/svg" font-family="Arial" font-size="15" style="max-width:640px">
<circle cx="360" cy="130" r="95" fill="none" stroke="#C9D1EA" stroke-width="16"/>
<g text-anchor="middle" font-weight="bold">
<rect x="300" y="8" width="120" height="40" rx="8" fill="#213F9A"/><text x="360" y="33" fill="#fff">💵 Cash</text>
<rect x="470" y="70" width="150" height="40" rx="8" fill="#4F6BC4"/><text x="545" y="95" fill="#fff">📦 Raw material</text>
<rect x="470" y="160" width="150" height="40" rx="8" fill="#7B8FD0"/><text x="545" y="185" fill="#fff">⚙️ Work in progress</text>
<rect x="285" y="212" width="150" height="40" rx="8" fill="#B05C1A"/><text x="360" y="237" fill="#fff">👕 Finished goods</text>
<rect x="100" y="115" width="150" height="40" rx="8" fill="#1E7A45"/><text x="175" y="140" fill="#fff">🧾 Debtors</text>
</g>
<g fill="#5B6075" font-size="13" text-anchor="middle">
<text x="470" y="52">buy</text><text x="600" y="140">make</text><text x="470" y="222">finish</text><text x="235" y="205">sell on credit</text><text x="225" y="75">collect</text>
</g></svg>"""


def financing_fig(fa=1000, perm=400, peak=700):
    t = np.linspace(0, 24, 200)
    temp = (peak - perm) * (0.5 + 0.5 * np.sin(t / 24 * 4 * np.pi))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=t, y=[fa] * len(t), fill="tozeroy", name="Fixed assets", line=dict(color="#213F9A")))
    fig.add_trace(go.Scatter(x=t, y=[fa + perm] * len(t), fill="tonexty", name="Permanent working capital", line=dict(color="#1E7A45")))
    fig.add_trace(go.Scatter(x=t, y=fa + perm + temp, fill="tonexty", name="Temporary (seasonal) working capital", line=dict(color="#B05C1A")))
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=30, b=10), xaxis_title="Months", yaxis_title="₹ crore", legend=dict(orientation="h", y=-0.3), font=dict(size=14))
    return fig


# ================================================================== concepts
KAVERI = dict(rm=300, wip=120, fg=250, debt=1350, rm_cons=3600, prod_cost=7200, cogs=7500, sales=10800, cred_days=30)

CONCEPTS = [
 dict(t="1 · What is working capital?",
      say="Working capital is the money tied up in running the business day to day: stock, bills customers haven't paid yet, and cash. "
          "**Gross working capital** = current assets. **Net working capital** = current assets − current liabilities (what you owe suppliers and others in the short run).",
      ex="Kaveri Kurtis's current assets: yarn and fabric ₹300, kurtas being stitched ₹120, finished kurtas ₹250, money owed by retail chains ₹1,350, cash ₹80. "
         "Total **₹2,100 lakh**. It owes fabric suppliers ₹300 and has a short-term bank loan of ₹400: current liabilities **₹700 lakh**.",
      an="A tea stall's working capital is the milk, tea leaves and sugar in the shop, the money regular customers owe on their monthly 'account', and the change in the cash box, minus what it owes the milkman.",
      ind="Supermarkets often sell goods before they've paid suppliers, so their net working capital can be very small or even negative. Garment makers selling to large retailers wait months to be paid, so theirs is large.",
      trap="Working capital is not 'cash'. Look at Kaveri: ₹2,100 lakh of current assets, but only ₹80 lakh is cash. Most of it is stuck in unpaid bills.",
      latex=[r"\text{Gross WC} = \text{Current assets}", r"\text{Net WC} = \text{Current assets} - \text{Current liabilities}"],
      q="Using Kaveri Kurtis's numbers (current assets **₹2,100 lakh**, current liabilities **₹700 lakh**), find (a) net working capital and (b) the current ratio.",
      chk=("(a) Net working capital (₹ lakh)", 1400, 0.5),
      steps=["Net WC = CA − CL = 2,100 − 700 = **₹1,400 lakh**.", "Current ratio = CA ÷ CL = 2,100 ÷ 700 = **3.0**.",
             "Comfortable on paper, but ₹1,350 lakh of the ₹2,100 lakh is money retail chains haven't paid yet. That's where the next ideas go."]),
 dict(t="2 · The operating cycle",
      say="Cash goes round a loop: **buy raw material → make it (work in progress) → finished goods → sell on credit (debtors) → collect cash**. "
          "The **operating cycle** is how many days that loop takes. Each stage = average balance ÷ the yearly flow through it × 360.",
      ex="Kaveri buys yarn and fabric, stitches kurtas, ships them to retail chains, and waits to be paid. In a year it uses fabric worth ₹3,600 lakh, its production cost is ₹7,200 lakh, cost of goods sold ₹7,500 lakh and sales ₹10,800 lakh.",
      an="A tailor buys cloth (raw material), stitches it (work in progress), hangs the shirt in the shop (finished goods), sells to a customer who pays next month (debtors). Only then is the cash back.",
      ind="A garment exporter that buys fabric months ahead and waits for overseas buyers to pay has a long cycle; a vegetable vendor buying in the morning and selling by evening has a cycle of about one day.",
      trap="Use the right denominator for each stage: raw material ÷ **consumption**, WIP ÷ **production cost**, finished goods ÷ **cost of goods sold**, debtors ÷ **sales**. Dividing everything by sales is the commonest error.",
      latex=[r"\text{RM days} = \frac{\text{Avg RM stock}}{\text{RM consumption}}\times 360 \qquad \text{WIP days} = \frac{\text{Avg WIP}}{\text{Production cost}}\times 360",
             r"\text{FG days} = \frac{\text{Avg FG stock}}{\text{COGS}}\times 360 \qquad \text{Debtor days} = \frac{\text{Avg debtors}}{\text{Sales}}\times 360",
             r"\text{Operating cycle (OC)} = \underbrace{\text{RM} + \text{WIP} + \text{FG days}}_{\text{DIO}} + \underbrace{\text{Debtor days}}_{\text{DSO}}"],
      q="Find Kaveri Kurtis's operating cycle (₹ lakh, 360 days). Average stocks: fabric **300**, WIP **120**, finished kurtas **250**; debtors **1,350**. Yearly: fabric used **3,600**, production cost **7,200**, cost of goods sold **7,500**, sales **10,800**.",
      chk=("Operating cycle (days)", 93, 0.05),
      steps=["Fabric (RM) days = 300 ÷ 3,600 × 360 = **30**.", "WIP days = 120 ÷ 7,200 × 360 = **6**.",
             "Finished-goods days = 250 ÷ 7,500 × 360 = **12**.", "Debtor days = 1,350 ÷ 10,800 × 360 = **45**.",
             "Operating cycle = 30 + 6 + 12 + 45 = **93 days**. Half of it is just waiting for retail chains to pay."]),
 dict(t="3 · The cash (net operating) cycle",
      say="Suppliers usually give credit, so the firm doesn't pay for material on day 1. The **cash cycle** is the part of the operating cycle the firm must finance itself: **operating cycle − creditor days**.",
      ex="Kaveri's fabric mills give it credit: on average Kaveri owes them ₹300 lakh against ₹3,600 lakh of fabric a year.",
      an="If the tailor's cloth merchant lets him pay in 30 days, the tailor's own money is stuck only for the rest of the loop.",
      ind="Large retailers that collect cash at the counter and pay suppliers in 30–60 days can have a cash cycle near zero or negative: suppliers finance their stock. Kaveri is on the other side of that deal.",
      trap="Creditor days are measured against **purchases** (or consumption, if purchases aren't given), not sales.",
      latex=[r"\text{DPO (creditor days)} = \frac{\text{Avg creditors}}{\text{Purchases}}\times 360", r"\text{CCC} = \text{DIO} + \text{DSO} - \text{DPO} = \text{OC} - \text{DPO}"],
      q="Kaveri's operating cycle is **93 days**. Average creditors are **₹300 lakh** on fabric of **₹3,600 lakh** a year. Find the creditor days, the cash cycle and the number of cycles a year.",
      chk=("Cash cycle (days)", 63, 0.05),
      steps=["Creditor days = 300 ÷ 3,600 × 360 = **30 days**.", "Cash cycle = 93 − 30 = **63 days**.",
             "Cycles a year = 360 ÷ 63 = **5.71**. Kaveri's own money is stuck for about two months at a time."]),
 dict(t="4 · How much working capital is needed?",
      say="Two common methods. **(a) Cash-cycle method:** working capital = yearly operating cost × cash cycle ÷ 360. **(b) Item-by-item method:** add up each current asset, subtract current liabilities.",
      ex="Kaveri spends ₹7,500 lakh a year on cost of goods sold, and its cash cycle is 63 days.",
      an="If a shop spends ₹1 lakh a day on running costs and its money is stuck for 45 days, it needs about ₹45 lakh tied up at any time.",
      ind="Banks use the item-by-item (holding-period) approach when they assess a borrower's working capital limit.",
      trap="The two methods rarely match: method (a) values everything at cost; method (b) uses balances as recorded (debtors at sales value). State which you use.",
      latex=[r"\text{WC} = \text{Annual operating cost}\times\frac{\text{Cash cycle}}{360}", r"\text{WC} = \sum \text{Current assets} - \sum \text{Current liabilities}"],
      q="Estimate Kaveri's working capital need (a) by the cash-cycle method (cost of goods sold **₹7,500 lakh**, cash cycle **63 days**) and (b) item by item (stocks 300 + 120 + 250, debtors 1,350, creditors 300).",
      chk=("(a) Cash-cycle method (₹ lakh)", 1312.5, 0.5),
      steps=["Cost per day = 7,500 ÷ 360 = **₹20.83 lakh**.", "(a) Working capital = 7,500 × 63 ÷ 360 = **₹1,312.5 lakh**.",
             "(b) Item by item = 300 + 120 + 250 + 1,350 − 300 = **₹1,720 lakh**.",
             "Why the gap? In (b), debtors are at **sales value** (₹1,350 lakh includes Kaveri's profit margin); in (a), everything is at **cost**."]),
 dict(t="5 · The projected working capital statement",
      say="For a new plan, estimate each item: **raw material** (months of consumption), **WIP**, **finished goods** (months of production cost), **debtors** (months of sales), **cash**; less **creditors** for material (months of purchases) and for expenses (months of cash expenses).",
      ex="Next year Kaveri adds a new festive line. Fabric used rises to ₹4,800 lakh; it plans to hold **1 month** of fabric at the year-end (it holds ₹300 lakh today), and the mills give **1 month's** credit.",
      an="It's a shopping list for cash: how much of each item the business must carry at the year-end, minus what others carry for it.",
      ind="This is exactly what a bank asks for when a firm applies for a cash-credit limit.",
      trap="Two classic slips: (1) **purchases ≠ consumption**: purchases = consumption + closing stock − opening stock; (2) **depreciation is not a cash expense**, so leave it out of creditors for expenses.",
      latex=[r"\text{Purchases} = \text{Consumption} + \text{Closing RM} - \text{Opening RM}", r"\text{Creditors} = \text{Purchases}\times\frac{\text{months}}{12}"],
      q="Kaveri next year: fabric used **₹4,800 lakh**; closing fabric stock = **1 month** of consumption; opening stock **₹300 lakh**; mills give **1 month's** credit on purchases. Find (a) closing stock, (b) purchases and (c) creditors.",
      chk=("(b) Purchases (₹ lakh)", 4900, 0.5),
      steps=["(a) Closing fabric stock = 4,800 ÷ 12 = **₹400 lakh**.",
             "(b) Purchases = consumption + closing − opening = 4,800 + 400 − 300 = **₹4,900 lakh**.",
             "(c) Creditors = 4,900 ÷ 12 = **₹408.33 lakh**.",
             "Using consumption (₹4,800) would understate creditors: Kaveri buys more than it uses because it's building stock for growth."]),
 dict(t="6 · Financing working capital",
      say="Some working capital is needed all year (**permanent**); some only in the busy season (**temporary**). "
          "**Matching (hedging):** finance permanent needs long-term, temporary needs short-term. **Conservative:** long-term funds for some temporary needs too: safer, costlier. **Aggressive:** short-term funds for some permanent needs: cheaper, riskier.",
      ex="Kaveri's sales spike before Diwali and the wedding season. Its fixed assets (factory, machines) are ₹2,000 lakh. Current assets never fall below ₹1,500 lakh and peak at ₹2,600 lakh in September–October.",
      an="Your monthly rent is permanent: pay it from salary. Diwali shopping is temporary: a short-term advance is fine. Paying rent with a credit card every month is the aggressive approach.",
      ind="Indian firms typically fund working capital with bank cash-credit and working-capital loans; the permanent part is expected to come from long-term funds (the borrower's own 'margin').",
      trap="Short-term borrowing is cheaper but must be rolled over; if the bank refuses at the wrong time, a profitable firm can still fail.",
      latex=[r"\text{Matching: long-term funds} = \text{Fixed assets} + \text{Permanent WC}", r"\text{Short-term funds (at peak)} = \text{Temporary WC}"],
      q="Kaveri: fixed assets **₹2,000 lakh**; current assets never below **₹1,500 lakh**, peak **₹2,600 lakh**. Under the matching approach, how much long-term finance does it need, and how much short-term at the peak?",
      chk=("Long-term finance (₹ lakh)", 3500, 0.5),
      steps=["Permanent WC = the minimum = **₹1,500 lakh**; temporary WC at the peak = 2,600 − 1,500 = **₹1,100 lakh**.",
             "Long-term funds = 2,000 + 1,500 = **₹3,500 lakh**.",
             "Short-term funds at the peak = **₹1,100 lakh** (a festive-season bank limit), repaid as retailers pay after Diwali."]),
 dict(t="7 · Liquidity vs profitability",
      say="More stock and easier credit help sales and safety, but every rupee tied up costs interest. **Cutting days from the cycle frees cash.** Freed cash = daily sales (or cost) × days saved.",
      ex="Kaveri's biggest problem is the 45 days retail chains take to pay. It offers a small early-payment discount to bring that down to 30 days.",
      an="Collecting rent a week earlier every month doesn't raise the rent, but you have the money a week sooner, every month, for ever.",
      ind="MSMEs often complain when large buyers stretch payments, because the MSME then finances the buyer's working capital.",
      trap="Squeezing customers or suppliers too hard can cost sales. The goal is the right cycle, not the shortest; compare the cash freed with the discount's cost.",
      latex=[r"\text{Cash freed} = \frac{\text{Annual sales}}{360}\times\text{Days saved}", r"\text{Annual saving} = \text{Cash freed}\times\text{Interest rate}"],
      q="Kaveri's sales are **₹10,800 lakh** a year. Debtor days fall from **45 to 30**. Using 360 days, how much cash is freed, and what's the yearly saving at **11%** interest?",
      chk=("Cash freed (₹ lakh)", 450, 0.5),
      steps=["Sales per day = 10,800 ÷ 360 = **₹30 lakh**.", "Cash freed = 30 × 15 days = **₹450 lakh**, released once.",
             "Saving = 450 × 11% = **₹49.5 lakh a year**. If the early-payment discount costs less than that, it's worth offering."]),
]


def kaveri_card():
    sticky("👗 <b>Meet Kaveri Kurtis Pvt Ltd</b>, a kurta maker in Tiruppur that sells to large retail chains. We'll follow it through every idea. "
           "(All figures ₹ lakh; an illustrative company.)", "yel", big=True)
    df = pd.DataFrame({"Average balances": ["Fabric (raw material) 300", "Kurtas being stitched (WIP) 120", "Finished kurtas 250", "Debtors (retail chains) 1,350", "Cash 80"],
                       "Yearly flows": ["Fabric used 3,600", "Production cost 7,200", "Cost of goods sold 7,500", "Sales 10,800", ""],
                       "Owes": ["Fabric mills (creditors) 300", "Short-term bank loan 400", "", "", ""]})
    st.dataframe(df, hide_index=True, width="stretch")


def concepts_tab():
    pin("Learn the concepts")
    sticky("Working capital is the money a business needs **between paying for things and getting paid for them**. "
           "Shorten that gap and you free cash; let it stretch and even a profitable firm can run dry.", "yel", big=True)
    svg(cycle_svg())
    kaveri_card()
    for i, c in enumerate(CONCEPTS):
        with st.expander(c["t"], expanded=(i == 0)):
            sticky(c["say"], "blue")
            sticky("👗 <b>At Kaveri Kurtis:</b> " + c["ex"], "yel")
            a, b = st.columns(2)
            with a: sticky("🧠 <b>Analogy:</b> " + c["an"], "grn")
            with b: sticky("🇮🇳 <b>In India:</b> " + c["ind"], "org")
            sticky("⚠️ <b>Common trap:</b> " + c["trap"], "pink")
            if i == 1:
                st.plotly_chart(fig_cycle(cycle(**KAVERI), KAVERI["cred_days"], "Kaveri Kurtis: operating and cash cycle"), width="stretch")
            if i == 5:
                st.plotly_chart(financing_fig(2000, 1500, 2600), width="stretch")
            for L in c["latex"]:
                st.latex(L)
            st.markdown("---")
            st.markdown("#### ✏️ Try it (Kaveri Kurtis)")
            sticky_md(c["q"], "org")
            lab, ans, tol = c["chk"]
            checker(f"ck{i}", lab, ans, tol)
            stepper(f"cs{i}", c["steps"])
    sticky("Now apply all of this to the two **mini cases** (ABCL Mfg Co and Madura Garments) in the 📄 Mini cases tab.", "grn", big=True)


# ================================================================== cash cycle lab
def lab_tab():
    pin("Cash cycle lab")
    pre = st.radio("Start from", ["Kaveri Kurtis (₹ lakh)", "ABCL Mfg Co (₹'000)"], horizontal=True, key="labpre")
    P = KAVERI if pre.startswith("Kaveri") else ABCL
    U, UL = (" lakh", " lakh") if pre.startswith("Kaveri") else ("k", " thousand")
    st.markdown("Change any number and watch the cycle and the working capital move.")
    D = st.radio("Days in the year", [360, 365], horizontal=True, key="labD")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Average balances**")
        rm = st.number_input("Raw material stock", value=float(P["rm"]), step=10.0, key="lab_rm_"+pre[:3])
        wip = st.number_input("Work in progress", value=float(P["wip"]), step=10.0, key="lab_wip_"+pre[:3])
        fg = st.number_input("Finished goods stock", value=float(P["fg"]), step=10.0, key="lab_fg_"+pre[:3])
        debt = st.number_input("Debtors", value=float(P["debt"]), step=10.0, key="lab_debt_"+pre[:3])
    with c2:
        st.markdown("**Yearly flows**")
        cons = st.number_input("Raw material consumed", value=float(P["rm_cons"]), step=100.0, key="lab_rm_cons_"+pre[:3])
        pc = st.number_input("Total production cost", value=float(P["prod_cost"]), step=100.0, key="lab_prod_cost_"+pre[:3])
        cogs = st.number_input("Cost of goods sold", value=float(P["cogs"]), step=100.0, key="lab_cogs_"+pre[:3])
        sales = st.number_input("Sales", value=float(P["sales"]), step=100.0, key="lab_sales_"+pre[:3])
    with c3:
        st.markdown("**Supplier credit**")
        cred = st.number_input("Days of credit from suppliers", value=float(P["cred_days"]), step=1.0, key="lab_cred_days_"+pre[:3])
        st.markdown("**Interest rate on working capital**")
        r = st.slider("% a year", 6.0, 18.0, 10.0, 0.5)
    d = cycle(rm, wip, fg, debt, cons, pc, cogs, sales, cred, D)
    m = st.columns(5)
    m[0].metric("Raw material days", f"{d['rm']:.1f}"); m[1].metric("WIP days", f"{d['wip']:.1f}")
    m[2].metric("Finished-goods days", f"{d['fg']:.1f}"); m[3].metric("Debtor days", f"{d['debt']:.1f}")
    m[4].metric("Operating cycle", f"{d['oc']:.1f} days")
    st.plotly_chart(fig_cycle(d, cred), width="stretch")
    n = st.columns(4)
    n[0].metric("Cash cycle", f"{d['cc']:.1f} days"); n[1].metric("Cycles a year", f"{d['cycles']:.2f}")
    n[2].metric("WC (cash-cycle method)", f"₹{d['wc_cycle']:,.1f}{U}"); n[3].metric("WC (item-by-item)", f"₹{d['wc_items']:,.1f}{U}")
    sticky(f"Cash-cycle method: {cogs:,.0f} × {d['cc']:.2f} ÷ {D} = <b>₹{d['wc_cycle']:,.1f}{UL}</b>. "
           f"Item-by-item: {rm:,.0f} + {wip:,.0f} + {fg:,.0f} + {debt:,.0f} − creditors ({cons:,.0f} × {cred:.0f} ÷ {D} = {d['creditors']:,.1f}) = <b>₹{d['wc_items']:,.1f}{UL}</b>. "
           f"Interest on it at {r:.1f}%: about <b>₹{d['wc_cycle'] * r / 100:,.1f}{UL} a year</b>.", "blue")
    st.markdown("#### What if we shorten the cycle?")
    k = st.columns(3)
    cut_debt = k[0].slider("Cut debtor days by", 0, 10, 3)
    cut_stock = k[1].slider("Cut finished-goods days by", 0, 8, 2)
    add_cred = k[2].slider("Get extra supplier credit (days)", 0, 15, 5)
    new_cc = d["cc"] - cut_debt - cut_stock - add_cred
    freed = cogs * (d["cc"] - new_cc) / D
    sticky(f"Cash cycle {d['cc']:.1f} → <b>{new_cc:.1f} days</b>. Cash freed ≈ {cogs:,.0f} × {d['cc'] - new_cc:.0f} ÷ {D} = <b>₹{freed:,.1f}{UL}</b>, "
           f"saving about <b>₹{freed * r / 100:,.1f}{UL} a year</b> in interest. Same sales, same profit margin: just less money stuck.", "grn", big=True)


# ================================================================== projection builder
def proj_table(res, rows):
    df = pd.DataFrame({"Item": [r[0] for r in rows], "Year 1": [rsi(res[0][r[1]]) if r[1] else "" for r in rows],
                       "Year 2": [rsi(res[1][r[1]]) if r[1] else "" for r in rows]})
    st.dataframe(df, hide_index=True, width="stretch", height=36 * len(rows) + 40)


def builder_tab():
    pin("Projection builder")
    st.markdown("Starts from **Madura Garments**. Change the plan or the assumptions and the projected P&L and working capital statement update.")
    with st.expander("Plan and costs", expanded=True):
        a, b, c = st.columns(3)
        p = dict(MADURA)
        p["cap"] = a.number_input("Full capacity (metres)", value=24000, step=1000)
        p["price"] = a.number_input("Selling price per metre (₹)", value=200.0, step=5.0)
        p["mat"] = a.number_input("Material per metre (₹)", value=80.0, step=5.0)
        p["lab"] = b.number_input("Labour and variable expenses per metre (₹)", value=40.0, step=5.0)
        p["fixed"] = b.number_input("Fixed mfg and admin per metre at full capacity (₹)", value=20.0, step=1.0)
        p["dep"] = b.number_input("Depreciation per metre at full capacity (₹)", value=10.0, step=1.0)
        p["sell"] = c.number_input("Selling expenses per metre at full capacity (₹)", value=10.0, step=1.0)
        p["sell_var"] = c.slider("Share of selling expenses that is variable", 0.0, 1.0, 0.8, 0.05)
        y1, y2 = st.columns(2)
        p["prod"] = [y1.number_input("Year 1 production", value=15000, step=500), y2.number_input("Year 2 production", value=20000, step=500)]
        p["sales"] = [y1.number_input("Year 1 sales", value=14000, step=500), y2.number_input("Year 2 sales", value=18000, step=500)]
    with st.expander("Working capital assumptions", expanded=True):
        a, b, c = st.columns(3)
        p["rm_m"] = a.number_input("Raw material stock (months of consumption)", value=3.0, step=0.5)
        p["debt_m"] = a.number_input("Debtors (months)", value=1.0, step=0.5)
        p["cr_m"] = b.number_input("Creditors for material (months of purchases)", value=2.0, step=0.5)
        p["crx_m"] = b.number_input("Creditors for expenses (months of cash expenses)", value=1.0, step=0.5)
        p["cash"] = c.number_input("Minimum cash (₹)", value=20000, step=5000)
        p["fg_basis"] = c.radio("Value finished goods at", ["total", "cash"], format_func=lambda x: "Total cost (incl. depreciation)" if x == "total" else "Cash cost (excl. depreciation)")
        p["debt_basis"] = c.radio("Value debtors at", ["sales", "cost"], format_func=lambda x: "Sales value" if x == "sales" else "Cost of sales")
    close1 = p["prod"][0] - p["sales"][0]; close2 = close1 + p["prod"][1] - p["sales"][1]
    if close1 < 0 or close2 < 0:
        st.error("Sales can't exceed what's available (opening stock + production). Adjust the plan."); return
    if close1 > p["prod"][0] or close2 > p["prod"][1]:
        st.warning("Closing stock is larger than the year's production, so part of it comes from the previous year; this builder values all of it at the current year's cost.")
    res = project(p)
    l, r = st.columns(2)
    with l:
        st.markdown("#### (I) Projected profit and loss")
        proj_table(res, [("Sales", "rev"), ("Material", "mat"), ("Labour and variable expenses", "lab"), ("Fixed mfg and admin", "fixed"), ("Depreciation", "dep"),
                         ("Cost of production", "prod_cost"), ("Add: opening finished goods", "open_val"), ("Less: closing finished goods", "close_val"),
                         ("Cost of goods sold", "cogs"), ("Selling expenses", "selling"), ("Profit before tax", "profit")])
    with r:
        st.markdown("#### (II) Projected working capital")
        proj_table(res, [("Raw material stock", "rm_stock"), ("Finished goods stock", "fg_stock"), ("Debtors", "debtors"), ("Cash", "cash"),
                         ("Current assets", "ca"), ("Creditors for material", "cr_rm"), ("Creditors for expenses", "cr_exp"), ("Current liabilities", "cl"),
                         ("Net working capital", "nwc")])
    m = st.columns(4)
    m[0].metric("Year 1 net WC", rsi(res[0]["nwc"])); m[1].metric("Year 2 net WC", rsi(res[1]["nwc"]))
    m[2].metric("Year 1 cost per metre", f"₹{res[0]['unit']:.2f}"); m[3].metric("Year 2 cost per metre", f"₹{res[1]['unit']:.2f}")
    sticky(f"Workings: purchases = consumption + closing RM − opening RM: Year 1 {rsi(res[0]['purchases'])}, Year 2 {rsi(res[1]['purchases'])}. "
           f"Cash expenses (labour + fixed + selling, no depreciation): Year 1 {rsi(res[0]['cash_exp'])}, Year 2 {rsi(res[1]['cash_exp'])}. "
           f"Closing stock: {res[0]['close_units']:,} and {res[1]['close_units']:,} metres, valued FIFO at this year's cost per metre.", "blue")
    fig = go.Figure()
    for k_, lab_, c_ in [("rm_stock", "Raw material", "#213F9A"), ("fg_stock", "Finished goods", "#B05C1A"), ("debtors", "Debtors", "#1E7A45"), ("cash", "Cash", "#E0A800")]:
        fig.add_trace(go.Bar(x=["Year 1", "Year 2"], y=[res[0][k_], res[1][k_]], name=lab_, marker_color=c_))
    for k_, lab_, c_ in [("cr_rm", "Creditors (material)", "#B23A48"), ("cr_exp", "Creditors (expenses)", "#E27D8A")]:
        fig.add_trace(go.Bar(x=["Year 1", "Year 2"], y=[-res[0][k_], -res[1][k_]], name=lab_, marker_color=c_))
    fig.add_trace(go.Scatter(x=["Year 1", "Year 2"], y=[res[0]["nwc"], res[1]["nwc"]], name="Net working capital", mode="lines+markers",
                             line=dict(color="black", width=3), marker=dict(size=10)))
    for k_, yr in enumerate(["Year 1", "Year 2"]):
        fig.add_annotation(x=yr, y=res[k_]["nwc"], text=f"<b>Net WC {rsi(res[k_]['nwc'])}</b>", showarrow=True, arrowhead=2, ax=0, ay=-40,
                           bgcolor="white", bordercolor="black", borderwidth=1, font=dict(size=14, color="black"))
    fig.update_layout(barmode="relative", height=400, margin=dict(l=10, r=10, t=30, b=10), yaxis=dict(title="₹", tickformat=",.0f"),
                      legend=dict(orientation="h", y=-0.2), font=dict(size=14))
    st.plotly_chart(fig, width="stretch")
    sticky("Notice: Year 2 needs far more working capital than Year 1, not just because sales grow but because **unsold stock builds up** (1,000 → 3,000 metres). "
           "Growth eats cash, even when it's profitable.", "org", big=True)


# ================================================================== practice
def cases_tab():
    pin("Mini cases")
    st.markdown("Two mini cases from the course handout. Try each one yourself first, check your answers, then reveal the solution one step at a time.")
    probs = st.tabs(["Case 1 · ABCL Mfg Co", "Case 2 · Madura Garments: P&L", "Case 2 · Madura Garments: working capital"])
    with probs[0]:
        st.markdown("""**ABCL Mfg Co.** From the following information extracted from the books, compute the company's **operating cycle, cash cycle and working capital requirements**. (₹'000)

| Item | ₹'000 | Average stock maintained | ₹'000 |
|---|---:|---|---:|
| Average debtors outstanding | 480 | Raw material | 320 |
| Raw material consumption | 4,400 | Work in progress | 350 |
| Total production cost | 10,000 | Finished goods | 260 |
| Total cost of goods sold | 10,500 | | |
| Sales | 16,000 | | |

Average period of credit allowed by suppliers: **16 days**. Use a 360-day year.""")
        checker("p1a", "Operating cycle (days)", 58.50, 0.1); checker("p1b", "Cash cycle (days)", 42.50, 0.1)
        checker("p1c", "Working capital, cash-cycle method (₹'000)", 1239.5, 2.0)
        stepper("p1s", ["Raw material days = 320 ÷ 4,400 × 360 = **26.18**.", "WIP days = 350 ÷ 10,000 × 360 = **12.60**.",
                        "Finished-goods days = 260 ÷ 10,500 × 360 = **8.91**.", "Debtor days = 480 ÷ 16,000 × 360 = **10.80**.",
                        "Operating cycle = 26.18 + 12.60 + 8.91 + 10.80 = **58.50 days**.", "Cash cycle = 58.50 − 16 = **42.50 days** (360 ÷ 42.50 = 8.47 cycles a year).",
                        "Working capital (cash-cycle method) = 10,500 × 42.50 ÷ 360 = **₹1,239.5 thousand**.",
                        "Cross-check (item by item): 320 + 350 + 260 + 480 − creditors (4,400 × 16 ÷ 360 = 195.6) = **₹1,214.4 thousand**. The gap: debtors are at sales value here, at cost in the first method."])
    with probs[1]:
        st.markdown("""**Madura Garments Ltd** is launching a new project to make a unique fabric. At full capacity of **24,000 metres**, the cost break-up is:

| Particulars | Cost per metre (₹) |
|---|---:|
| Material | 80 |
| Labour and variable expenses | 40 |
| Fixed manufacturing and admin expenses | 20 |
| Depreciation | 10 |
| **Total** | **150** |

Selling price **₹200** a metre; selling expenses **₹10** a metre, of which **80% is variable**.

| Year | Production | Sales |
|---|---:|---:|
| 1 | 15,000 m | 14,000 m |
| 2 | 20,000 m | 18,000 m |

Working capital assumptions: (a) raw material stock 3 months of average consumption; (b) work in progress nil; (c) debtors 1 month of average sales; (d) creditors for raw material 2 months of average purchases; (e) creditors for expenses 1 month of all expenses; (f) minimum cash and bank balance ₹20,000.""")
        sticky_md("**Part (I):** prepare the projected profit and loss account for the two years.", "org")
        checker("p2a", "Year 1 profit before tax (₹)", 288000, 1); checker("p2b", "Year 2 profit before tax (₹)", 588000, 1)
        stepper("p2s", ["Fixed costs don't change with output: fixed mfg 20 × 24,000 = **₹4,80,000**; depreciation 10 × 24,000 = **₹2,40,000**; fixed selling 2 × 24,000 = **₹48,000**. Variable selling = **₹8** a metre.",
                        "Year 1 cost of production = 15,000 × (80 + 40) + 4,80,000 + 2,40,000 = **₹25,20,000** (₹168 a metre).",
                        "Year 1 closing stock = 1,000 m × ₹168 = ₹1,68,000; cost of goods sold = **₹23,52,000**. Selling = 14,000 × 8 + 48,000 = ₹1,60,000.",
                        "Year 1 profit = 28,00,000 − 23,52,000 − 1,60,000 = **₹2,88,000**.",
                        "Year 2 cost of production = 20,000 × 120 + 7,20,000 = **₹31,20,000** (₹156 a metre). Closing stock = 3,000 m × ₹156 = ₹4,68,000.",
                        "Year 2 cost of goods sold = 1,68,000 + 31,20,000 − 4,68,000 = **₹28,20,000**. Selling = 18,000 × 8 + 48,000 = ₹1,92,000.",
                        "Year 2 profit = 36,00,000 − 28,20,000 − 1,92,000 = **₹5,88,000**. Cost per metre falls as output rises: fixed costs are spread wider."])
    with probs[2]:
        sticky_md("Continue **Madura Garments** (case data in the previous tab). **Part (II):** prepare the projected statement of working capital requirements for the two years. Value finished goods at total cost and debtors at sales value; depreciation is not a cash expense.", "org")
        checker("p3a", "Year 1 net working capital (₹)", 368000, 1); checker("p3b", "Year 2 net working capital (₹)", 782000, 1)
        stepper("p3s", ["Raw material stock = consumption × 3 ÷ 12: Year 1 12,00,000 → **₹3,00,000**; Year 2 16,00,000 → **₹4,00,000**.",
                        "Finished goods = closing stock at cost: **₹1,68,000** and **₹4,68,000**. Debtors = sales ÷ 12: **₹2,33,333** and **₹3,00,000**. Cash ₹20,000.",
                        "Current assets: Year 1 **₹7,21,333**; Year 2 **₹11,88,000**.",
                        "Purchases = consumption + closing RM − opening RM: Year 1 **₹15,00,000**; Year 2 16,00,000 + 4,00,000 − 3,00,000 = **₹17,00,000**. Creditors (× 2 ÷ 12): **₹2,50,000** and **₹2,83,333**.",
                        "Cash expenses (labour + fixed + selling; no depreciation): Year 1 6,00,000 + 4,80,000 + 1,60,000 = ₹12,40,000 → creditors **₹1,03,333**; Year 2 ₹14,72,000 → **₹1,22,667**.",
                        "Net working capital: Year 1 7,21,333 − 3,53,333 = **₹3,68,000**; Year 2 11,88,000 − 4,06,000 = **₹7,82,000**.",
                        "On a cash-cost basis (finished goods excluding depreciation: ₹152 and ₹144 a metre) the answers are ₹3,52,000 and ₹7,46,000. State your basis."])


def practice_tab():
    pin("Random cash-cycle problems")
    probs = [None, None, None, st.container()]
    with probs[3]:
        new_clicked = st.button("🎲 Give me a new problem")
        if "gen" not in st.session_state or new_clicked:
            rng = np.random.default_rng()
            st.session_state.gen = dict(cons=int(rng.integers(30, 90)) * 100, pc=int(rng.integers(90, 160)) * 100, cogs_add=int(rng.integers(2, 10)) * 100,
                                        sales_mult=float(rng.choice([1.3, 1.4, 1.5, 1.6])), rmd=int(rng.integers(15, 45)), wipd=int(rng.integers(5, 20)),
                                        fgd=int(rng.integers(5, 25)), dd=int(rng.integers(15, 60)), cd=int(rng.integers(10, 45)))
            for k_ in ["g1", "g2", "gs"]:
                st.session_state.pop(k_, None)
        g = st.session_state.gen
        cogs = g["pc"] + g["cogs_add"]; sales = round(cogs * g["sales_mult"] / 100) * 100
        rm, wip, fg, de = [round(v) for v in (g["cons"] * g["rmd"] / 360, g["pc"] * g["wipd"] / 360, cogs * g["fgd"] / 360, sales * g["dd"] / 360)]
        d = cycle(rm, wip, fg, de, g["cons"], g["pc"], cogs, sales, g["cd"])
        sticky_md(f"(₹ lakh) Raw material consumed **{g['cons']:,}**; production cost **{g['pc']:,}**; cost of goods sold **{cogs:,}**; sales **{sales:,}**. "
                  f"Average balances: raw material **{rm:,}**, WIP **{wip:,}**, finished goods **{fg:,}**, debtors **{de:,}**. Supplier credit **{g['cd']} days**.\n\n"
                  "Find the operating cycle and the cash cycle (360 days).", "org")
        checker("g1", "Operating cycle (days)", round(d["oc"], 2), 0.15); checker("g2", "Cash cycle (days)", round(d["cc"], 2), 0.15)
        stepper("gs", [f"RM days = {rm:,} ÷ {g['cons']:,} × 360 = **{d['rm']:.2f}**.", f"WIP days = {wip:,} ÷ {g['pc']:,} × 360 = **{d['wip']:.2f}**.",
                       f"FG days = {fg:,} ÷ {cogs:,} × 360 = **{d['fg']:.2f}**.", f"Debtor days = {de:,} ÷ {sales:,} × 360 = **{d['debt']:.2f}**.",
                       f"Operating cycle = **{d['oc']:.2f} days**; cash cycle = {d['oc']:.2f} − {g['cd']} = **{d['cc']:.2f} days**."])


# ================================================================== classroom
def classroom_tab():
    pin("Try these in class")
    CQ = [("A firm reports a profit every year but keeps running short of cash. How?", "Its cash is being absorbed by growing stock and debtors: profit is not cash. Madura's Year 2 working capital doubles."),
          ("In the lab, cut ABCL's debtor days by 5. Who pays for that, and what could go wrong?", "Customers pay sooner; if they're pushed too hard, they may buy elsewhere. Freed cash vs lost sales."),
          ("Why does Madura's cost per metre fall from ₹168 to ₹156?", "Fixed costs (₹7,20,000 including depreciation) are spread over 20,000 metres instead of 15,000."),
          ("Why is depreciation left out of creditors for expenses?", "Nobody is owed money for depreciation: it's not a cash expense."),
          ("Should finished goods be valued at total cost or cash cost for working capital?", "Cash cost shows the cash actually tied up; total cost matches the P&L. Either is acceptable if stated; the cash-cost answer is lower."),
          ("A supermarket has negative working capital. Is that a danger sign?", "Not necessarily: suppliers are financing its stock. It becomes a danger if sales fall and suppliers must still be paid."),
          ("Your business is seasonal. Should the festive-season stock be funded by a 5-year loan?", "Matching says no: temporary needs → short-term funds. A long-term loan would sit idle (and cost interest) the rest of the year.")]
    cols_ = st.columns(2)
    for i, (q_, a_) in enumerate(CQ):
        with cols_[i % 2]:
            sticky(f"<b>{i + 1}.</b> {q_}<details style='margin-top:6px'><summary style='cursor:pointer'>show answer</summary>{a_}</details>",
                   ["yel", "pink", "grn", "blue", "org"][i % 5])
    pin("Common mistakes")
    M = [("Dividing every stock by sales.", "RM ÷ consumption; WIP ÷ production cost; FG ÷ COGS; debtors ÷ sales."),
         ("Using consumption as purchases.", "Purchases = consumption + closing RM − opening RM."),
         ("Putting depreciation in creditors for expenses.", "Depreciation is not a cash expense."),
         ("Forgetting that fixed costs are fixed.", "₹20 a metre at full capacity = ₹4,80,000 a year, whatever the output."),
         ("Mixing 360 and 365 days.", "Pick one and use it everywhere."),
         ("Treating profit as cash.", "Growing stock and debtors absorb cash even in a profitable year.")]
    mc = st.columns(2)
    for i, (m, fix) in enumerate(M):
        with mc[i % 2]:
            sticky(f"❌ {m}<br>✅ {fix}", ["pink", "blue", "yel"][i % 3])
    pin("Formula cheat sheet")
    for L in [r"\text{Net WC} = \text{CA} - \text{CL} \qquad \text{Current ratio} = \text{CA} \div \text{CL}",
              r"\text{RM days} = \tfrac{\text{RM}}{\text{Consumption}}\times360 \quad \text{WIP days} = \tfrac{\text{WIP}}{\text{Prod. cost}}\times360 \quad \text{FG days} = \tfrac{\text{FG}}{\text{COGS}}\times360 \quad \text{Debtor days} = \tfrac{\text{Debtors}}{\text{Sales}}\times360",
              r"\text{Operating cycle} = \text{RM} + \text{WIP} + \text{FG} + \text{Debtor days} \qquad \text{Cash cycle} = \text{OC} - \text{Creditor days}",
              r"\text{WC} = \text{Operating cost}\times\tfrac{\text{Cash cycle}}{360} \qquad \text{Purchases} = \text{Consumption} + \text{Closing RM} - \text{Opening RM}",
              r"\text{Cash freed} = \tfrac{\text{Sales}}{360}\times\text{Days saved}"]:
        st.latex(L)


# ================================================================== layout
# ================================================================== framework, game, workbook problems
import json as _json, os as _os
WB = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "workbook.json"), encoding="utf-8"))
_PCT = ("0.00%", "0.0000%", "0.000%")


def _given(v, f):
    if f in _PCT or f == "0%": return f"{v * 100:g}%"
    if "₹" in f: return rsi(v) if v >= 1000 else f"₹{v:g}"
    return f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}"


def wb_check(key, label, correct, pct):
    shown = correct * 100 if pct else correct
    tol = 0.05 if pct else max(abs(shown) * 0.002, 0.01)
    v = st.number_input(label + (" (%)" if pct else ""), value=None, step=0.01, format="%.2f", key=key, placeholder="Your answer")
    if v is not None:
        if abs(v - shown) <= tol: st.success(f"Correct: {shown:,.2f}{'%' if pct else ''}")
        else: st.error("Not yet. Open the hint, or reveal the steps below.")


def workbook_problems():
    pin("Workbook problems (same as the Excel practice workbook)")
    sticky("Six multi-step problems: W1–W2 for Session 1, W3–W6 for Session 2. Work them out, enter each step, and reveal the solution one step at a time.", "yel", big=True)
    names = [d["title"] for d in WB]
    pick = st.selectbox("Problem", names, key="wbp_pick")
    d = WB[names.index(pick)]; sid = d["sheet"].split()[0]
    sticky_md(f"**{d['title']}**\n\n{d['text']}", "org")
    st.dataframe(pd.DataFrame([(a, _given(v, f)) for a, v, f in d["inp"]], columns=["Given", "Value"]), hide_index=True, width="stretch")
    cols = st.columns(2)
    for i, s_ in enumerate(d["steps"]):
        with cols[i % 2]:
            wb_check(f"wb_{sid}_{s_['k']}", f"{i + 1}. {s_['label']}", s_["ans"], s_["fmt"] in _PCT)
            with st.expander("Hint"): st.caption(s_["hint"])
    stepper(f"wbs_{sid}", [f"<b>{s_['label']}.</b> {s_['why']}" for s_ in d["steps"]])
    sticky("💡 " + d["lesson"], "grn", big=True)


def oc_ccc_svg(h, w_, dl):
    W, X0, top = 900, 30, 20
    oc = h + w_; span = max(oc, dl, 1); sc = (W - 2 * X0) / span
    def bar(x, y, wd, col, txt):
        if wd <= 0: return ""
        return (f"<rect x='{x:.1f}' y='{y}' width='{wd:.1f}' height='34' rx='4' fill='{col}'/>"
                f"<text x='{x + wd / 2:.1f}' y='{y + 23}' font-size='16' font-weight='700' fill='#fff' text-anchor='middle'>{txt if wd > 120 else ''}</text>")
    d = min(dl, oc); cc = oc - dl
    out = [f"<svg viewBox='0 0 {W} 170' width='100%' xmlns='http://www.w3.org/2000/svg' font-family='Calibri, Arial'>",
           bar(X0, top, h * sc, '#213F9A', f'Hold = DIO {h}'), bar(X0 + h * sc, top, w_ * sc, '#B05C1A', f'Wait = DSO {w_}'),
           f"<text x='{X0}' y='{top - 4}' font-size='14' fill='#33384D'>Operating cycle: {oc} days</text>",
           bar(X0, top + 62, dl * sc, '#1E7A45', f'Delay = DPO {dl}: supplier'),
           bar(X0 + dl * sc, top + 62, max(cc, 0) * sc, '#D4801F', f'CCC {cc} days: our own money'),
           f"<text x='{X0}' y='{top + 120}' font-size='14' fill='#5B6075'>▲ buy stock (day 0)</text>",
           f"<text x='{X0 + d * sc:.1f}' y='{top + 140}' font-size='14' fill='#5B6075'>▲ pay supplier (day {dl})</text>",
           f"<text x='{W - X0}' y='{top + 120}' font-size='14' fill='#5B6075' text-anchor='end'>customer pays (day {oc}) ▲</text>"]
    if cc < 0:
        out.append(f"<text x='{W / 2}' y='{top + 160}' font-size='15' font-weight='700' fill='#B03030' text-anchor='middle'>Negative cash cycle: suppliers fund the business for {-cc} days</text>")
    out.append("</svg>")
    return "".join(out)


def framework_tab():
    pin("Start here: profit is not cash")
    sticky("<b>Kaveri Kurtis spends ₹5 lakh making festive kurtas and sells them for ₹8 lakh: a ₹3 lakh profit.</b> "
           "But the retail chain pays in 60 days, the fabric mill wants its money in 15, the tailors want wages on Saturday, and the electricity bill is due today. "
           "<b>Why can't a profitable Kaveri pay its electricity bill?</b>", "yel", big=True)
    with st.expander("Show the answer"):
        sticky("Because the ₹3 lakh profit isn't in the bank: it's sitting with the retail chain. <b>Profit is not cash. Cash keeps the business alive.</b> "
               "Working capital is the money that fills the gap between paying for things and getting paid for them.", "grn")
    pin("Two kinds of money, three gaps")
    trail([("<b>Fixed capital</b> builds the business: land, building, machines. <b>Working capital</b> runs it: stock, wages, credit to customers. (The car and its fuel.)", "blue"),
           ("<b>Three gaps:</b> buy before you make · make before you sell · sell before you're paid. If they all happened on the same day, you'd need no working capital.", "org"),
           ("<b>Gross WC</b> = current assets. <b>Net WC</b> = current assets − current liabilities: the part you fund yourself.", "grn")])
    pin("The standard formula, and how to remember it")
    trail([("<b>HOLD = DIO</b><br>Days Inventory Outstanding<br><b>Inventory ÷ COGS × 360</b><br><i>Raw material + WIP + finished goods. Inventory traps your money.</i>", "blue"),
           ("<b>WAIT = DSO</b><br>Days Sales Outstanding<br><b>Receivables ÷ Sales × 360</b><br><i>Sales on credit delay your money.</i>", "org"),
           ("<b>DELAY = DPO</b><br>Days Payables Outstanding<br><b>Payables ÷ Purchases × 360</b><br><i>Payables finance your money.</i>", "grn")])
    st.latex(r"\textbf{Operating cycle (OC)} = \text{DIO} + \text{DSO} \qquad (\text{Hold} + \text{Wait})")
    st.latex(r"\textbf{Cash conversion cycle (CCC)} = \text{DIO} + \text{DSO} - \text{DPO} = \text{OC} - \text{DPO} \qquad (\text{Hold} + \text{Wait} - \text{Delay})")
    st.latex(r"\textbf{Net working capital} = \text{Current assets} - \text{Current liabilities};\ \ \text{operating part} = \text{Inventory} + \text{Receivables} - \text{Payables}")
    sticky("<b>Remember I · S · P</b>, the middle letters of D<b>I</b>O, D<b>S</b>O, D<b>P</b>O, in the order cash moves: "
           "<b>I</b>nventory traps cash, <b>S</b>ales on credit delay it, <b>P</b>ayables finance it, so payables carry the minus.", "pink", big=True)
    sticky("<b>One rule for denominators:</b> cost things ÷ cost flows; sales things ÷ sales. Some books use 365 days and COGS for DPO; this course uses 360 days and purchases.", "yel")
    pin("Try it: Kaveri Kurtis")
    c1, c2, c3 = st.columns(3)
    h = c1.slider("Hold = DIO (days)", 20, 80, 48, key="fw_h"); w_ = c2.slider("Wait = DSO (days)", 10, 90, 45, key="fw_w"); dl = c3.slider("Delay = DPO (days)", 0, 60, 30, key="fw_d")
    oc_ = h + w_; cc_ = oc_ - dl; tied = 7500 / 360 * cc_
    m0, m1, m2, m3 = st.columns(4)
    m0.metric("Operating cycle", f"{oc_} days", f"{oc_ - 93:+d} vs today", delta_color="inverse")
    m1.metric("Cash conversion cycle", f"{cc_} days", f"{cc_ - 63:+d} vs today", delta_color="inverse")
    m2.metric("Money tied up (₹ lakh)", f"{tied:,.1f}", f"{tied - 1312.5:+,.1f}", delta_color="inverse")
    m3.metric("Interest a year at 11% (₹ lakh)", f"{tied * 0.11:,.1f}", f"{(tied - 1312.5) * 0.11:+,.1f}", delta_color="inverse")
    pin("Operating cycle vs cash conversion cycle")
    svg(oc_ccc_svg(h, w_, dl))
    st.dataframe(pd.DataFrame([
        ("Formula", "DIO + DSO", "DIO + DSO − DPO"),
        ("In our words", "Hold + Wait", "Hold + Wait − Delay"),
        ("Clock runs", "buy stock → customer pays", "pay supplier → customer pays"),
        ("It answers", "How long is one round of the business?", "How long is OUR money stuck?"),
        ("Kaveri today", "48 + 45 = 93 days", "48 + 45 − 30 = 63 days"),
        ("With your sliders", f"{h} + {w_} = {oc_} days", f"{h} + {w_} − {dl} = {cc_} days")],
        columns=["", "Operating cycle", "Cash conversion cycle"]), hide_index=True, width="stretch")
    sticky("<b>CCC = OC − DPO.</b> Supplier credit is the only difference. Move the Delay slider: the operating cycle doesn't change, only the cash cycle does. "
           "If DPO is longer than the operating cycle, the cash cycle turns negative: suppliers fund the whole business (supermarkets, quick commerce).", "grn")
    pin("Always state your valuation basis")
    sticky("In a working capital statement, say how you valued each item: finished goods at <b>total cost</b> or <b>cash cost</b> (without depreciation); "
           "debtors at <b>selling price</b> or <b>at cost</b>; and, if part of sales is for cash, debtors on <b>credit sales only</b>. "
           "Different bases give different (all defensible) answers. Examiners and banks want to see which one you used.", "org")
    pin("To free cash, STOP")
    trail([("<b>S</b>tock less<br>cuts Hold", "blue"), ("<b>T</b>ake payment faster<br>cuts Wait", "org"), ("<b>O</b>btain longer credit<br>stretches Delay", "grn"), ("<b>P</b>rice discounts right<br>take or offer only if it pays", "pink")])
    sticky("But don't squeeze too hard: the goal is <b>optimum</b> working capital, not minimum. Try the 🎮 CFO game.", "yel")


GAME = dict(hold={38: "Risk of running out of kurtas in the Diwali rush", 48: "Today", 58: "Safe; wider choice for buyers"},
            wait={30: "One big chain moves 10% of its orders to a rival", 45: "Today", 60: "Chains order 5% more"},
            delay={20: "Mill gives you priority delivery", 30: "Today", 45: "Mill raises fabric prices by 1%"})


def game_result(h, w_, dl):
    cc_ = h + w_ - dl; tied = 7500 / 360 * cc_
    interest = -(tied - 1312.5) * 0.11
    sales_chg = -0.10 if w_ == 30 else (0.05 if w_ == 60 else 0)
    margin = 10800 * sales_chg * 0.30
    fabric = -0.01 * 3600 if dl == 45 else 0
    return dict(cc=cc_, tied=tied, interest=interest, margin=margin, fabric=fabric, net=interest + margin + fabric)


def game_tab():
    pin("CFO game: you're Kaveri's CFO")
    sticky("Choose how many days to <b>Hold</b> stock, how long to let retail chains <b>Wait</b>, and how long to <b>Delay</b> paying the fabric mill. "
           "Each choice has a side effect. The winner isn't the shortest cycle: it's the best <b>net yearly gain</b>. "
           "(₹ lakh; COGS ₹7,500 a year, so each day of cash cycle ties up ₹20.83 lakh; interest 11%; 30% margin on sales won or lost.)", "yel", big=True)
    c1, c2, c3 = st.columns(3)
    with c1: h = st.radio("Hold (stock days)", [38, 48, 58], index=1, key="g_h", format_func=lambda v: f"{v} days: {GAME['hold'][v]}")
    with c2: w_ = st.radio("Wait (debtor days)", [30, 45, 60], index=1, key="g_w", format_func=lambda v: f"{v} days: {GAME['wait'][v]}")
    with c3: dl = st.radio("Delay (creditor days)", [20, 30, 45], index=1, key="g_d", format_func=lambda v: f"{v} days: {GAME['delay'][v]}")
    r = game_result(h, w_, dl)
    m = st.columns(4)
    m[0].metric("Cash cycle", f"{r['cc']} days", f"{r['cc'] - 63:+d} vs today", delta_color="inverse")
    m[1].metric("Interest effect", f"{r['interest']:+,.1f}")
    m[2].metric("Margin effect", f"{r['margin']:+,.1f}")
    m[3].metric("Fabric price effect", f"{r['fabric']:+,.1f}")
    (st.success if r["net"] > 1 else st.error if r["net"] < -1 else st.info)(f"Net yearly gain vs today: {'+' if r['net'] >= 0 else '−'}₹{abs(r['net']):,.1f} lakh" + ("  ·  ⚠️ stock-out risk before Diwali" if h == 38 else ""))
    with st.expander("How is this worked out?"):
        st.markdown(f"Money tied up = 7,500 ÷ 360 × {r['cc']} = **₹{r['tied']:,.1f} lakh** (today ₹1,312.5 lakh). Interest effect = −(change) × 11%. "
                    "Margin effect = sales ₹10,800 lakh × change in orders × 30%. Fabric effect = −1% × ₹3,600 lakh if Delay is 45.")
    pin("Three typical teams")
    rows = []
    for name, (a, b, c) in [("Squeeze everyone", (38, 30, 45)), ("Stretch suppliers only", (48, 45, 45)), ("Today", (48, 45, 30)), ("Generous credit", (48, 60, 30))]:
        g = game_result(a, b, c); rows.append((name, a, b, c, g["cc"], round(g["net"], 1)))
    st.dataframe(pd.DataFrame(rows, columns=["Team", "Hold", "Wait", "Delay", "Cash cycle", "Net yearly gain (₹ lakh)"]), hide_index=True, width="stretch")
    sticky("The shortest cycle loses, squeezing suppliers is about break-even, and the longest cycle can win. <b>Optimum, not minimum.</b> "
           "(Simplification: extra sales also need a little more working capital; the ranking doesn't change.)", "grn", big=True)


st.title("Working Capital Management")
st.markdown("<div style='font-size:1.15rem;color:#B05C1A;font-weight:600;margin-top:-12px'>Dr. Shalini Velappan · IIM Tiruchirappalli</div>", unsafe_allow_html=True)
st.markdown(STICKY_CSS, unsafe_allow_html=True)
st.markdown("The money stuck between paying suppliers and getting paid by customers: how long it's stuck, how much is needed, and how to fund it.")

tabs = st.tabs(["🧭 Start here: DIO · DSO · DPO", "📘 Learn the concepts", "📄 Mini cases", "🔄 Cash cycle lab", "🏭 Projection builder", "🎮 CFO game", "✏️ Practice problems", "🎓 Classroom"])
with tabs[0]:
    framework_tab()
with tabs[1]:
    concepts_tab()
with tabs[2]:
    cases_tab()
with tabs[3]:
    lab_tab()
with tabs[4]:
    builder_tab()
with tabs[5]:
    game_tab()
with tabs[6]:
    workbook_problems()
    st.divider()
    practice_tab()
with tabs[7]:
    classroom_tab()

st.divider()
st.caption("Mini cases from the course handout. Kaveri Kurtis is an illustrative company. 360-day year unless stated.")

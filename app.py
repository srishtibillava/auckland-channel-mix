"""SkyCity Auckland - Channel Mix & Dependency Dashboard.
Run:  pip install -r requirements.txt  &&  streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Auckland Channel Mix", page_icon="📊", layout="wide")

CSV = Path(__file__).parent / "SkyCity_Auckland_Restaurants___Bars.csv"
CHANNELS = {
    "In-Store": ("InStoreOrders", "InStoreRevenue", "InStoreNetProfit"),
    "Uber Eats": ("UberEatsOrders", "UberEatsRevenue", "UberEatsNetProfit"),
    "DoorDash": ("DoorDashOrders", "DoorDashRevenue", "DoorDashNetProfit"),
    "Self-Delivery": ("SelfDeliveryOrders", "SelfDeliveryRevenue", "SelfDeliveryNetProfit"),
}
ORDER_COLS = [v[0] for v in CHANNELS.values()]


@st.cache_data
def load(src) -> pd.DataFrame:
    df = pd.read_csv(src)
    # Channel shares of TOTAL orders, recomputed from counts (the supplied
    # InStoreShare column is systematically ~5pp higher than count-based share).
    for name, (o, _, _) in CHANNELS.items():
        df[f"share_{name}"] = df[o] / df["MonthlyOrders"]
    df["Delivery"] = 1 - df["share_In-Store"]
    df["AggregatorShare"] = df["share_Uber Eats"] + df["share_DoorDash"]
    # Diversification score: 1 = perfectly even across 4 channels, 0 = one channel only
    hhi = sum(df[f"share_{c}"] ** 2 for c in CHANNELS)
    df["DiversificationScore"] = ((1 - hhi) / (1 - 1 / len(CHANNELS))).clip(0, 1)
    df["MaxChannelShare"] = df[[f"share_{c}" for c in CHANNELS]].max(axis=1)
    df["AggregatorProfit"] = df["UberEatsNetProfit"] + df["DoorDashNetProfit"]
    return df


if CSV.exists():
    data = load(CSV)
else:
    up = st.file_uploader("Upload the SkyCity CSV", type="csv")
    if up is None:
        st.stop()
    data = load(up)

# ---------------------------------------------------------------- sidebar
st.sidebar.header("Filters")
sub = st.sidebar.multiselect("Subregion", sorted(data.Subregion.unique()), default=sorted(data.Subregion.unique()))
cui = st.sidebar.multiselect("Cuisine", sorted(data.CuisineType.unique()), default=sorted(data.CuisineType.unique()))
seg = st.sidebar.multiselect("Segment", sorted(data.Segment.unique()), default=sorted(data.Segment.unique()))
view = st.sidebar.radio("Channel view", ["All four channels", "In-Store vs Delivery"])
thr = st.sidebar.slider("Aggregator-dependence threshold (%)", 55, 90, 70, 5) / 100

df = data[data.Subregion.isin(sub) & data.CuisineType.isin(cui) & data.Segment.isin(seg)]
if df.empty:
    st.warning("No restaurants match the current filters.")
    st.stop()


def mix(frame: pd.DataFrame, by: str | None = None) -> pd.DataFrame:
    """Order-weighted channel share (% of orders), per group or overall."""
    g = frame.groupby(by)[ORDER_COLS + ["MonthlyOrders"]].sum() if by else frame[ORDER_COLS + ["MonthlyOrders"]].sum().to_frame().T
    out = g[ORDER_COLS].div(g["MonthlyOrders"], axis=0) * 100
    out.columns = list(CHANNELS)
    if view == "In-Store vs Delivery":
        out = pd.DataFrame({"In-Store": out["In-Store"], "Delivery": 100 - out["In-Store"]}, index=out.index)
    return out


st.title("Auckland Restaurants & Bars: Channel Mix and Dependency")
st.caption(f"{len(df):,} restaurant branches · {df.MonthlyOrders.sum():,} monthly orders · filters apply to every tab")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Subregion", "Cuisine & Segment", "Dependency risk", "Profitability & data checks"])

# ---------------------------------------------------------------- overview
with tab1:
    ov = mix(df).iloc[0]
    cols = st.columns(len(ov))
    for c, (k, v) in zip(cols, ov.items()):
        c.metric(f"{k} order share", f"{v:.1f}%")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Aggregator Dependence Index", f"{df.AggregatorShare.mean() * 100:.1f}%", help="Mean of (Uber Eats + DoorDash orders) / total orders, per restaurant")
    k2.metric("In-Store Reliance Ratio", f"{df['share_In-Store'].mean() * 100:.1f}%", help="Mean per-restaurant in-store share of orders")
    k3.metric("Diversification Score", f"{df.DiversificationScore.mean():.2f}", help="0 = single channel, 1 = perfectly even across four channels")
    k4.metric(f"Restaurants ≥{thr:.0%} aggregator-reliant", f"{(df.AggregatorShare >= thr).mean() * 100:.1f}%")

    a, b = st.columns(2)
    tot = df[ORDER_COLS].sum()
    tot.index = list(CHANNELS)
    if view == "In-Store vs Delivery":
        tot = pd.Series({"In-Store": tot["In-Store"], "Delivery": tot.drop("In-Store").sum()})
    a.plotly_chart(px.bar(tot.reset_index().rename(columns={"index": "Channel", 0: "Orders"}), x="Channel", y="Orders", text_auto=",", title="Total monthly orders by channel"), use_container_width=True)
    b.plotly_chart(px.pie(tot.reset_index().rename(columns={"index": "Channel", 0: "Orders"}), names="Channel", values="Orders", hole=0.5, title="Order share"), use_container_width=True)

# ---------------------------------------------------------------- subregion
with tab2:
    m = mix(df, "Subregion")
    fig = px.imshow(m.round(1), text_auto=".1f", aspect="auto", color_continuous_scale="Blues", labels=dict(color="% of orders"), title="Channel share of orders by subregion")
    st.plotly_chart(fig, use_container_width=True)
    dom = m.idxmax(axis=1).rename("Dominant channel").to_frame().join(m.max(axis=1).rename("Share of orders (%)").round(1))
    dom["Aggregator share (%)"] = (df.groupby("Subregion").AggregatorShare.mean() * 100).round(1)
    st.subheader("Subregion channel dominance")
    st.dataframe(dom, use_container_width=True)
    spread = (m.max() - m.min()).max()
    st.info(f"Largest gap between subregions on any single channel: **{spread:.1f} percentage points**. "
            "Where this is small, geography is not what drives channel choice; look at cuisine and segment instead.")

# ---------------------------------------------------------------- cuisine & segment
with tab3:
    for by, title in [("CuisineType", "cuisine"), ("Segment", "segment")]:
        m = mix(df, by).sort_values(mix(df, by).columns[-1] if view != "All four channels" else "Uber Eats", ascending=False)
        long = m.reset_index().melt(id_vars=by, var_name="Channel", value_name="Share")
        st.plotly_chart(px.bar(long, x=by, y="Share", color="Channel", text_auto=".0f", title=f"Channel mix by {title} (% of orders)", labels={"Share": "% of orders"}), use_container_width=True)
    agg = (df.groupby("CuisineType").AggregatorShare.mean() * 100).sort_values(ascending=False).round(1)
    st.subheader("Aggregator-heavy cuisines")
    st.dataframe(agg.rename("Mean aggregator share (%)").to_frame(), use_container_width=True)

# ---------------------------------------------------------------- dependency risk
with tab4:
    df = df.assign(Risk=pd.cut(df.AggregatorShare, [0, 0.5, thr, 1.01], right=False,
                               labels=["Balanced (<50%)", f"Elevated (50-{thr:.0%})", f"High (≥{thr:.0%})"]))
    c1, c2, c3 = st.columns(3)
    counts = df.Risk.value_counts()
    for col, lab in zip((c1, c2, c3), df.Risk.cat.categories):
        col.metric(lab, f"{counts.get(lab, 0):,}", f"{counts.get(lab, 0) / len(df):.0%} of restaurants", delta_color="off")
    single = (df[["share_Uber Eats", "share_DoorDash"]].max(axis=1) >= thr).sum()
    st.caption(f"Restaurants with ≥{thr:.0%} of orders on a *single* aggregator: **{single}**. "
               f"Combined Uber Eats + DoorDash is used for the main flag because no single platform reaches that level.")

    a, b = st.columns(2)
    a.plotly_chart(px.histogram(df, x=df.AggregatorShare * 100, nbins=30, title="Distribution of aggregator reliance", labels={"x": "Aggregator share of orders (%)"}).add_vline(x=thr * 100, line_dash="dash"), use_container_width=True)
    b.plotly_chart(px.box(df, x="Segment", y=df.DiversificationScore, color="Segment", title="Diversification score by segment"), use_container_width=True)

    st.subheader("High-risk restaurants")
    hi = df[df.AggregatorShare >= thr].sort_values("AggregatorShare", ascending=False)
    show = hi[["RestaurantID", "RestaurantName", "CuisineType", "Segment", "Subregion", "MonthlyOrders", "AggregatorShare", "DiversificationScore", "AggregatorProfit"]].copy()
    show["AggregatorShare"] = (show.AggregatorShare * 100).round(1)
    show["DiversificationScore"] = show.DiversificationScore.round(2)
    st.dataframe(show, use_container_width=True, hide_index=True)
    st.download_button("Download flagged list (CSV)", show.to_csv(index=False), "high_risk_restaurants.csv", "text/csv")

# ---------------------------------------------------------------- profitability & checks
with tab5:
    rows = []
    for name, (o, r, p) in CHANNELS.items():
        rows.append({"Channel": name, "Orders": df[o].sum(), "Revenue": df[r].sum(), "Net profit": df[p].sum(),
                     "Net profit / order": df[p].sum() / df[o].sum(), "Net margin %": 100 * df[p].sum() / df[r].sum(),
                     "% restaurants losing money": 100 * (df[p] < 0).mean()})
    prof = pd.DataFrame(rows)
    st.plotly_chart(px.bar(prof, x="Channel", y="Net profit / order", text_auto=".2f", title="Net profit per order ($)"), use_container_width=True)
    st.dataframe(prof.round(2), use_container_width=True, hide_index=True)

    st.subheader("Data validation")
    diff = (df.MonthlyOrders - df[ORDER_COLS].sum(axis=1)).abs().max()
    dshare = (df.UE_share + df.DD_share + df.SD_share)
    gap = (df["share_In-Store"] - df.InStoreShare).mean() * 100
    st.markdown(
        f"- Channel order counts sum to `MonthlyOrders`: **{'pass' if diff == 0 else 'fail'}** (max difference {diff:.0f})\n"
        f"- `UE_share + DD_share + SD_share` = 1.00 for every restaurant: **{'pass' if dshare.sub(1).abs().max() < 1e-6 else 'fail'}**. These are shares of *delivery* orders, not of all orders.\n"
        f"- `InStoreShare` as supplied differs from in-store orders ÷ monthly orders by **{gap:+.1f} pp** on average, so this dashboard recomputes shares from the order counts.\n"
        f"- Duplicate RestaurantIDs: **{df.RestaurantID.duplicated().sum()}**; missing values: **{int(df.isna().sum().sum())}**"
    )

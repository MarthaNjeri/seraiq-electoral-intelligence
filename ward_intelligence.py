import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="KuraIQ | Limuru Constituency Intelligence", layout="wide")

OBSIDIAN_LAYOUT = dict(
    paper_bgcolor="#151828",
    plot_bgcolor="#101322",
    font=dict(color="#cbd5e1", family="sans-serif", size=12),
    margin=dict(l=24, r=24, t=48, b=24),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#cbd5e1")),
    xaxis=dict(gridcolor="#1e243b", zerolinecolor="#262b42"),
    yaxis=dict(gridcolor="#1e243b", zerolinecolor="#262b42"),
)

# Verified IEBC 2017 & 2022 Limuru Constituency records (County 022, Const 121)
LIMURU_2022_BENCHMARK = {
    "registered_2017": 87258,
    "registered_2022": 93019,
    "votes_cast_2022": 61177,
    "turnout_pct_2022": 65.8,
    "winner_2022_name": "Chege John Kiragu (UDA)",
    "winner_2022_votes": 33906,
    "runner_up_2022_name": "Peter Mungai Mwathi (Jubilee)",
    "runner_up_2022_votes": 17845,
}


@st.cache_data
def load_limuru_wards() -> pd.DataFrame:
    csv_path = "data/iebc_limuru_wards_2017_2022.csv"
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
    else:
        df = pd.DataFrame([
            ("0601", "Bibirioni", 10, 23, 13020, 24, 14044),
            ("0602", "Limuru Central", 11, 43, 25116, 44, 26587),
            ("0603", "Ndeiya", 14, 29, 15962, 30, 17035),
            ("0604", "Limuru East", 9, 29, 16012, 30, 17375),
            ("0605", "Ngecha Tigoni", 11, 29, 17148, 31, 17978),
        ], columns=[
            "CAWCode", "Ward", "RegCentres2022", "PollingStations2017",
            "RegisteredVoters2017", "PollingStations2022", "RegisteredVoters2022",
        ])
    df["NetGrowth"] = df["RegisteredVoters2022"] - df["RegisteredVoters2017"]
    df["PctGrowth"] = (df["NetGrowth"] / df["RegisteredVoters2017"] * 100).round(1)
    df["VotersPerStream"] = (df["RegisteredVoters2022"] / df["PollingStations2022"]).round(0).astype(int)
    # Apply constituency 2022 turnout baseline (65.8%) per ward as starting baseline
    df["EstVotesCast2022"] = (df["RegisteredVoters2022"] * 0.6577).round(0).astype(int)
    df["EstStayHome2022"] = df["RegisteredVoters2022"] - df["EstVotesCast2022"]
    return df


def main():
    st.markdown("""
        <div style="background:#151828;border:1px solid #262b42;border-radius:16px;padding:18px 22px;margin-bottom:16px;">
            <h2 style="margin:0;color:#4ade80;font-weight:800;">KuraIQ · Kiambu County (022) — Limuru Constituency (121)</h2>
            <p style="margin:6px 0 0 0;color:#94a3b8;font-size:0.88rem;">
                Official IEBC 2017 &amp; 2022 Register Audit · 159 Polling Streams · 2027 MP &amp; MCA Path-to-Victory Simulator
            </p>
        </div>
    """, unsafe_allow_html=True)

    df = load_limuru_wards()

    with st.sidebar:
        st.header("🎯 Limuru 2027 Scenario")
        selected_wards = st.multiselect(
            "Filter Wards",
            options=df["Ward"].tolist(),
            default=df["Ward"].tolist(),
        )
        st.markdown("---")
        reg_growth_27 = st.slider("2022→2027 Register Growth (%)", 0, 20, 7)
        turnout_27 = st.slider("Projected 2027 Turnout (%)", 50, 85, 68)
        target_share_27 = st.slider("Candidate Target Vote Share (%)", 35, 75, 56)
        agents_per_stream = st.radio("Polling Agents per Stream", [1, 2], index=1, horizontal=True)

    view = df[df["Ward"].isin(selected_wards)].copy()
    if view.empty:
        st.warning("Select at least one ward in the sidebar.")
        return

    # 2027 Projections
    view["ProjRegistered2027"] = (view["RegisteredVoters2022"] * (1 + reg_growth_27 / 100)).round(0).astype(int)
    view["ProjVotesCast2027"] = (view["ProjRegistered2027"] * (turnout_27 / 100)).round(0).astype(int)
    view["ProjCandidateVotes"] = (view["ProjVotesCast2027"] * (target_share_27 / 100)).round(0).astype(int)
    view["AgentsRequired"] = view["PollingStations2022"] * agents_per_stream

    tot_reg_22 = int(view["RegisteredVoters2022"].sum())
    tot_growth_17_22 = int(view["NetGrowth"].sum())
    tot_streams = int(view["PollingStations2022"].sum())
    proj_cast_27 = int(view["ProjVotesCast2027"].sum())
    proj_cand_27 = int(view["ProjCandidateVotes"].sum())
    gap_vs_2022_winner = proj_cand_27 - LIMURU_2022_BENCHMARK["winner_2022_votes"]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("2022 REGISTERED VOTERS", f"{tot_reg_22:,}", f"+{tot_growth_17_22:,} vs 2017")
    k2.metric("POLLING STREAMS", f"{tot_streams}", f"{int(view['RegCentres2022'].sum())} centres · {int(view['AgentsRequired'].sum())} agents")
    k3.metric("2027 PROJ. CANDIDATE VOTES", f"{proj_cand_27:,}", f"{target_share_27}% of {proj_cast_27:,} cast")
    k4.metric(
        "VS. 2022 WINNING MARK (33,906)",
        f"{gap_vs_2022_winner:+,}",
        "Ahead of 2022 winner" if gap_vs_2022_winner >= 0 else "Below 2022 winner",
        delta_color="normal" if gap_vs_2022_winner >= 0 else "inverse",
    )

    c1, c2 = st.columns(2)
    with c1:
        fig_hist = go.Figure()
        fig_hist.add_trace(go.Bar(
            x=view["Ward"],
            y=view["RegisteredVoters2017"],
            name="2017 Register",
            marker_color="#38bdf8",
        ))
        fig_hist.add_trace(go.Bar(
            x=view["Ward"],
            y=view["RegisteredVoters2022"],
            name="2022 Register",
            marker_color="#4ade80",
        ))
        fig_hist.add_trace(go.Bar(
            x=view["Ward"],
            y=view["ProjRegistered2027"],
            name="2027 Projected",
            marker_color="#fbbf24",
        ))
        fig_hist.update_layout(
            barmode="group",
            title=dict(text="Limuru Ward Register Trajectory (2017 → 2022 → 2027)", font=dict(color="#f8fafc", size=14)),
            height=400,
            yaxis_title="Registered Voters",
            **OBSIDIAN_LAYOUT,
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    with c2:
        fig_bubble = px.scatter(
            view,
            x="PctGrowth",
            y="RegisteredVoters2022",
            size="PollingStations2022",
            color="Ward",
            text="Ward",
            color_discrete_sequence=["#4ade80", "#38bdf8", "#fbbf24", "#a78bfa", "#fb7185"],
            labels={
                "PctGrowth": "2017–2022 Voter Growth (%)",
                "RegisteredVoters2022": "2022 Registered Voters",
            },
        )
        fig_bubble.update_traces(textposition="top center")
        fig_bubble.update_layout(
            title=dict(text="Ward Scale vs. Voter Growth Momentum", font=dict(color="#f8fafc", size=14)),
            height=400,
            showlegend=False,
            **OBSIDIAN_LAYOUT,
        )
        st.plotly_chart(fig_bubble, use_container_width=True)

    st.subheader("📋 Limuru Ward Deployment & Vote Target Sheet")
    cols = [
        "CAWCode", "Ward", "RegCentres2022", "PollingStations2022", "AgentsRequired",
        "RegisteredVoters2017", "RegisteredVoters2022", "NetGrowth", "PctGrowth",
        "ProjVotesCast2027", "ProjCandidateVotes",
    ]
    st.dataframe(view[cols], use_container_width=True, hide_index=True)

    with st.expander("🏛️ Official 2022 Limuru MP Race Reference (IEBC Gazette 9950)"):
        mp_2022 = pd.DataFrame([
            ("1", "Chege John Kiragu", "UDA", 33906, "55.5%"),
            ("2", "Peter Mungai Mwathi", "Jubilee", 17845, "29.2%"),
            ("3", "Livondo Charles Mwaniki Kamau", "KAZI", 6627, "10.8%"),
            ("4", "Lucy Wanjiru Ndungu", "NARC-Kenya", 1121, "1.8%"),
            ("5", "Philip Waweru Mbugua", "Independent", 936, "1.5%"),
            ("6", "Jackline Wanjiku Nungari", "JIBEBE", 562, "0.9%"),
        ], columns=["Rank", "Candidate", "Party", "Votes", "Share"])
        st.dataframe(mp_2022, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
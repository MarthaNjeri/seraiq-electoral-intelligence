from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BRAND_NAME = "SeraIQ"
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(
    page_title=f"{BRAND_NAME} | Limuru Electoral & Public Affairs Intelligence",
    layout="wide",
)

OBSIDIAN_LAYOUT = dict(
    paper_bgcolor="#151828",
    plot_bgcolor="#101322",
    font=dict(color="#cbd5e1", family="sans-serif", size=12),
    margin=dict(l=24, r=24, t=48, b=24),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#cbd5e1")),
    xaxis=dict(gridcolor="#1e243b", zerolinecolor="#262b42"),
    yaxis=dict(gridcolor="#1e243b", zerolinecolor="#262b42"),
)

WINNER_2022_VOTES = 33906  # Chege John Kiragu (UDA), Limuru MP 2022


@st.cache_data
def load_wards() -> pd.DataFrame:
    path = DATA_DIR / "iebc_limuru_wards_2017_2022.csv"
    if not path.exists():
        from fetch_iebc_limuru import build_datasets
        build_datasets()
    return pd.read_csv(path)


@st.cache_data
def load_centres() -> pd.DataFrame:
    path = DATA_DIR / "iebc_limuru_centres_2022.csv"
    if not path.exists():
        from fetch_iebc_limuru import build_datasets
        build_datasets()
    return pd.read_csv(path)


def render_atlas_tab(wards_df: pd.DataFrame):
    st.subheader("🎯 Limuru 2027 Path-to-Victory & Turnout Simulator")
    st.caption("Public showcase built on aggregated IEBC 2017/2022 registers & Gazette Notice 12251 spending ceilings.")

    c_ctrl1, c_ctrl2, c_ctrl3, c_ctrl4 = st.columns(4)
    reg_growth = c_ctrl1.slider("2022→2027 Register Growth (%)", 0, 20, 7)
    turnout_27 = c_ctrl2.slider("Projected 2027 Turnout (%)", 50, 85, 68)
    target_share = c_ctrl3.slider("Candidate Vote Share (%)", 35, 75, 56)
    agents_per_stream = c_ctrl4.selectbox("Agents per Stream", [1, 2], index=1)

    view = wards_df.copy()
    view["ProjRegistered2027"] = (view["RegisteredVoters2022"] * (1 + reg_growth / 100)).round(0).astype(int)
    view["ProjVotesCast2027"] = (view["ProjRegistered2027"] * (turnout_27 / 100)).round(0).astype(int)
    view["ProjCandidateVotes"] = (view["ProjVotesCast2027"] * (target_share / 100)).round(0).astype(int)
    view["AgentsRequired"] = view["PollingStations2022"] * agents_per_stream

    tot_reg_22 = int(view["RegisteredVoters2022"].sum())
    tot_growth = int(view["NetGrowth"].sum())
    tot_streams = int(view["PollingStations2022"].sum())
    proj_cast = int(view["ProjVotesCast2027"].sum())
    proj_cand = int(view["ProjCandidateVotes"].sum())
    gap = proj_cand - WINNER_2022_VOTES

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("2022 REGISTERED VOTERS", f"{tot_reg_22:,}", f"+{tot_growth:,} vs 2017 (+6.6%)")
    k2.metric("POLLING STREAMS", f"{tot_streams}", f"52 centres · {int(view['AgentsRequired'].sum())} agents")
    k3.metric("2027 PROJ. VOTES", f"{proj_cand:,}", f"{target_share}% of {proj_cast:,} cast")
    k4.metric(
        "VS. 2022 WINNING MARK (33,906)",
        f"{gap:+,}",
        "Above 2022 threshold" if gap >= 0 else "Below 2022 threshold",
        delta_color="normal" if gap >= 0 else "inverse",
    )

    col1, col2 = st.columns(2)
    with col1:
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(x=view["Ward"], y=view["RegisteredVoters2017"], name="2017 Register", marker_color="#38bdf8"))
        fig_bar.add_trace(go.Bar(x=view["Ward"], y=view["RegisteredVoters2022"], name="2022 Register", marker_color="#4ade80"))
        fig_bar.add_trace(go.Bar(x=view["Ward"], y=view["ProjRegistered2027"], name="2027 Projected", marker_color="#fbbf24"))
        fig_bar.update_layout(
            barmode="group",
            title=dict(text="Ward Register Trajectory (2017 → 2022 → 2027)", font=dict(color="#f8fafc", size=14)),
            height=380,
            **OBSIDIAN_LAYOUT,
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col2:
        fig_share = px.pie(
            view,
            names="Ward",
            values="ProjCandidateVotes",
            hole=0.52,
            color_discrete_sequence=["#4ade80", "#38bdf8", "#fbbf24", "#a78bfa", "#fb7185"],
        )
        fig_share.update_layout(
            title=dict(text="2027 Projected Vote Contribution by Ward", font=dict(color="#f8fafc", size=14)),
            height=380,
            **OBSIDIAN_LAYOUT,
        )
        st.plotly_chart(fig_share, use_container_width=True)

    st.subheader("📋 Ward Deployment & Official MCA Spending Ceilings (Gazette Notice 12251)")
    display_cols = [
        "CAWCode", "Ward", "RegCentres2022", "PollingStations2022", "AgentsRequired",
        "RegisteredVoters2017", "RegisteredVoters2022", "PctGrowth",
        "ProjCandidateVotes", "MCASpendingCeiling2027_KES",
    ]
    st.dataframe(view[display_cols], use_container_width=True, hide_index=True)


def render_centres_tab(centres_df: pd.DataFrame):
    st.subheader("🏫 Registration Centres & 159 Polling Streams Drilldown")
    st.caption("Identify high-density mega-centres where deploying senior centre supervisors yields the highest vote protection.")

    f1, f2, f3 = st.columns([1.5, 1, 1.5])
    ward_pick = f1.selectbox("Filter by Ward", ["All Wards"] + sorted(centres_df["Ward"].unique().tolist()))
    min_streams = f2.slider("Minimum Streams at Centre", 1, 8, 1)
    search_q = f3.text_input("Search School / Hall Name", placeholder="e.g. LIMURU PRIMARY, KIRATHIMO, BOSCO")

    filtered = centres_df.copy()
    if ward_pick != "All Wards":
        filtered = filtered[filtered["Ward"] == ward_pick]
    filtered = filtered[filtered["PollingStreams2022"] >= min_streams]
    if search_q.strip():
        filtered = filtered[filtered["RegistrationCentre"].str.contains(search_q.strip(), case=False, na=False)]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("MATCHING CENTRES", f"{len(filtered)}")
    m2.metric("TOTAL STREAMS", f"{int(filtered['PollingStreams2022'].sum())}")
    m3.metric("REGISTERED VOTERS", f"{int(filtered['RegisteredVoters2022'].sum()):,}")
    m4.metric("AVG VOTERS / STREAM", f"{int(filtered['AvgVotersPerStream'].mean()):,}" if not filtered.empty else "—")

    top_centres = filtered.sort_values("RegisteredVoters2022", ascending=False).head(12).sort_values("RegisteredVoters2022", ascending=True)
    if not top_centres.empty:
        fig_top = px.bar(
            top_centres,
            x="RegisteredVoters2022",
            y="RegistrationCentre",
            color="Ward",
            orientation="h",
            text="PollingStreams2022",
            color_discrete_sequence=["#4ade80", "#38bdf8", "#fbbf24", "#a78bfa", "#fb7185"],
            labels={"RegisteredVoters2022": "2022 Registered Voters", "RegistrationCentre": ""},
        )
        fig_top.update_traces(texttemplate="%{text} streams", textposition="outside")
        fig_top.update_layout(
            title=dict(text="Top High-Volume Registration Centres (Mega-Centres)", font=dict(color="#f8fafc", size=14)),
            height=420,
            **OBSIDIAN_LAYOUT,
        )
        st.plotly_chart(fig_top, use_container_width=True)

    st.dataframe(
        filtered.sort_values(["CAWCode", "RegisteredVoters2022"], ascending=[True, False]),
        use_container_width=True,
        hide_index=True,
    )

    # Expand centres into individual stream rows (1..N) for instant Agent Roster export
    stream_rows = []
    for _, r in filtered.iterrows():
        for s_idx in range(1, int(r["PollingStreams2022"]) + 1):
            stream_rows.append({
                "CAWCode": r["CAWCode"],
                "Ward": r["Ward"],
                "RegistrationCentre": r["RegistrationCentre"],
                "StreamCode": f"{r['CentreCode']}-S{s_idx:02d}",
                "StreamLabel": f"{r['RegistrationCentre']} — Stream {s_idx} of {r['PollingStreams2022']}",
                "EstStreamVoters": r["AvgVotersPerStream"],
                "AssignedAgentName": "",
                "AgentMpesaPhone": "",
                "FacilitationKES": 2500,
                "CheckInStatus": "Pending",
                "PayoutStatus": "Hold (Unverified)",
            })
    streams_template_df = pd.DataFrame(stream_rows)
    st.download_button(
        f"⬇️ Export {len(streams_template_df)}-Stream Agent Deployment Template (CSV)",
        data=streams_template_df.to_csv(index=False),
        file_name="seraiq_limuru_159_streams_agent_template.csv",
        mime="text/csv",
        type="primary",
    )


def render_agent_mpesa_tab(centres_df: pd.DataFrame):
    st.subheader("📱 Field Agent Check-In & M-Pesa Facilitation Reconciliation")
    st.caption(
        "Private Campaign Command Module (Kenya Data Protection Act 2019 compliant: isolated per-client ledger). "
        "Blocks M-Pesa facilitation release until stream check-in is verified."
    )

    ledger_path = DATA_DIR / "agent_mpesa_ledger.csv"
    if not ledger_path.exists():
        # Seed a realistic 10-stream Limuru sample ledger for immediate demo
        sample = pd.DataFrame([
            ("Bibirioni", "ST. JOHN BOSCO PRIMARY SCHOOL", "001-S01", "Kamau Njoroge", "0712***101", 2500, "Checked In (05:42 AM)", "Approved for M-Pesa"),
            ("Bibirioni", "ST. JOHN BOSCO PRIMARY SCHOOL", "001-S02", "Wanjiku Mwangi", "0722***204", 2500, "Checked In (05:48 AM)", "Approved for M-Pesa"),
            ("Limuru Central", "LIMURU PRIMARY SCHOOL", "009-S01", "Peter Karanja", "0701***309", 2500, "Checked In (05:35 AM)", "Approved for M-Pesa"),
            ("Limuru Central", "LIMURU PRIMARY SCHOOL", "009-S02", "Grace Nyambura", "0714***412", 2500, "No-Show (06:30 AM)", "Blocked — Ghost Risk"),
            ("Limuru Central", "KAMIRITHU POLYTECHNIC", "010-S01", "Samuel Gitau", "0725***518", 2500, "Checked In (05:51 AM)", "Approved for M-Pesa"),
            ("Ndeiya", "THIGIO PRIMARY SCHOOL", "020-S01", "Mary Wambui", "0718***622", 2500, "Checked In (05:40 AM)", "Approved for M-Pesa"),
            ("Ndeiya", "NDEIYA PRIMARY SCHOOL", "021-S01", "Joseph Kimani", "0729***733", 2500, "Pending Check-In", "Hold (Unverified)"),
            ("Limuru East", "KIRATHIMO SOCIAL HALL", "033-S01", "Esther Njeri", "0711***844", 2500, "Checked In (05:38 AM)", "Approved for M-Pesa"),
            ("Limuru East", "ST MONICAH CATHOLIC CHURCH", "034-S01", "David Wainaina", "0720***955", 2500, "No-Show (06:30 AM)", "Blocked — Ghost Risk"),
            ("Ngecha Tigoni", "NGECHA PRIMARY SCHOOL", "042-S01", "Hannah Muthoni", "0715***066", 2500, "Checked In (05:46 AM)", "Approved for M-Pesa"),
        ], columns=[
            "Ward", "RegistrationCentre", "StreamCode", "AssignedAgentName",
            "AgentMpesaPhone", "FacilitationKES", "CheckInStatus", "PayoutStatus",
        ])
        sample.to_csv(ledger_path, index=False)

    ledger = pd.read_csv(ledger_path)

    with st.expander("📥 Bulk Upload Populated Stream Agent Sheet (CSV)"):
        up = st.file_uploader("Upload filled stream template CSV", type=["csv"], key="agent_csv_upload")
        if up is not None and st.button("Load Agent Roster", type="primary"):
            new_df = pd.read_csv(up)
            new_df.to_csv(ledger_path, index=False)
            st.success(f"Loaded {len(new_df)} stream agent records.")
            st.rerun()

    approved_df = ledger[ledger["CheckInStatus"].str.contains("Checked In", na=False)]
    blocked_df = ledger[ledger["CheckInStatus"].str.contains("No-Show", na=False)]
    pending_df = ledger[ledger["CheckInStatus"].str.contains("Pending", na=False)]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("ASSIGNED AGENTS", f"{len(ledger)}")
    k2.metric("VERIFIED AT STATION", f"{len(approved_df)}", f"KES {approved_df['FacilitationKES'].sum():,.0f} cleared")
    k3.metric("GHOST / NO-SHOW BLOCKED", f"{len(blocked_df)}", f"KES {blocked_df['FacilitationKES'].sum():,.0f} saved", delta_color="normal")
    k4.metric("AWAITING CHECK-IN", f"{len(pending_df)}", f"KES {pending_df['FacilitationKES'].sum():,.0f} on hold")

    with st.container(border=True):
        st.markdown("#### ⚡ Quick Gate / Station Check-In Verification")
        s_options = {
            f"{r['StreamCode']} · {r['RegistrationCentre']} — {r['AssignedAgentName']} ({r['CheckInStatus']})": idx
            for idx, r in ledger.iterrows()
        }
        c1, c2, c3 = st.columns([2.5, 1.3, 1.2])
        picked = c1.selectbox("Select Stream Agent", list(s_options.keys()))
        new_state = c2.selectbox("Status", ["Checked In (Verified)", "No-Show (Block Payout)", "Pending Check-In"])
        c3.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        if c3.button("Update & Reconcile", type="primary", use_container_width=True):
            row_idx = s_options[picked]
            ledger.at[row_idx, "CheckInStatus"] = new_state
            if "Checked In" in new_state:
                ledger.at[row_idx, "PayoutStatus"] = "Approved for M-Pesa"
            elif "No-Show" in new_state:
                ledger.at[row_idx, "PayoutStatus"] = "Blocked — Ghost Risk"
            else:
                ledger.at[row_idx, "PayoutStatus"] = "Hold (Unverified)"
            ledger.to_csv(ledger_path, index=False)
            st.rerun()

    st.dataframe(ledger, use_container_width=True, hide_index=True)

    st.download_button(
        "⬇️ Export Verified M-Pesa Bulk Disbursement File (Approved Agents Only)",
        data=approved_df[["StreamCode", "Ward", "RegistrationCentre", "AssignedAgentName", "AgentMpesaPhone", "FacilitationKES"]].to_csv(index=False),
        file_name="seraiq_verified_mpesa_disbursement.csv",
        mime="text/csv",
    )


def main():
    st.markdown(f"""
        <div style="background:#151828;border:1px solid #262b42;border-radius:16px;padding:18px 22px;margin-bottom:16px;">
            <h2 style="margin:0;color:#4ade80;font-weight:800;">{BRAND_NAME} · Kiambu County (022) — Limuru Constituency (121)</h2>
            <p style="margin:6px 0 0 0;color:#94a3b8;font-size:0.88rem;">
                Electoral &amp; Public Affairs Intelligence · 5 Wards · 52 Registration Centres · 159 Polling Streams
            </p>
        </div>
    """, unsafe_allow_html=True)

    wards_df = load_wards()
    centres_df = load_centres()

    t1, t2, t3 = st.tabs([
        "📊 1. Ward Intelligence & Path-to-Victory",
        "🏫 2. 52 Centres & 159 Streams Drilldown",
        "📱 3. Field Agent & M-Pesa Reconciliation",
    ])

    with t1:
        render_atlas_tab(wards_df)
    with t2:
        render_centres_tab(centres_df)
    with t3:
        render_agent_mpesa_tab(centres_df)


if __name__ == "__main__":
    main()
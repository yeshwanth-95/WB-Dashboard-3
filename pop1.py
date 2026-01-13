import streamlit as st
import pandas as pd
import plotly.express as px

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(page_title="Executive Impact Dashboard", layout="wide")

# --- 2. HIGH-VISIBILITY EXECUTIVE THEME ---
st.markdown("""
    <style>
    .main { background-color: #f8fafc; color: #0f172a; }
    h1, h2, h3 { color: #001f3f !important; font-family: 'Segoe UI', sans-serif; }
    .focus-bar {
        background-color: #001f3f; color: white; padding: 15px 25px;
        border-radius: 8px; margin-bottom: 25px; font-weight: 600; font-size: 1.1rem;
    }
    .insight-box {
        background-color: #ffffff; padding: 20px; border-radius: 10px;
        border-left: 5px solid #001f3f; box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        margin-bottom: 20px;
    }
    div[data-testid="stMetric"] {
        background-color: #ffffff; border-radius: 10px; padding: 15px !important;
        border: 1px solid #cbd5e1; box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    [data-testid="stMetricValue"] { font-size: 1.6rem !important; color: #001f3f !important; }
    section[data-testid="stSidebar"] { background-color: #ffffff !important; border-right: 1px solid #e2e8f0; }
    .stTabs [aria-selected="true"] { background-color: #001f3f !important; color: #ffffff !important; }
    </style>
    """, unsafe_allow_html=True)


# --- 3. DATA LOADING & MATCHED COHORT LOGIC ---
@st.cache_data
def load_and_process():
    # Ensure these filenames match your local files exactly
    path_bl = '/Users/yeshwanth/Desktop/pythonP/WB-BL-EL-DataAY25-26.csv'
    path_el = '/Users/yeshwanth/Desktop/pythonP/WB-BL-EL-DataAY25-26 2.csv'

    df_bl = pd.read_csv(path_bl)
    df_el = pd.read_csv(path_el)

    df_bl['Score_%'] = (df_bl['Obtained Marks'] / df_bl['Total Marks']) * 100
    df_el['Score_%'] = (df_el['Obtained Marks'] / df_el['Total Marks']) * 100

    # Matched Cohort: Students who participated in BOTH BL & EL
    df_matched = pd.merge(
        df_el,
        df_bl[['Student ID', 'Grade', 'Subject', 'Score_%', 'Obtained Marks']],
        on=['Student ID', 'Grade', 'Subject'],
        how='inner',
        suffixes=('_EL', '_BL')
    )

    rise_cats = ['Reviving', 'Initiating', 'Shaping', 'Evolving']

    def get_tier(p):
        if p < 35: return 'Reviving'
        if p < 50: return 'Initiating'
        if p < 75: return 'Shaping'
        return 'Evolving'

    df_matched['Tier_EL'] = pd.Categorical(df_matched['Score_%_EL'].apply(get_tier), categories=rise_cats, ordered=True)
    df_matched['Tier_BL'] = pd.Categorical(df_matched['Score_%_BL'].apply(get_tier), categories=rise_cats, ordered=True)

    return df_bl, df_el, df_matched


try:
    df_bl, df_el, df_matched = load_and_process()
except Exception as e:
    st.error(f"Error: {e}")
    st.stop()

# --- 4. SIDEBAR FILTERS ---
with st.sidebar:
    st.header("Executive Filters")
    sel_donor = st.selectbox("Donor Profile", ["All Donors"] + sorted(df_bl['Donor'].unique().tolist()))
    sel_state = st.selectbox("Region / State", ["All States"] + sorted(df_bl['State'].unique().tolist()))
    sel_grade = st.selectbox("Grade Level", ["All Grades"] + sorted(df_bl['Grade'].unique().tolist()))
    st.markdown("---")
    sel_subject = st.selectbox("Focus Subject", ["All Subjects"] + sorted(df_bl['Subject'].unique().tolist()))

# --- 5. DATA FILTERING ---
f_bl_global = df_bl.copy()
f_el_global = df_el.copy()
f_matched_global = df_matched.copy()

# Apply Global Filters
for df in [f_bl_global, f_el_global, f_matched_global]:
    if sel_donor != "All Donors":
        df.query("Donor == @sel_donor", inplace=True)
    if sel_state != "All States":
        df.query("State == @sel_state", inplace=True)
    if sel_grade != "All Grades":
        df.query("Grade == @sel_grade", inplace=True)

# Apply Subject Filter for Focus Views
f_bl_f = f_bl_global[f_bl_global['Subject'] == sel_subject] if sel_subject != "All Subjects" else f_bl_global
f_el_f = f_el_global[f_el_global['Subject'] == sel_subject] if sel_subject != "All Subjects" else f_el_global
f_m_f = f_matched_global[
    f_matched_global['Subject'] == sel_subject] if sel_subject != "All Subjects" else f_matched_global

# --- 6. MAIN DASHBOARD ---
st.markdown(
    f"""<div class="focus-bar">Scope: {sel_subject} | Donor: {sel_donor} | Region: {sel_state} | Grade: {sel_grade}</div>""",
    unsafe_allow_html=True)
st.title("Education M&E Impact Dashboard")

tab1, tab2, tab3 = st.tabs(["📊 Executive Summary", "📍 Center Performance", "📈 RISE Analysis"])

# --- TAB 1: EXECUTIVE SUMMARY ---
with tab1:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("States Active", f_bl_f['State'].nunique())
    c2.metric("Schools Impacted", f_bl_f['Centre Name'].nunique())
    # REFINE: Count of students who participated in BOTH BL & EL
    c3.metric("Total Students (Matched)", len(f_m_f))
    c4.metric("Avg Score (Baseline)", f"{f_bl_f['Obtained Marks'].mean():.2f} / 10")
    c5.metric("Avg Score (Endline)", f"{f_el_f['Obtained Marks'].mean():.2f} / 10")

    st.markdown("### Learning Outcomes Analysis")
    if not f_matched_global.empty:
        # REFINE: Std_Dev calculated on Raw Marks for consistency
        matrix = f_matched_global.groupby(['Grade', 'Subject']).agg(
            Students=('Student ID', 'count'), Avg_BL=('Score_%_BL', 'mean'),
            Avg_EL=('Score_%_EL', 'mean'), Std_Dev=('Obtained Marks_EL', 'std')
        ).reset_index()
        matrix['% Growth'] = matrix['Avg_EL'] - matrix['Avg_BL']
        matrix['Growth_Display'] = matrix['% Growth'].apply(
            lambda x: f"{x:+.1f}% {'↑' if x > 0 else '↓' if x < 0 else ''}")

        display_df = matrix[['Grade', 'Subject', 'Students', 'Growth_Display', 'Std_Dev']]
        display_df.columns = ['Grade', 'Subject', 'Students', '% Growth', 'Std Deviation (Marks)']

        st.dataframe(display_df.style.map(
            lambda x: 'color: #10b981; font-weight: bold;' if '↑' in str(x) else 'color: #ef4444;' if '↓' in str(
                x) else '', subset=['% Growth']).format(precision=2), use_container_width=True, hide_index=True)

# --- TAB 2: CENTER PERFORMANCE ---


    # ... [KEEP PREVIOUS STYLING AND DATA LOADING LOGIC] ...

    # --- NEW TAB 2 LOGIC: CENTER PERFORMANCE & RISE MIGRATION ---
    with tab2:
        st.subheader(f"Center Performance Analysis: {sel_subject}")

        # 1. Raw Score Ranking (The existing Bar Chart)
        view_choice = st.selectbox("Ranking Metric:", ["Endline (EL) Scores", "Baseline (BL) Scores"])
        target_df = f_el_f if "Endline" in view_choice else f_bl_f
        centre_rank = target_df.groupby('Centre Name')['Obtained Marks'].mean().sort_values(
            ascending=False).reset_index()

        if not centre_rank.empty:
            fig_rank = px.bar(centre_rank, x='Obtained Marks', y='Centre Name', orientation='h',
                              color='Obtained Marks', color_continuous_scale='Blues', text_auto='.1f')
            fig_rank.update_layout(yaxis={'categoryorder': 'total ascending'}, plot_bgcolor='rgba(0,0,0,0)',
                                   xaxis_range=[0, 10])
            st.plotly_chart(fig_rank, use_container_width=True)

        st.markdown("---")

        # 2. NEW: Center-wise RISE Migration Table
        st.markdown("### 📍 Center-wise RISE Migration (% Change BL-to-EL)")
        if not f_m_f.empty:
            # Step A: Calculate Tier distribution for BL and EL per center
            def get_dist(df, tier_col):
                dist = pd.crosstab(df['Centre Name'], df[tier_col], normalize='index') * 100
                return dist.reindex(columns=['Reviving', 'Initiating', 'Shaping', 'Evolving'], fill_value=0)


            bl_dist = get_dist(f_m_f, 'Tier_BL')
            el_dist = get_dist(f_m_f, 'Tier_EL')

            # Step B: Calculate % Change (EL - BL)
            rise_migration = (el_dist - bl_dist)


            # Step C: Styling for CEO
            def color_migration(val):
                if val > 0: return 'color: #10b981; font-weight: bold;'  # Green for growth in category
                if val < 0: return 'color: #ef4444;'  # Red for decrease in category
                return ''


            st.dataframe(
                rise_migration.style.applymap(color_migration)
                .format("{:+.1f}%")
                .background_gradient(cmap='RdYlGn', axis=None, low=0.5, high=0.5),
                use_container_width=True
            )
            st.caption(
                "Note: Positive (%) indicates an increase in that competency tier at the center; negative (%) indicates a decrease.")
        else:
            st.info("Insufficient matched data to generate migration table.")

# --- TAB 3: RISE ANALYSIS ---
with tab3:
    if not f_m_f.empty:
        st.subheader(f"RISE Model Analysis: {sel_subject}")
        color_map = {'Reviving': '#ef4444', 'Initiating': '#f59e0b', 'Shaping': '#3b82f6', 'Evolving': '#10b981'}
        col_bl, col_el = st.columns(2)

        # Calculate percentages for insights and charts
        bl_perc = f_m_f['Tier_BL'].value_counts(normalize=True).reindex(
            ['Reviving', 'Initiating', 'Shaping', 'Evolving']).fillna(0) * 100
        el_perc = f_m_f['Tier_EL'].value_counts(normalize=True).reindex(
            ['Reviving', 'Initiating', 'Shaping', 'Evolving']).fillna(0) * 100

        with col_bl:
            fig_bl = px.pie(names=bl_perc.index, values=bl_perc.values, hole=0.5, color=bl_perc.index,
                            color_discrete_map=color_map, title="Baseline Competency",
                            category_orders={"names": ["Reviving", "Initiating", "Shaping", "Evolving"]})
            st.plotly_chart(fig_bl, use_container_width=True)
        with col_el:
            fig_el = px.pie(names=el_perc.index, values=el_perc.values, hole=0.5, color=el_perc.index,
                            color_discrete_map=color_map, title="Endline Competency",
                            category_orders={"names": ["Reviving", "Initiating", "Shaping", "Evolving"]})
            st.plotly_chart(fig_el, use_container_width=True)

        # --- DYNAMIC INSIGHTS BOX ---
        st.markdown("### 💡 Key Learning Migrations")
        with st.container():
            st.markdown('<div class="insight-box">', unsafe_allow_html=True)

            # Migration 1: Risk Reduction
            risk_red = bl_perc['Reviving'] - el_perc['Reviving']
            st.write(f"• **Risk Reduction:** Students in the 'Reviving' category decreased by **{risk_red:.1f}%**.")

            # Migration 2: Excellence Growth
            exc_growth = el_perc['Evolving'] - bl_perc['Evolving']
            st.write(f"• **Excellence Growth:** 'Evolving' (Top Tier) students increased by **{exc_growth:.1f}%**.")

            # Migration 3: Proficiency Level
            st.write(
                f"• **Total Proficiency:** Currently, **{el_perc['Shaping'] + el_perc['Evolving']:.1f}%** of students have reached Shaping/Evolving levels.")

            st.markdown('</div>', unsafe_allow_html=True)

        # Growth Bar
        st.markdown("#### Net Assessment Progress (Matched Cohort)")
        comp_df = pd.DataFrame({'Assessment': ['Baseline', 'Endline'],
                                'Avg Score (%)': [f_m_f['Score_%_BL'].mean(), f_m_f['Score_%_EL'].mean()]})
        st.plotly_chart(px.bar(comp_df, x='Assessment', y='Avg Score (%)', color='Assessment',
                               color_discrete_map={'Baseline': '#94a3b8', 'Endline': '#001f3f'},
                               text_auto='.1f').update_layout(showlegend=False, plot_bgcolor='rgba(0,0,0,0)'),
                        use_container_width=True)

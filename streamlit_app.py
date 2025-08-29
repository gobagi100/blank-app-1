#######################
# Import libraries
import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px

#######################
# Page configuration
st.set_page_config(
    page_title="US Population Dashboard",
    page_icon="🏂",
    layout="wide",
    initial_sidebar_state="expanded")

alt.themes.enable("default")

#######################
# CSS styling
st.markdown("""
<style>

[data-testid="block-container"] {
    padding-left: 2rem;
    padding-right: 2rem;
    padding-top: 1rem;
    padding-bottom: 0rem;
    margin-bottom: -7rem;
}

[data-testid="stVerticalBlock"] {
    padding-left: 0rem;
    padding-right: 0rem;
}

[data-testid="stMetric"] {
    background-color: #393939;
    text-align: center;
    padding: 15px 0;
}

[data-testid="stMetricLabel"] {
  display: flex;
  justify-content: center;
  align-items: center;
}

[data-testid="stMetricDeltaIcon-Up"] {
    position: relative;
    left: 38%;
    -webkit-transform: translateX(-50%);
    -ms-transform: translateX(-50%);
    transform: translateX(-50%);
}

[data-testid="stMetricDeltaIcon-Down"] {
    position: relative;
    left: 38%;
    -webkit-transform: translateX(-50%);
    -ms-transform: translateX(-50%);
    transform: translateX(-50%);
}

</style>
""", unsafe_allow_html=True)


#######################
# Load data
df_reshaped = pd.read_csv('titanic.csv') ## 분석 데이터 넣기


#######################
# Sidebar
with st.sidebar:
    st.markdown("### Titanic Data Dashboard")
    st.caption("필터를 선택해 생존 분석을 탐색하세요.")

    # 안전하게 사용하기 위해 컬럼명을 소문자로 통일
    df = df_reshaped.copy()
    df.columns = df.columns.str.lower()

    # 기본 옵션 값 계산 (NaN 제거)
    sex_vals = sorted([str(x) for x in df.get("sex", pd.Series(dtype=str)).dropna().unique().tolist()]) or []
    pclass_vals = sorted(df.get("pclass", pd.Series(dtype=int)).dropna().unique().tolist()) or []
    age_min = int(df.get("age", pd.Series([0])).dropna().min() if not df.get("age", pd.Series([0])).dropna().empty else 0)
    age_max = int(df.get("age", pd.Series([80])).dropna().max() if not df.get("age", pd.Series([80])).dropna().empty else 80)
    fare_min = float(df.get("fare", pd.Series([0.0])).dropna().min() if not df.get("fare", pd.Series([0.0])).dropna().empty else 0.0)
    fare_max = float(df.get("fare", pd.Series([512.0])).dropna().max() if not df.get("fare", pd.Series([512.0])).dropna().empty else 512.0)
    embarked_vals = sorted([str(x) for x in df.get("embarked", pd.Series(dtype=str)).dropna().unique().tolist()]) or []

    # 테마 선택 (차트/색 구성에 활용)
    theme = st.selectbox("Select a color theme", ["default", "blues", "viridis", "plasma", "magma"])

    # 필터 위젯
    gender = st.selectbox("Select Gender", ["All"] + sex_vals)
    pclass = st.multiselect(
        "Select Passenger Class (Pclass)",
        options=pclass_vals if pclass_vals else [1, 2, 3],
        default=pclass_vals if pclass_vals else [1, 2, 3],
    )
    age_range = st.slider("Age Range", min_value=age_min, max_value=age_max, value=(age_min, age_max))
    fare_range = st.slider("Fare Range", min_value=float(fare_min), max_value=float(fare_max), value=(float(fare_min), float(fare_max)))
    embarked = st.multiselect("Embarked (승선항)", options=embarked_vals, default=embarked_vals)

    reset = st.button("Reset filters")

    # 필터 적용
    if reset:
        gender = "All"
        pclass = pclass_vals if pclass_vals else [1, 2, 3]
        age_range = (age_min, age_max)
        fare_range = (fare_min, fare_max)
        embarked = embarked_vals

    mask = pd.Series(True, index=df.index)
    if gender != "All" and "sex" in df.columns:
        mask &= df["sex"] == gender
    if pclass and "pclass" in df.columns:
        mask &= df["pclass"].isin(pclass)
    if "age" in df.columns:
        mask &= df["age"].between(age_range[0], age_range[1], inclusive="both")
    if "fare" in df.columns:
        mask &= df["fare"].between(fare_range[0], fare_range[1], inclusive="both")
    if embarked and "embarked" in df.columns:
        mask &= df["embarked"].isin(embarked)

    filtered_df = df[mask].copy()

    # 다른 섹션에서 사용 가능하도록 저장
    st.session_state["filtered_df"] = filtered_df
    st.session_state["filters"] = {
        "theme": theme,
        "gender": gender,
        "pclass": pclass,
        "age_range": age_range,
        "fare_range": fare_range,
        "embarked": embarked,
    }

    # 현재 선택 요약
    st.markdown("---")
    st.write(f"**Rows after filter:** {len(filtered_df):,}")



#######################
# Plots



#######################
# Dashboard Main Panel
col = st.columns((1.5, 4.5, 2), gap='medium')

with col[0]:
    st.markdown("### 📊 Key Metrics")

    df = st.session_state["filtered_df"]

    # 기본 지표
    total_passengers = len(df)
    survived_count = df["survived"].sum() if "survived" in df.columns else 0
    not_survived_count = total_passengers - survived_count
    survival_rate = round((survived_count / total_passengers) * 100, 1) if total_passengers > 0 else 0

    # Metric 카드 (비율 맞추기 → 넓게 자동 반응)
    m1, m2, m3 = st.columns([1, 1, 1], gap="small")
    with m1:
        st.metric("Total Passengers", f"{total_passengers:,}")
    with m2:
        st.metric("Survived", f"{survived_count:,}", f"{survival_rate}%")
    with m3:
        st.metric("Not Survived", f"{not_survived_count:,}", f"{100 - survival_rate}%" if total_passengers > 0 else "0%")

    st.markdown("---")

    # 성별별 생존률 - Altair Bar Chart
    st.markdown("#### 👥 Survival by Gender")
    if "sex" in df.columns:
        gender_survival = (
            df.groupby("sex")["survived"]
            .mean()
            .mul(100)
            .round(1)
            .reset_index()
            .rename(columns={"survived": "Survival Rate (%)"})
        )
        chart = (
            alt.Chart(gender_survival)
            .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
            .encode(
                x=alt.X("sex:N", title="Gender"),
                y=alt.Y("Survival Rate (%):Q", title="Survival Rate (%)"),
                color=alt.Color("sex:N", legend=None)
            )
            .properties(width="container", height=250)
        )
        st.altair_chart(chart, use_container_width=True)

    st.markdown("---")


with col[1]:
    st.markdown("### 📈 Visualizations")

    df = st.session_state["filtered_df"]

    # -------------------------
    # Age Distribution Histogram
    # -------------------------
    st.markdown("#### 🎂 Age Distribution by Survival")
    if "age" in df.columns and "survived" in df.columns:
        fig_age = px.histogram(
            df,
            x="age",
            color="survived",
            nbins=30,
            barmode="overlay",
            color_discrete_map={0: "red", 1: "green"},
            labels={"survived": "Survived"},
        )
        fig_age.update_layout(
            xaxis_title="Age",
            yaxis_title="Count",
            bargap=0.1,
            legend_title="Survival"
        )
        st.plotly_chart(fig_age, use_container_width=True)

    st.markdown("---")

    # -------------------------
    # Fare Distribution by Class (Histogram)
    # -------------------------
    st.markdown("#### 💰 Fare Distribution by Class")
    if "fare" in df.columns and "pclass" in df.columns:
        fig_fare = px.histogram(
            df,
            x="fare",
            color="pclass",
            nbins=50,
            barmode="overlay",
            labels={"fare": "Fare", "pclass": "Passenger Class"},
        )
        fig_fare.update_layout(
            xaxis_title="Fare",
            yaxis_title="Count",
            legend_title="Class",
            xaxis=dict(range=[0, df["fare"].quantile(0.95)])  # 이상치 때문에 95% 분위수까지만 표시
        )
        st.plotly_chart(fig_fare, use_container_width=True)

    st.markdown("---")

    # -------------------------
    # Heatmap: Pclass × Gender Survival Rate
    # -------------------------
    st.markdown("#### 🔥 Survival Rate Heatmap (Class vs Gender)")
    if "pclass" in df.columns and "sex" in df.columns and "survived" in df.columns:
        heatmap_data = (
            df.groupby(["pclass", "sex"])["survived"]
            .mean()
            .mul(100)
            .reset_index()
        )
        fig_heatmap = px.density_heatmap(
            heatmap_data,
            x="pclass",
            y="sex",
            z="survived",
            color_continuous_scale="Viridis",
            labels={"pclass": "Passenger Class", "sex": "Gender", "survived": "Survival Rate (%)"},
        )
        st.plotly_chart(fig_heatmap, use_container_width=True)



with col[2]:
    st.markdown("### 🔎 Insights")

    df = st.session_state["filtered_df"]

    # -------------------------
    # Top Group by Survival (Pclass × Sex)
    # -------------------------
    st.markdown("#### 🏆 Top Groups by Survival")
    if "pclass" in df.columns and "sex" in df.columns and "survived" in df.columns:
        group_stats = (
            df.groupby(["pclass", "sex"])["survived"]
            .mean()
            .mul(100)
            .reset_index()
            .rename(columns={"survived": "Survival Rate (%)"})
        )
        # Top 1 & Bottom 1
        top_group = group_stats.loc[group_stats["Survival Rate (%)"].idxmax()]
        bottom_group = group_stats.loc[group_stats["Survival Rate (%)"].idxmin()]

        st.success(
            f"**Highest Survival:** {top_group['sex'].capitalize()} in Class {top_group['pclass']} "
            f"→ {top_group['Survival Rate (%)']:.1f}%"
        )
        st.error(
            f"**Lowest Survival:** {bottom_group['sex'].capitalize()} in Class {bottom_group['pclass']} "
            f"→ {bottom_group['Survival Rate (%)']:.1f}%"
        )

    st.markdown("---")

    # -------------------------
    # Age Group Survival (Bar Chart)
    # -------------------------
    st.markdown("#### 👶🧓 Survival by Age Group")
    if "age" in df.columns and "survived" in df.columns:
        df_age = df.copy()
        df_age["age_group"] = pd.cut(
            df_age["age"],
            bins=[0, 12, 18, 30, 50, 80],
            labels=["Child (0-12)", "Teen (13-18)", "Young Adult (19-30)", "Adult (31-50)", "Senior (51-80)"]
        )
        age_survival = (
            df_age.groupby("age_group")["survived"]
            .mean()
            .mul(100)
            .reset_index()
            .rename(columns={"survived": "Survival Rate (%)"})
        )

        fig_age_group = px.bar(
            age_survival,
            x="age_group",
            y="Survival Rate (%)",
            text="Survival Rate (%)",
            color="age_group",
            labels={"age_group": "Age Group"},
        )
        fig_age_group.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        st.plotly_chart(fig_age_group, use_container_width=True)

    st.markdown("---")

    # -------------------------
    # About Section
    # -------------------------
    st.markdown("### ℹ️ About this Dashboard")
    st.info(
        """
        **Dataset:** Titanic Passenger Dataset (Kaggle)  
        **Purpose:** 탐승객 생존률을 다양한 기준(성별, 객실 등급, 나이 등)으로 분석  
        **Notes:**  
        - Survival = 1 (생존), 0 (사망)  
        - Passenger Class (Pclass) → 1=1등석, 2=2등석, 3=3등석  
        - Gender, Age, Fare 등은 필터로 조정 가능  
        """
    )
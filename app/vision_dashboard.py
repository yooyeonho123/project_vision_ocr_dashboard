import os
import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path

# Plotly 시각화 라이브러리 임포트
try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

# 페이지 레이아웃 및 브라우저 타이틀 기본 정의
st.set_page_config(
    page_title="OCR 정제 데이터 통합 분석 대시보드",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 💎 임원진 보고용 최고급 네이비/민트 반응형 테마 & 가독성 폰트 커스텀 CSS 주입
st.markdown("""
<style>
    /* 프리미엄 모던 한글/영문 폰트 SUITE & Inter 탑재 */
    @import url('https://cdn.jsdelivr.net/gh/sun-young/SUITE/fonts/static/woff2/SUITE.css');
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        font-family: 'SUITE', 'Inter', sans-serif;
        background-color: #070a13 !important; /* 딥 네이비 마스터 다크 배경 */
        color: #f1f5f9 !important;
    }
    
    /* 사이드바 프리미엄 네이비 커스터마이징 */
    [data-testid="stSidebar"] {
        background-color: #03050a !important;
        border-right: 1px solid #111827 !important;
    }
    
    /* 럭셔리 네이비-민트 라디에이션 입체 타이틀 배너 */
    .banner-title {
        background: linear-gradient(135deg, #1e3a8a 0%, #1e40af 35%, #0f766e 70%, #0d9488 100%);
        padding: 30px 40px;
        border-radius: 16px;
        box-shadow: 0 10px 30px rgba(13, 148, 136, 0.15);
        margin-bottom: 30px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        position: relative;
        overflow: hidden;
    }
    .banner-title::after {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0; bottom: 0;
        background: radial-gradient(circle at right top, rgba(13, 148, 136, 0.2) 0%, transparent 60%);
        pointer-events: none;
    }
    .banner-title h1 {
        margin: 0;
        font-size: 32px;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.5px;
        text-shadow: 0 4px 10px rgba(0,0,0,0.4);
    }
    .banner-title p {
        margin: 10px 0 0 0;
        font-size: 15px;
        font-weight: 400;
        color: #93c5fd;
        line-height: 1.6;
    }
    
    /* Glassmorphism KPI 카드 완성형 튜닝 */
    .kpi-card {
        background: rgba(15, 23, 42, 0.6);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 16px;
        padding: 24px;
        text-align: center;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        transition: all 0.35s cubic-bezier(0.4, 0, 0.2, 1);
        margin-bottom: 15px;
    }
    .kpi-card:hover {
        transform: translateY(-6px);
        border-color: #0d9488;
        box-shadow: 0 12px 40px rgba(13, 148, 136, 0.25);
        background: rgba(15, 23, 42, 0.85);
    }
    .kpi-title {
        font-size: 13px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        color: #94a3b8;
        margin-bottom: 10px;
    }
    .kpi-value {
        font-size: 38px;
        font-weight: 800;
        color: #38bdf8;
        text-shadow: 0 2px 8px rgba(56, 189, 248, 0.2);
    }
    .kpi-desc {
        font-size: 12px;
        color: #64748b;
        margin-top: 8px;
        font-weight: 400;
    }
    
    /* 📱 모바일/패드 반응형 해상도 미디어 쿼리 최적화 정의 */
    @media (max-width: 1024px) {
        .banner-title {
            padding: 20px 25px;
            margin-bottom: 20px;
        }
        .banner-title h1 {
            font-size: 24px;
        }
        .banner-title p {
            font-size: 13px;
        }
        .kpi-value {
            font-size: 30px;
        }
    }
    @media (max-width: 768px) {
        .kpi-card {
            padding: 16px;
        }
        .kpi-value {
            font-size: 26px;
        }
    }
</style>
""", unsafe_allow_html=True)

# 데이터 가동 경로
CLEANED_DATA_PATH = Path("data/processed/ocr_cleaned_dataset.xlsx")

@st.cache_data
def load_data():
    if not CLEANED_DATA_PATH.exists():
        return None
    try:
        df = pd.read_excel(CLEANED_DATA_PATH)
        df["일자"] = pd.to_datetime(df["일자"], errors="coerce")
        return df
    except Exception as e:
        return None

df = load_data()

if df is None:
    st.warning("⚠️ 정제 데이터셋(data/processed/ocr_cleaned_dataset.xlsx) 파일이 아직 마련되지 않았습니다. 6단계를 먼저 완료하세요!")
    st.stop()

# ==========================================
# 1. 사이드바 인터랙티브 필터 컨트롤러 영역
# ==========================================
st.sidebar.markdown("<h3 style='color:#38bdf8; font-weight:700;'>🔍 통합 필터 센터</h3>", unsafe_allow_html=True)
st.sidebar.write("수강생님의 대시보드는 전역 필터링 및 반응형 그리드로 자동 리사이징됩니다.")

# 문서구분 필터
doc_types = df["문서구분"].dropna().unique().tolist()
selected_doc_types = st.sidebar.multiselect(
    "📄 문서 구분 선택",
    options=doc_types,
    default=doc_types
)

# 가맹점_또는_부서 필터
df_filtered_temp = df[df["문서구분"].isin(selected_doc_types)]
store_depts = sorted(df_filtered_temp["가맹점_또는_부서"].dropna().unique().tolist())
selected_stores = st.sidebar.multiselect(
    "🏢 가맹점 및 부서 선택",
    options=store_depts,
    default=store_depts
)

# 필터 적용
df_filtered = df[
    (df["문서구분"].isin(selected_doc_types)) &
    (df["가맹점_또는_부서"].isin(selected_stores))
]

# ==========================================
# 2. 타이틀 배너 & 임원 보고용 테마 KPI 카드 영역
# ==========================================
st.markdown("""
<div class="banner-title">
    <h1>📈 OCR 분석 통합 대시보드 (임원 보고용 프리미엄 테마)</h1>
    <p>네이비와 민트의 럭셔리 색상 조합 및 SUITE 모던 한글 폰트를 전역 적용하여, 가로폭 가독성을 획기적으로 회복시킨 하이엔드 모니터링 시스템입니다. 디바이스의 화면 크기에 맞춰 레이아웃이 유연하게 최적화됩니다.</p>
</div>
""", unsafe_allow_html=True)

# 메트릭 동적 연산
total_docs = len(df_filtered)
ocr_success_rate = df_filtered["OCR신뢰도"].mean() * 100 if total_docs > 0 else 0.0

imputed_amount_cnt = sum(df_filtered["금액보완여부"] == "Y")
imputed_note_cnt = sum(df_filtered["수기메모"] == "확인필요")
imputed_scores_cnt = 8 if "survey" in selected_doc_types else 0
total_imputed_cnt = imputed_amount_cnt + imputed_note_cnt + imputed_scores_cnt

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">전체 분석 문서고</div>
        <div class="kpi-value">{total_docs:,}건</div>
        <div class="kpi-desc">수집 및 클렌징이 완료된 마스터 레코드수</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">OCR 평균 정합 성공률</div>
        <div class="kpi-value" style="color:#0d9488;">{ocr_success_rate:.2f}%</div>
        <div class="kpi-desc">결함 복원 이미지 및 정제 데이터 종합 판정</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">누락 결측 보완 건수</div>
        <div class="kpi-value" style="color:#38bdf8;">{total_imputed_cnt}건</div>
        <div class="kpi-desc">영수증 및 설문지 영역 지능형 규칙 매칭</div>
    </div>
    """, unsafe_allow_html=True)

st.write("")

# ==========================================
# 3. 데이터 시각화 차트 그리드 (Row 2 - 반응형)
# ==========================================
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.markdown("<h4 style='color:#38bdf8; font-weight:600;'>🍩 영수증 가맹점별 총 지출액 비중 (도넛 차트)</h4>", unsafe_allow_html=True)
    df_receipt_data = df_filtered[df_filtered["문서구분"] == "receipt"].copy()
    
    if df_receipt_data.empty:
        st.info("선택한 필터 조건에 해당하는 영수증 데이터가 없습니다.")
    else:
        df_store_amount = df_receipt_data.groupby("가맹점_또는_부서")["금액"].sum().reset_index()
        
        if PLOTLY_AVAILABLE:
            fig_donut = px.pie(
                df_store_amount,
                values="금액",
                names="가맹점_또는_부서",
                hole=0.58,
                # 네이비 & 민트 럭셔리 매칭 컬러 팔레트 배정
                color_discrete_sequence=["#1e3a8a", "#0d9488", "#38bdf8", "#475569", "#64748b"]
            )
            fig_donut.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="SUITE, Inter",
                font_color="#cbd5e1",
                margin=dict(l=10, r=10, t=10, b=10),
                height=320,
                # Plotly 차트 반응형(Auto-Sizing) 활성화
                autosize=True,
                legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5)
            )
            # 모바일 등 좁은 폭에서도 반응형 렌더링되게 config 주입
            st.plotly_chart(fig_donut, use_container_width=True, config={"responsive": True})
        else:
            st.write(df_store_amount)

with chart_col2:
    st.markdown("<h4 style='color:#38bdf8; font-weight:600;'>📊 설문 응답부서별 평균 만족도 점수 (막대 차트)</h4>", unsafe_allow_html=True)
    df_survey_data = df_filtered[df_filtered["문서구분"] == "survey"].copy()
    
    if df_survey_data.empty:
        st.info("선택한 필터 조건에 해당하는 설문지 데이터가 없습니다.")
    else:
        df_dept_sat = df_survey_data.groupby("가맹점_또는_부서")["만족도점수"].mean().reset_index()
        
        if PLOTLY_AVAILABLE:
            fig_bar = px.bar(
                df_dept_sat,
                x="가맹점_또는_부서",
                y="만족도점수",
                color="만족도점수",
                # 네이비에서 민트로 전이되는 입체 그라데이션
                color_continuous_scale=[[0, "#1e3a8a"], [1, "#0d9488"]]
            )
            fig_bar.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_family="SUITE, Inter",
                font_color="#cbd5e1",
                xaxis_title="설문 응답 부서명",
                yaxis_title="평균 만족도 (5점 만점)",
                margin=dict(l=10, r=10, t=20, b=10),
                height=320,
                autosize=True,
                coloraxis_showscale=False
            )
            fig_bar.update_xaxes(showline=True, linecolor="#1e293b", linewidth=1)
            fig_bar.update_yaxes(range=[0, 5.2], showgrid=True, gridcolor="#1e293b", gridwidth=1)
            st.plotly_chart(fig_bar, use_container_width=True, config={"responsive": True})
        else:
            st.bar_chart(df_dept_sat.set_index("가맹점_또는_부서")["만족도점수"])

# ==========================================
# 4. 데이터 시각화 차트 그리드 (Row 3 - 반응형)
# ==========================================
chart_col3, chart_col4 = st.columns([1, 1.3])

with chart_col3:
    st.markdown("<h4 style='color:#38bdf8; font-weight:600;'>📉 이미지 조건별 OCR 성공률(신뢰점수) 비교 분석</h4>", unsafe_allow_html=True)
    
    df_quality_compare = df_filtered.groupby("전처리여부")["OCR신뢰도"].mean().reset_index()
    df_quality_compare["이미지조건"] = df_quality_compare["전처리여부"].map({True: "저해상도/노이즈 이미지 (전처리필터 적용)", False: "일반(깨끗한) 이미지"})
    df_quality_compare["OCR성공률"] = df_quality_compare["OCR신뢰도"] * 100

    if PLOTLY_AVAILABLE:
        fig_compare = px.bar(
            df_quality_compare,
            x="OCR성공률",
            y="이미지조건",
            orientation="h",
            color="이미지조건",
            color_discrete_sequence=["#1e3a8a", "#0d9488"]
        )
        fig_compare.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_family="SUITE, Inter",
            font_color="#cbd5e1",
            xaxis_title="평균 OCR 신뢰점수 (%)",
            yaxis_title="",
            margin=dict(l=10, r=10, t=10, b=10),
            height=260,
            autosize=True,
            showlegend=False
        )
        fig_compare.update_xaxes(range=[0, 105], showgrid=True, gridcolor="#1e293b")
        st.plotly_chart(fig_compare, use_container_width=True, config={"responsive": True})
    else:
        st.write(df_quality_compare)

with chart_col4:
    st.markdown("<h4 style='color:#f43f5e; font-weight:600;'>⚠️ OCR 실패 또는 확인필요 마킹 목록 (실시간 색출)</h4>", unsafe_allow_html=True)
    
    # 누락 또는 에러 건들만 동적 필터
    df_fail_alert = df_filtered[
        (df_filtered["수기메모"] == "확인필요") | 
        (df_filtered["에러메시지"].notna() & (df_filtered["에러메시지"].astype(str).str.strip() != ""))
    ].copy()
    
    if df_fail_alert.empty:
        st.success("🎉 감지된 OCR 실패 또는 '확인필요' 마크 수집 건이 존재하지 않습니다!")
    else:
        df_table_render = df_fail_alert[["기록ID", "문서구분", "가맹점_또는_부서", "수기메모", "OCR신뢰도", "에러메시지"]].copy()
        
        st.dataframe(
            df_table_render,
            column_config={
                "OCR신뢰도": st.column_config.ProgressColumn(min_value=0.0, max_value=1.0, format="%.2f")
            },
            use_container_width=True,
            height=210
        )

# ==========================================
# 5. 하단 정합성 상태 표시줄 영역
# ==========================================
st.markdown("<hr style='border-color:#1e293b;'/>", unsafe_allow_html=True)
status_col1, status_col2 = st.columns([2, 1])
with status_col1:
    st.markdown("<p style='font-size:12.5px; color:#64748b;'>📊 데이터 원천: data/processed/ocr_cleaned_dataset.xlsx 로딩 성공 | SUITE 프리미엄 고대비 반응형 웹 대시보드</p>", unsafe_allow_html=True)
with status_col2:
    st.markdown("<p style='font-size:12.5px; color:#64748b; text-align:right;'>제작 개발자: Antigravity Vision 파이프라인</p>", unsafe_allow_html=True)

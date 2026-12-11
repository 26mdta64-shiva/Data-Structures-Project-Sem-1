import html

import streamlit as st


def apply_custom_css():
    st.markdown(
        """
        <style>
        :root {
            --ll-navy: #0F172A;
            --ll-red: #D6284F;
            --ll-bg: #F8FAFC;
            --ll-surface: #FFFFFF;
            --ll-text: #172033;
            --ll-muted: #64748B;
            --ll-border: #E2E8F0;
            --ll-success: #16A34A;
            --ll-warning: #F59E0B;
            --ll-info: #2563EB;
            --ll-radius: 12px;
        }

        html, body, [class*="css"] {
            font-family: Inter, ui-sans-serif, system-ui, -apple-system,
                BlinkMacSystemFont, "Segoe UI", sans-serif;
            color: var(--ll-text);
        }
        .stApp { background: var(--ll-bg); color: var(--ll-text); }
        .block-container {
            max-width: 1500px;
            padding: 4.25rem 2rem 3rem;
        }
        #MainMenu, footer, [data-testid="stDecoration"] { display: none; }

        h1, h2, h3 { color: var(--ll-navy); letter-spacing: -0.02em; }
        h1 { font-size: 1.8rem !important; font-weight: 700 !important; }
        h2 { font-size: 1.35rem !important; font-weight: 700 !important; }
        h3 { font-size: 1.05rem !important; font-weight: 650 !important; }
        p, label, [data-testid="stMarkdownContainer"] { color: var(--ll-text); }
        [data-testid="stCaptionContainer"] { color: var(--ll-muted); }

        [data-testid="stTabs"] [data-baseweb="tab-list"] {
            gap: 0.2rem;
            border-bottom: 1px solid var(--ll-border);
            background: var(--ll-surface);
            padding: 0.25rem 0.35rem 0;
            border-radius: 12px 12px 0 0;
            overflow-x: auto;
            scrollbar-width: thin;
        }
        [data-testid="stTabs"] [data-baseweb="tab"] {
            height: auto;
            min-height: 46px;
            padding: 0.65rem 0.85rem;
            color: var(--ll-muted);
            font-size: 0.84rem;
            white-space: nowrap;
            border-radius: 8px 8px 0 0;
        }
        [data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] {
            color: var(--ll-red);
            font-weight: 700;
            border-bottom: 3px solid var(--ll-red);
            background: #FFF7F8;
        }
        [data-testid="stTabs"] [data-testid="stTabContent"] {
            padding: 1.4rem 0.2rem 0;
        }

        .stButton > button, .stFormSubmitButton > button {
            min-height: 40px;
            border: 1px solid var(--ll-border);
            border-radius: 8px;
            color: var(--ll-navy);
            background: var(--ll-surface);
            font-weight: 600;
            transition: background-color 120ms ease, border-color 120ms ease;
        }
        .stButton > button:hover, .stFormSubmitButton > button:hover {
            color: var(--ll-red);
            border-color: var(--ll-red);
            background: #FFF7F8;
        }
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {
            color: #fff;
            border-color: var(--ll-red);
            background: var(--ll-red);
        }
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover {
            color: #fff;
            background: #B91F41;
        }
        .stTextInput input, .stNumberInput input, .stDateInput input,
        [data-baseweb="select"] > div, [data-baseweb="textarea"] {
            border-radius: 8px !important;
            border-color: var(--ll-border) !important;
            background: #fff !important;
        }
        [data-testid="stMetric"] {
            padding: 1rem 1.1rem;
            border: 1px solid var(--ll-border);
            border-radius: var(--ll-radius);
            background: var(--ll-surface);
        }
        [data-testid="stMetricLabel"] { color: var(--ll-muted); }
        [data-testid="stMetricValue"] { color: var(--ll-navy); font-weight: 700; }
        [data-testid="stDataFrame"], [data-testid="stTable"] {
            border: 1px solid var(--ll-border);
            border-radius: 10px;
            overflow: hidden;
            background: #fff;
        }
        div[data-testid="stForm"] {
            padding: 1rem;
            border: 1px solid var(--ll-border);
            border-radius: var(--ll-radius);
            background: #fff;
        }
        [data-testid="stAlert"] {
            border-radius: 9px;
            border-width: 1px;
        }
        [data-testid="stExpander"] {
            border: 1px solid var(--ll-border);
            border-radius: 10px;
            background: #fff;
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            border-color: var(--ll-border);
            border-radius: var(--ll-radius);
        }
        [data-testid="stGraphVizChart"] {
            width: 100%;
            max-width: 720px;
            margin-inline: auto;
            overflow-x: auto;
            border: 1px solid var(--ll-border);
            border-radius: 10px;
            background: #fff;
        }
        hr { border-color: var(--ll-border); }

        .ll-page-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 1rem;
            margin: 0.1rem 0 1.2rem;
        }
        .ll-app-brand {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
            margin: -0.2rem 0 0.9rem;
            padding: 0.15rem 0 0.7rem;
            border-bottom: 1px solid var(--ll-border);
        }
        .ll-brand-lockup {
            display: flex;
            align-items: center;
            gap: 0.65rem;
        }
        .ll-brand-mark {
            display: grid;
            place-items: center;
            width: 34px;
            height: 34px;
            border-radius: 9px;
            background: var(--ll-red);
            color: #fff;
            font-size: 0.88rem;
            font-weight: 800;
            letter-spacing: -0.04em;
        }
        .ll-brand-name {
            color: var(--ll-navy);
            font-size: 0.95rem;
            font-weight: 750;
            line-height: 1.1;
        }
        .ll-brand-subtitle {
            margin-top: 0.15rem;
            color: var(--ll-muted);
            font-size: 0.69rem;
            letter-spacing: 0.04em;
            text-transform: uppercase;
        }
        .ll-page-title {
            margin: 0;
            color: var(--ll-navy);
            font-size: 1.75rem;
            line-height: 1.25;
            font-weight: 750;
            letter-spacing: -0.03em;
        }
        .ll-page-description {
            max-width: 780px;
            margin-top: 0.35rem;
            color: var(--ll-muted);
            font-size: 0.94rem;
            line-height: 1.5;
        }
        .ll-status {
            display: inline-flex;
            flex: 0 0 auto;
            align-items: center;
            gap: 0.45rem;
            padding: 0.42rem 0.68rem;
            color: #166534;
            background: #F0FDF4;
            border: 1px solid #BBF7D0;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 650;
        }
        .ll-page-header .ll-status { display: none; }
        .ll-status-dot {
            width: 7px;
            height: 7px;
            background: var(--ll-success);
            border-radius: 50%;
        }
        .ll-section-heading {
            margin: 0.4rem 0 0.75rem;
            color: var(--ll-navy);
            font-size: 1.08rem;
            font-weight: 700;
        }
        .ll-panel {
            height: 100%;
            padding: 1rem 1.05rem;
            border: 1px solid var(--ll-border);
            border-radius: var(--ll-radius);
            background: var(--ll-surface);
        }
        .ll-panel-title {
            margin-bottom: 0.45rem;
            color: var(--ll-navy);
            font-size: 0.96rem;
            font-weight: 700;
        }
        .ll-panel-copy {
            color: var(--ll-muted);
            font-size: 0.86rem;
            line-height: 1.5;
        }
        .ll-kpi-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.85rem;
            margin: 0.8rem 0 1.25rem;
        }
        .ll-kpi {
            min-width: 0;
            padding: 1rem 1.05rem;
            border: 1px solid var(--ll-border);
            border-top: 3px solid var(--ll-kpi-color, var(--ll-info));
            border-radius: 11px;
            background: #fff;
        }
        .ll-kpi-label {
            color: var(--ll-muted);
            font-size: 0.81rem;
            font-weight: 600;
        }
        .ll-kpi-value {
            margin-top: 0.3rem;
            color: var(--ll-navy);
            font-size: 1.85rem;
            font-weight: 750;
            line-height: 1.15;
        }
        .ll-kpi-note {
            margin-top: 0.25rem;
            color: var(--ll-muted);
            font-size: 0.76rem;
        }
        .ll-request-kpi-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.85rem;
            margin: 0.8rem 0 1.25rem;
        }
        .ll-request-kpi {
            padding: 1rem 1.05rem;
            border: 1px solid var(--ll-border);
            border-top: 3px solid var(--urgency-color, var(--ll-info));
            border-radius: 11px;
            background: #fff;
        }
        .ll-request-kpi-label {
            color: var(--ll-muted);
            font-size: 0.81rem;
            font-weight: 600;
        }
        .ll-request-kpi-value {
            margin-top: 0.3rem;
            color: var(--ll-navy);
            font-size: 1.85rem;
            font-weight: 750;
            line-height: 1.15;
        }
        .ll-workflow {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.75rem;
            margin: 0.6rem 0 0.25rem;
        }
        .ll-workflow-step {
            padding: 0.85rem;
            border: 1px solid var(--ll-border);
            border-radius: 10px;
            background: #fff;
        }
        .ll-workflow-title {
            color: var(--ll-navy);
            font-size: 0.86rem;
            font-weight: 700;
        }
        .ll-workflow-copy {
            margin-top: 0.25rem;
            color: var(--ll-muted);
            font-size: 0.77rem;
            line-height: 1.4;
        }
        .ll-overflow-wrap { width: 100%; overflow-x: auto; }
        .ll-badge {
            display: inline-flex;
            align-items: center;
            padding: 0.22rem 0.5rem;
            border-radius: 999px;
            background: #EFF6FF;
            color: #1D4ED8;
            font-size: 0.75rem;
            font-weight: 650;
        }

        @media (max-width: 900px) {
            .block-container { padding: 4.25rem 1.15rem 2.5rem; }
            .ll-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
            .ll-request-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
            .ll-workflow { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        @media (max-width: 560px) {
            .block-container { padding: 4rem 0.7rem 2rem; }
            .ll-page-header { display: block; }
            .ll-brand-subtitle { font-size: 0.62rem; }
            .ll-brand-mark { width: 31px; height: 31px; }
            .ll-page-title { font-size: 1.45rem; }
            .ll-status { margin-top: 0.65rem; }
            .ll-kpi-grid { gap: 0.55rem; }
            .ll-kpi { padding: 0.8rem; }
            .ll-kpi-value { font-size: 1.55rem; }
            .ll-request-kpi-value { font-size: 1.55rem; }
            .ll-request-kpi-grid { gap: 0.55rem; }
            .ll-workflow { grid-template-columns: 1fr; }
            div[data-testid="stForm"] { padding: 0.75rem; }
            [data-testid="stTabs"] [data-baseweb="tab"] {
                padding: 0.55rem 0.65rem;
                font-size: 0.78rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, description: str):
    safe_title = html.escape(title)
    safe_description = html.escape(description)
    st.markdown(
        f"""
        <div class="ll-page-header">
            <div>
                <div class="ll-page-title">{safe_title}</div>
                <div class="ll-page-description">{safe_description}</div>
            </div>
            <div class="ll-status">
                <span class="ll-status-dot"></span>
                System active
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def app_brand():
    st.markdown(
        """
        <div class="ll-app-brand">
            <div class="ll-brand-lockup">
                <div class="ll-brand-mark" aria-label="LifeLink">LL</div>
                <div>
                    <div class="ll-brand-name">LifeLink</div>
                    <div class="ll-brand-subtitle">Smart Blood Bank · Algorithm Lab</div>
                </div>
            </div>
            <div class="ll-status">
                <span class="ll-status-dot"></span>
                System active
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_heading(title: str, description: str = ""):
    st.markdown(
        f'<div class="ll-section-heading">{html.escape(title)}</div>',
        unsafe_allow_html=True,
    )
    if description:
        st.caption(description)

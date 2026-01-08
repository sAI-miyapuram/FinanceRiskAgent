import streamlit as st
import asyncio
import json
import os
import httpx
import nest_asyncio
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from pathlib import Path
import sys
import base64
import yfinance as yf

# Apply nest_asyncio
nest_asyncio.apply()

# Add current directory to path for imports
sys.path.append(os.getcwd())

from agents.graph import agent_graph
from mcp_server.config import settings

# --- Page Configuration ---
st.set_page_config(
    page_title="Company Risk Checker - Simple & Easy",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Design System Constants ---
PRIMARY_COLOR = "#6366f1"  # Indigo
ACCENT_COLOR = "#a855f7"   # Purple
BG_DARK = "#0f172a"        # Slate 900
GLASS_BG = "rgba(30, 41, 59, 0.7)"
TEXT_PRIMARY = "#f8fafc"
TEXT_SECONDARY = "#94a3b8"
SUCCESS_COLOR = "#10b981"
WARNING_COLOR = "#f59e0b"
DANGER_COLOR = "#ef4444"

# --- Helper Functions ---
def get_risk_emoji(severity):
    """Return emoji based on risk severity"""
    emoji_map = {
        "low": "✅",
        "medium": "⚠️",
        "high": "🔴",
        "critical": "🚨"
    }
    return emoji_map.get(severity.lower(), "ℹ️")

def get_risk_color(severity):
    """Return color based on risk severity"""
    color_map = {
        "low": SUCCESS_COLOR,
        "medium": WARNING_COLOR,
        "high": DANGER_COLOR,
        "critical": "#dc2626"
    }
    return color_map.get(severity.lower(), TEXT_SECONDARY)

def simplify_risk_type(risk_type):
    """Convert technical risk types to plain language"""
    simple_map = {
        "market": "Market & Competition",
        "operational": "Business Operations",
        "financial": "Money & Finances",
        "regulatory": "Legal & Compliance",
        "strategic": "Strategy & Planning",
        "reputational": "Brand & Reputation",
        "cybersecurity": "Technology & Security",
        "environmental": "Environment & Climate"
    }
    return simple_map.get(risk_type.lower(), risk_type.title())

def get_risk_explanation(severity):
    """Provide plain language explanation of risk levels"""
    explanations = {
        "low": "This is a minor concern. The company is managing this well.",
        "medium": "This needs attention. The company should monitor this carefully.",
        "high": "This is a significant problem that could impact the company.",
        "critical": "This is a serious threat that requires immediate action."
    }
    return explanations.get(severity.lower(), "Risk level assessment")

def calculate_overall_risk_level(risks):
    """Calculate overall risk level from all risks"""
    if not risks:
        return "unknown", 0
    
    severity_scores = {"low": 1, "medium": 2, "high": 3, "critical": 4}
    total_score = sum(severity_scores.get(r.get("severity", "low").lower(), 1) for r in risks)
    avg_score = total_score / len(risks)
    
    if avg_score >= 3.5:
        return "critical", avg_score
    elif avg_score >= 2.5:
        return "high", avg_score
    elif avg_score >= 1.5:
        return "medium", avg_score
    else:
        return "low", avg_score

@st.cache_data(ttl=300)
def get_stock_data(ticker, period="6mo"):
    """Fetch stock price data from yfinance"""
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        
        if df.empty:
            return None
        
        # Get current info
        info = stock.info
        
        return {
            "history": df,
            "current_price": info.get("currentPrice", df['Close'].iloc[-1]),
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "dividend_yield": info.get("dividendYield"),
            "52_week_high": info.get("fiftyTwoWeekHigh"),
            "52_week_low": info.get("fiftyTwoWeekLow"),
            "company_name": info.get("longName", ticker)
        }
    except Exception as e:
        st.error(f"Error fetching stock data: {str(e)}")
        return None

def create_stock_chart(ticker, stock_data):
    """Create interactive stock price chart"""
    if not stock_data or stock_data["history"].empty:
        return None
    
    df = stock_data["history"]
    
    # Create candlestick chart
    fig = go.Figure()
    
    # Add candlestick
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df['Open'],
        high=df['High'],
        low=df['Low'],
        close=df['Close'],
        name=ticker,
        increasing_line_color=SUCCESS_COLOR,
        decreasing_line_color=DANGER_COLOR
    ))
    
    # Add volume bar chart
    fig.add_trace(go.Bar(
        x=df.index,
        y=df['Volume'],
        name='Volume',
        yaxis='y2',
        marker_color=PRIMARY_COLOR,
        opacity=0.3
    ))
    
    # Update layout
    fig.update_layout(
        title=f"{ticker} Stock Price",
        yaxis_title="Price (USD)",
        yaxis2=dict(
            title="Volume",
            overlaying='y',
            side='right'
        ),
        xaxis_rangeslider_visible=False,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': TEXT_PRIMARY},
        height=400,
        hovermode='x unified'
    )
    
    return fig

def format_large_number(num):
    """Format large numbers with K, M, B suffixes"""
    if num is None:
        return "N/A"
    
    if num >= 1_000_000_000:
        return f"${num/1_000_000_000:.2f}B"
    elif num >= 1_000_000:
        return f"${num/1_000_000:.2f}M"
    elif num >= 1_000:
        return f"${num/1_000:.2f}K"
    else:
        return f"${num:.2f}"

# --- Styling ---
def apply_custom_styles():
    st.markdown(f"""
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet">
    <style>
        /* Global Styles */
        .main {{
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            color: {TEXT_PRIMARY};
            font-family: 'Inter', sans-serif;
        }}
        [data-testid="stHeader"] {{
            background: rgba(0,0,0,0);
        }}
        [data-testid="stSidebar"] {{
            background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
            border-right: 2px solid rgba(99, 102, 241, 0.3);
        }}
        
        /* Typography */
        h1, h2, h3 {{
            color: {TEXT_PRIMARY} !important;
            font-weight: 700 !important;
            letter-spacing: -0.02em;
        }}
        
        /* Info Box */
        .info-box {{
            background: linear-gradient(135deg, rgba(99, 102, 241, 0.1) 0%, rgba(168, 85, 247, 0.1) 100%);
            border-left: 4px solid {PRIMARY_COLOR};
            padding: 16px;
            border-radius: 8px;
            margin: 16px 0;
        }}
        
        /* Glass Cards */
        .glass-card {{
            background: {GLASS_BG};
            backdrop-filter: blur(12px);
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 16px;
            padding: 24px;
            margin-bottom: 24px;
            transition: all 0.3s ease;
        }}
        .glass-card:hover {{
            transform: translateY(-4px);
            border-color: {PRIMARY_COLOR}55;
            box-shadow: 0 8px 32px rgba(99, 102, 241, 0.2);
        }}
        
        /* Risk Cards */
        .risk-card {{
            background: {GLASS_BG};
            backdrop-filter: blur(12px);
            border-left: 4px solid;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 16px;
            transition: all 0.3s ease;
        }}
        .risk-card:hover {{
            transform: translateX(8px);
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }}
        
        /* Risk Badges */
        .risk-badge {{
            display: inline-block;
            padding: 6px 16px;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}
        .badge-critical {{ background: rgba(220, 38, 38, 0.2); color: #fca5a5; border: 2px solid #dc2626; }}
        .badge-high {{ background: rgba(239, 68, 68, 0.2); color: #f87171; border: 2px solid #ef4444; }}
        .badge-medium {{ background: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 2px solid #f59e0b; }}
        .badge-low {{ background: rgba(16, 185, 129, 0.2); color: #34d399; border: 2px solid #10b881; }}
        
        /* Custom Button */
        div.stButton > button {{
            background: linear-gradient(135deg, {PRIMARY_COLOR} 0%, {ACCENT_COLOR} 100%);
            color: white;
            border: none;
            padding: 14px 28px;
            border-radius: 12px;
            font-weight: 700;
            width: 100%;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(99, 102, 241, 0.4);
            font-size: 1rem;
        }}
        div.stButton > button:hover {{
            transform: scale(1.05);
            box-shadow: 0 8px 25px rgba(99, 102, 241, 0.6);
            color: white;
        }}
        
        /* Metrics */
        [data-testid="stMetricValue"] {{
            font-size: 2.5rem !important;
            font-weight: 700 !important;
            color: {TEXT_PRIMARY} !important;
        }}
        
        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 24px;
            background-color: transparent;
            border-bottom: 2px solid rgba(255,255,255,0.1);
        }}
        .stTabs [data-baseweb="tab"] {{
            height: 60px;
            background-color: transparent !important;
            border: none !important;
            color: {TEXT_SECONDARY} !important;
            font-weight: 600 !important;
            font-size: 1.1rem !important;
            padding: 0 24px !important;
        }}
        .stTabs [aria-selected="true"] {{
            color: {PRIMARY_COLOR} !important;
            border-bottom: 3px solid {PRIMARY_COLOR} !important;
        }}
        
        /* Expander */
        .streamlit-expanderHeader {{
            background: {GLASS_BG};
            border-radius: 8px;
            font-weight: 600;
        }}
        
        /* Progress bars */
        .stProgress > div > div > div {{
            background: linear-gradient(90deg, {PRIMARY_COLOR}, {ACCENT_COLOR});
        }}
    </style>
    """, unsafe_allow_html=True)

apply_custom_styles()

# --- Data Loading ---
@st.cache_data
def load_stock_list():
    path = Path("utils/stocks.csv")
    if not path.exists():
        return pd.DataFrame({"Symbol": ["AAPL", "MSFT", "TSLA", "NVDA", "GOOGL"], 
                            "label": ["AAPL - Apple Inc.", "MSFT - Microsoft", "TSLA - Tesla, Inc.", "NVDA - NVIDIA", "GOOGL - Google"]})
    return pd.read_csv(path)

STOCK_DF = load_stock_list()

# --- Session State Initialization ---
if "history" not in st.session_state:
    st.session_state.history = []
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "is_analyzing" not in st.session_state:
    st.session_state.is_analyzing = False
if "current_ticker" not in st.session_state:
    st.session_state.current_ticker = ""

# --- API Interaction ---
async def call_chat_api(ticker, query, history):
    url = f"http://localhost:8000/api/chat"
    payload = {"ticker": ticker, "query": query, "history": history}
    async with httpx.AsyncClient(timeout=300.0) as client:
        response = await client.post(url, json=payload)
        return response.json()

async def run_agent_workflow(ticker):
    analysis_date = datetime.now().strftime("%Y-%m-%d")
    run_id = f"st_run_{ticker}_{int(datetime.now().timestamp())}"
    initial_state = {
        "ticker": ticker, "run_id": run_id, "analysis_date": analysis_date,
        "mcp_url": "http://localhost:8000", "filings_found": [], "chunks_indexed": 0,
        "risk_queries": [], "rag_results": {}, "risks": [], "risk_packet": {},
        "memo_content": "", "tool_calls": [], "errors": [], "status": "initialized"
    }
    try:
        return await agent_graph.ainvoke(initial_state)
    except Exception as e:
        return {"errors": [str(e)], "status": "failed"}

# --- Sidebar ---
with st.sidebar:
    st.markdown(f"""
        <div style='text-align: center; padding: 20px 0;'>
            <h1 style='font-size: 2.5rem; margin: 0;'>🛡️</h1>
            <h2 style='color: {PRIMARY_COLOR}; margin: 10px 0;'>Risk Checker</h2>
            <p style='color: {TEXT_SECONDARY}; font-size: 0.95rem;'>Simple Company Risk Analysis</p>
        </div>
    """, unsafe_allow_html=True)
    st.divider()
    
    st.markdown("### 📍 Step 1: Choose a Company")
    st.markdown("<p style='color: #94a3b8; font-size: 0.85rem; margin-top: -10px;'>Search or select from the list below</p>", unsafe_allow_html=True)
    
    selected_label = st.selectbox(
        "Company",
        options=STOCK_DF['label'].tolist(),
        index=int(STOCK_DF[STOCK_DF['Symbol'] == 'TSLA'].index[0]) if 'TSLA' in STOCK_DF['Symbol'].values else 0,
        label_visibility="collapsed"
    )
    ticker = selected_label.split(" - ")[0]
    company_name = " - ".join(selected_label.split(" - ")[1:])
    
    st.markdown(f"<div class='info-box'><strong>Selected:</strong> {company_name}</div>", unsafe_allow_html=True)
    
    st.divider()
    st.markdown("### 🚀 Step 2: Start Analysis")
    
    col_run, col_clear = st.columns(2)
    with col_run:
        if st.button("🔍 Check Risks", use_container_width=True):
            st.session_state.is_analyzing = True
            st.session_state.analysis_result = None
            st.session_state.history = []
            st.session_state.current_ticker = ticker
    with col_clear:
        if st.button("🔄 Clear", use_container_width=True):
            st.session_state.analysis_result = None
            st.session_state.history = []
            st.session_state.is_analyzing = False
            st.rerun()
    
    st.divider()
    st.markdown("### ℹ️ What This Does")
    st.markdown("""
    <div style='font-size: 0.85rem; color: #94a3b8;'>
    This tool analyzes official company documents (SEC filings) using AI to identify potential risks. 
    It's like having a financial expert review the company for you!
    </div>
    """, unsafe_allow_html=True)
    
    st.divider()
    st.markdown("### ✅ System Status")
    st.success("🤖 AI Analyst: Ready")
    st.info("⚡ GPU: Active")

# --- Main Dashboard ---
if st.session_state.is_analyzing:
    with st.status(f"🔍 Analyzing {company_name}...", expanded=True) as status:
        st.write("📋 Step 1: Checking for SEC filings...")
        st.write("📥 If needed, we'll fetch and index company documents")
        st.write("📄 Step 2: Reading company documents...")
        st.write("🤖 Step 3: AI is analyzing the data...")
        st.write("⏳ This may take 2-5 minutes for new companies...")
        result = asyncio.run(run_agent_workflow(ticker))
        st.session_state.analysis_result = result
        st.session_state.is_analyzing = False
        status.update(label="✅ Analysis Complete!", state="complete", expanded=False)

if st.session_state.analysis_result:
    res = st.session_state.analysis_result
    active_ticker = res.get("ticker", st.session_state.current_ticker or "Unknown")
    
    if res.get("errors") and not res.get("risks"):
        st.error(f"❌ Analysis failed: {res['errors'][0]}")
    else:
        # Calculate overall risk
        overall_level, overall_score = calculate_overall_risk_level(res.get("risks", []))
        
        # Header with Overall Risk Score
        st.markdown(f"""
            <div style='text-align: center; padding: 30px 0 20px 0;'>
                <h1 style='font-size: 2.5rem; margin-bottom: 10px;'>{active_ticker} Risk Report</h1>
                <p style='color: {TEXT_SECONDARY}; font-size: 1.1rem;'>Analysis completed on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
            </div>
        """, unsafe_allow_html=True)
        
        # Fetch stock market data
        stock_data = get_stock_data(active_ticker)
        
        # Company Overview Section with Stock Chart
        if stock_data:
            st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
            st.markdown("### 📈 Company Overview & Market Performance")
            
            # Key metrics row
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                current_price = stock_data.get("current_price")
                if current_price:
                    # Calculate price change
                    df = stock_data["history"]
                    if len(df) > 1:
                        prev_price = df['Close'].iloc[-2]
                        price_change = ((current_price - prev_price) / prev_price) * 100
                        delta_color = "normal" if price_change >= 0 else "inverse"
                        st.metric("Current Price", f"${current_price:.2f}", f"{price_change:+.2f}%", delta_color=delta_color)
                    else:
                        st.metric("Current Price", f"${current_price:.2f}")
            
            with col2:
                market_cap = stock_data.get("market_cap")
                st.metric("Market Cap", format_large_number(market_cap))
            
            with col3:
                pe_ratio = stock_data.get("pe_ratio")
                st.metric("P/E Ratio", f"{pe_ratio:.2f}" if pe_ratio else "N/A")
            
            with col4:
                high_52 = stock_data.get("52_week_high")
                st.metric("52W High", f"${high_52:.2f}" if high_52 else "N/A")
            
            with col5:
                low_52 = stock_data.get("52_week_low")
                st.metric("52W Low", f"${low_52:.2f}" if low_52 else "N/A")
            
            # Stock price chart
            st.markdown("<br>", unsafe_allow_html=True)
            chart = create_stock_chart(active_ticker, stock_data)
            if chart:
                st.plotly_chart(chart, use_container_width=True)
            
            st.markdown("</div>", unsafe_allow_html=True)
        
        # Overall Risk Gauge
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        col1, col2 = st.columns([1, 2])
        
        with col1:
            # Create gauge chart
            fig = go.Figure(go.Indicator(
                mode="gauge+number",
                value=overall_score,
                domain={'x': [0, 1], 'y': [0, 1]},
                title={'text': "Overall Risk Level", 'font': {'size': 20, 'color': TEXT_PRIMARY}},
                number={'font': {'size': 40, 'color': TEXT_PRIMARY}},
                gauge={
                    'axis': {'range': [0, 4], 'tickwidth': 1, 'tickcolor': TEXT_PRIMARY},
                    'bar': {'color': get_risk_color(overall_level)},
                    'bgcolor': "rgba(0,0,0,0)",
                    'borderwidth': 2,
                    'bordercolor': TEXT_PRIMARY,
                    'steps': [
                        {'range': [0, 1], 'color': 'rgba(16, 185, 129, 0.3)'},
                        {'range': [1, 2], 'color': 'rgba(245, 158, 11, 0.3)'},
                        {'range': [2, 3], 'color': 'rgba(239, 68, 68, 0.3)'},
                        {'range': [3, 4], 'color': 'rgba(220, 38, 38, 0.3)'}
                    ],
                    'threshold': {
                        'line': {'color': "white", 'width': 4},
                        'thickness': 0.75,
                        'value': overall_score
                    }
                }
            ))
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font={'color': TEXT_PRIMARY},
                height=300,
                margin=dict(l=20, r=20, t=50, b=20)
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown(f"""
                <div style='padding: 20px;'>
                    <h2 style='margin-top: 0;'>{get_risk_emoji(overall_level)} {overall_level.upper()} RISK</h2>
                    <p style='font-size: 1.2rem; color: {TEXT_SECONDARY}; line-height: 1.6;'>
                        {get_risk_explanation(overall_level)}
                    </p>
                    <hr style='border: 0; border-top: 1px solid rgba(255,255,255,0.1); margin: 20px 0;'>
                    <div style='display: grid; grid-template-columns: 1fr 1fr; gap: 20px;'>
                        <div>
                            <p style='color: {TEXT_SECONDARY}; margin: 0; font-size: 0.9rem;'>Total Risks Found</p>
                            <h3 style='margin: 5px 0; color: {PRIMARY_COLOR};'>{len(res.get("risks", []))}</h3>
                        </div>
                        <div>
                            <p style='color: {TEXT_SECONDARY}; margin: 0; font-size: 0.9rem;'>Critical Issues</p>
                            <h3 style='margin: 5px 0; color: {DANGER_COLOR};'>{sum(1 for r in res.get("risks", []) if r.get("severity", "").lower() in ["high", "critical"])}</h3>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Tabs for different views - Reorganized for better navigation
        tab1, tab2, tab3, tab4 = st.tabs(["🏠 Overview", "⚠️ Risk Analysis", "💬 Ask AI", "📄 Full Report"])
        
        with tab1:
            st.markdown("### 🎯 Company Overview & Quick Summary")
            
            # Quick risk summary
            st.markdown(f"""
                <div class='info-box'>
                    <strong>Quick Assessment:</strong> This analysis found <strong>{len(res.get("risks", []))}</strong> potential risk areas 
                    for {active_ticker}. The overall risk level is <strong>{overall_level.upper()}</strong>.
                </div>
            """, unsafe_allow_html=True)
            
            # Top 3 risks at a glance
            st.markdown("### 🔝 Top Concerns")
            risks = res.get("risks", [])
            top_risks = sorted(risks, key=lambda x: {"critical": 4, "high": 3, "medium": 2, "low": 1}.get(x.get("severity", "low").lower(), 0), reverse=True)[:3]
            
            for idx, risk in enumerate(top_risks, 1):
                severity = risk.get("severity", "unknown").lower()
                risk_color = get_risk_color(severity)
                risk_type = simplify_risk_type(risk.get("risk_type", "Unknown"))
                
                st.markdown(f"""
                    <div class='risk-card' style='border-left-color: {risk_color};'>
                        <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;'>
                            <h4 style='margin: 0;'>{get_risk_emoji(severity)} {idx}. {risk_type}</h4>
                            <span class='risk-badge badge-{severity}'>{severity}</span>
                        </div>
                        <p style='font-size: 1.05rem; color: {TEXT_SECONDARY}; margin-bottom: 10px;'>{risk.get('summary', 'No summary available')}</p>
                        <small style='color: {TEXT_SECONDARY};'>AI Confidence: {risk.get('confidence', 0)*100:.0f}%</small>
                    </div>
                """, unsafe_allow_html=True)
            
            # Quick stats
            st.markdown("### 📊 Risk Distribution")
            col1, col2 = st.columns(2)
            
            with col1:
                # Pie chart of risk severity
                severity_counts = {}
                for risk in risks:
                    sev = risk.get("severity", "unknown").title()
                    severity_counts[sev] = severity_counts.get(sev, 0) + 1
                
                if severity_counts:
                    fig = go.Figure(data=[go.Pie(
                        labels=list(severity_counts.keys()),
                        values=list(severity_counts.values()),
                        hole=0.4,
                        marker=dict(colors=[
                            get_risk_color(sev.lower()) for sev in severity_counts.keys()
                        ])
                    )])
                    fig.update_layout(
                        title="By Severity",
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        font={'color': TEXT_PRIMARY},
                        showlegend=True,
                        height=300
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # Bar chart by category
                risk_df = pd.DataFrame([
                    {
                        "Category": simplify_risk_type(r.get("risk_type", "Unknown")),
                        "Count": 1
                    } 
                    for r in risks
                ])
                
                if not risk_df.empty:
                    category_counts = risk_df.groupby("Category").count().reset_index()
                    fig = px.bar(
                        category_counts,
                        x="Category",
                        y="Count",
                        title="By Category",
                        template="plotly_dark",
                        color_discrete_sequence=[PRIMARY_COLOR]
                    )
                    fig.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        font={'color': TEXT_PRIMARY},
                        height=300
                    )
                    st.plotly_chart(fig, use_container_width=True)
        
        with tab2:
            st.markdown("### ⚠️ Detailed Risk Analysis")
            st.markdown(f"""
                <div class='info-box'>
                    <strong>Deep Dive:</strong> Explore all {len(res.get("risks", []))} identified risks organized by priority level. 
                    Click on each risk to see detailed explanations and AI reasoning.
                </div>
            """, unsafe_allow_html=True)
            
            # Group risks by severity
            risks_by_severity = {}
            for risk in res.get("risks", []):
                sev = risk.get("severity", "unknown").lower()
                if sev not in risks_by_severity:
                    risks_by_severity[sev] = []
                risks_by_severity[sev].append(risk)
            
            # Display risks by severity with expandable cards
            for severity in ["critical", "high", "medium", "low"]:
                if severity in risks_by_severity:
                    risks = risks_by_severity[severity]
                    st.markdown(f"### {get_risk_emoji(severity)} {severity.upper()} Priority ({len(risks)})")
                    
                    for idx, risk in enumerate(risks, 1):
                        risk_color = get_risk_color(severity)
                        risk_type = simplify_risk_type(risk.get("risk_type", "Unknown"))
                        
                        with st.expander(f"{idx}. {risk_type}", expanded=(severity in ["critical", "high"] and idx == 1)):
                            st.markdown(f"""
                                <div style='padding: 10px;'>
                                    <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;'>
                                        <span class='risk-badge badge-{severity}'>{severity}</span>
                                        <span style='color: {TEXT_SECONDARY};'>Confidence: {risk.get('confidence', 0)*100:.0f}%</span>
                                    </div>
                                    <h4 style='color: {PRIMARY_COLOR}; margin-top: 0;'>What's the issue?</h4>
                                    <p style='font-size: 1.05rem; line-height: 1.6;'>{risk.get('summary', 'No summary available')}</p>
                                    <h4 style='color: {PRIMARY_COLOR}; margin-top: 20px;'>Why does this matter?</h4>
                                    <p style='font-size: 1.05rem; line-height: 1.6; color: {TEXT_SECONDARY};'>{risk.get('reasoning', 'No reasoning available')}</p>
                                </div>
                            """, unsafe_allow_html=True)
                            
                            # Confidence bar
                            st.progress(risk.get('confidence', 0))
                            st.caption(f"AI Confidence: {risk.get('confidence', 0)*100:.0f}% - How sure the AI is about this risk")

        with tab3:
            st.markdown("### 💬 Chat with AI Risk Analyst")
            
            # Quick question buttons
            st.markdown("**🚀 Quick Questions** (Click to ask)")
            col1, col2 = st.columns(2)
            
            quick_questions = [
                "What are the top 3 risks I should know about?",
                "How risky is this company compared to others?",
                "Should I be worried about investing in this company?",
                "Explain the biggest risk in simple terms"
            ]
            
            with col1:
                if st.button(quick_questions[0], use_container_width=True, key="q1"):
                    st.session_state.pending_question = quick_questions[0]
                    st.rerun()
                if st.button(quick_questions[2], use_container_width=True, key="q3"):
                    st.session_state.pending_question = quick_questions[2]
                    st.rerun()
            
            with col2:
                if st.button(quick_questions[1], use_container_width=True, key="q2"):
                    st.session_state.pending_question = quick_questions[1]
                    st.rerun()
                if st.button(quick_questions[3], use_container_width=True, key="q4"):
                    st.session_state.pending_question = quick_questions[3]
                    st.rerun()
            
            st.divider()
            
            # Chat history with better formatting
            if st.session_state.history:
                st.markdown("**💭 Conversation History**")
                for idx, msg in enumerate(st.session_state.history):
                    # User message
                    with st.chat_message("user", avatar="👤"):
                        st.markdown(f"**{msg['user']}**")
                    
                    # AI response with better formatting
                    with st.chat_message("assistant", avatar="🤖"):
                        # Format the response with markdown
                        response = msg["assistant"]
                        
                        # Add some visual structure if response is long
                        if len(response) > 200:
                            st.markdown(f"""
                                <div style='background: rgba(99, 102, 241, 0.1); 
                                            padding: 15px; 
                                            border-radius: 10px; 
                                            border-left: 4px solid {PRIMARY_COLOR};
                                            line-height: 1.6;'>
                                    {response}
                                </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown(response)
            else:
                st.info("👋 **Start a conversation!** Ask me anything about the risks for this company.")
            
            # Handle pending question from quick buttons
            if hasattr(st.session_state, 'pending_question'):
                q = st.session_state.pending_question
                del st.session_state.pending_question
                
                with st.chat_message("user", avatar="👤"):
                    st.markdown(f"**{q}**")
                
                with st.spinner("🤔 AI is analyzing and preparing response..."):
                    try:
                        cr = asyncio.run(call_chat_api(active_ticker, q, st.session_state.history))
                        answer = cr.get("answer", "Sorry, I couldn't generate a response.")
                        st.session_state.history = cr.get("history", st.session_state.history + [{"user": q, "assistant": answer}])
                        
                        with st.chat_message("assistant", avatar="🤖"):
                            if len(answer) > 200:
                                st.markdown(f"""
                                    <div style='background: rgba(99, 102, 241, 0.1); 
                                                padding: 15px; 
                                                border-radius: 10px; 
                                                border-left: 4px solid {PRIMARY_COLOR};
                                                line-height: 1.6;'>
                                        {answer}
                                    </div>
                                """, unsafe_allow_html=True)
                            else:
                                st.markdown(answer)
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Oops! The AI analyst is temporarily unavailable. Please try again in a moment.")
                        st.caption(f"Error details: {str(e)}")
            
            # Chat input with better placeholder
            st.markdown("**✍️ Ask Your Own Question**")
            if q := st.chat_input("Type your question here... (e.g., 'What should I know before investing?')"):
                with st.chat_message("user", avatar="👤"):
                    st.markdown(f"**{q}**")
                
                with st.spinner("🤔 AI is analyzing and preparing response..."):
                    try:
                        cr = asyncio.run(call_chat_api(active_ticker, q, st.session_state.history))
                        answer = cr.get("answer", "Sorry, I couldn't generate a response.")
                        st.session_state.history = cr.get("history", st.session_state.history + [{"user": q, "assistant": answer}])
                        
                        with st.chat_message("assistant", avatar="🤖"):
                            if len(answer) > 200:
                                st.markdown(f"""
                                    <div style='background: rgba(99, 102, 241, 0.1); 
                                                padding: 15px; 
                                                border-radius: 10px; 
                                                border-left: 4px solid {PRIMARY_COLOR};
                                                line-height: 1.6;'>
                                        {answer}
                                    </div>
                                """, unsafe_allow_html=True)
                            else:
                                st.markdown(answer)
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Oops! The AI analyst is temporarily unavailable. Please try again in a moment.")
                        st.caption(f"Error details: {str(e)}")

        with tab4:
            st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
            st.markdown("### 📄 Executive Summary")
            
            if res.get("memo_content"):
                st.markdown(res["memo_content"])
            else:
                st.warning("⚠️ Full report is not available for this analysis.")
            
            st.markdown("</div>", unsafe_allow_html=True)
            
            # Download option
            if st.button("📥 Download Full Report (JSON)", use_container_width=True):
                st.download_button(
                    label="Download JSON Data",
                    data=json.dumps(res, indent=2),
                    file_name=f"{active_ticker}_risk_report_{datetime.now().strftime('%Y%m%d')}.json",
                    mime="application/json"
                )

else:
    # Landing Page
    banner_path = Path("finance_risk_banner_1767821893180.png")
    if banner_path.exists():
        st.image(str(banner_path), use_container_width=True)
    
    st.markdown(f"""
        <div style='text-align: center; padding: 40px 0;'>
            <h1 style='font-size: 3.5rem; background: linear-gradient(135deg, {PRIMARY_COLOR}, {ACCENT_COLOR}); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 20px;'>
                Company Risk Checker
            </h1>
            <p style='font-size: 1.3rem; color: {TEXT_PRIMARY}; max-width: 700px; margin: 0 auto 10px auto; font-weight: 600;'>
                Understand company risks in simple terms
            </p>
            <p style='font-size: 1.1rem; color: {TEXT_SECONDARY}; max-width: 600px; margin: 0 auto;'>
                Our AI reads thousands of company documents and explains the risks in plain English - no finance degree needed!
            </p>
        </div>
    """, unsafe_allow_html=True)
    
    # Feature cards
    st.markdown("### 🌟 How It Works")
    cols = st.columns(3)
    with cols[0]:
        st.markdown(f"""
            <div class='glass-card' style='text-align: center; height: 100%;'>
                <h2 style='font-size: 3rem; margin: 0;'>1️⃣</h2>
                <h3>Choose Company</h3>
                <p style='color: {TEXT_SECONDARY}; line-height: 1.6;'>
                    Select any major company from our list of Fortune 500 and S&P 500 companies.
                </p>
            </div>
        """, unsafe_allow_html=True)
    with cols[1]:
        st.markdown(f"""
            <div class='glass-card' style='text-align: center; height: 100%;'>
                <h2 style='font-size: 3rem; margin: 0;'>2️⃣</h2>
                <h3>AI Analysis</h3>
                <p style='color: {TEXT_SECONDARY}; line-height: 1.6;'>
                    Our AI reads official SEC filings and identifies potential risks automatically.
                </p>
            </div>
        """, unsafe_allow_html=True)
    with cols[2]:
        st.markdown(f"""
            <div class='glass-card' style='text-align: center; height: 100%;'>
                <h2 style='font-size: 3rem; margin: 0;'>3️⃣</h2>
                <h3>Simple Results</h3>
                <p style='color: {TEXT_SECONDARY}; line-height: 1.6;'>
                    Get easy-to-understand risk reports with clear explanations and visual charts.
                </p>
            </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # What you'll get
    st.markdown("### 📊 What You'll Get")
    cols = st.columns(2)
    with cols[0]:
        st.markdown(f"""<div class='glass-card'>
<div style='margin-bottom: 20px;'>
<h4 style='color: {PRIMARY_COLOR}; margin: 0 0 5px 0; font-size: 1.1rem;'>✅ Simple Risk Score</h4>
<p style='color: {TEXT_SECONDARY}; margin: 0; font-size: 0.95rem;'>Easy-to-read gauge showing overall risk level</p>
</div>
<div style='margin-bottom: 20px;'>
<h4 style='color: {PRIMARY_COLOR}; margin: 0 0 5px 0; font-size: 1.1rem;'>✅ Plain Language</h4>
<p style='color: {TEXT_SECONDARY}; margin: 0; font-size: 0.95rem;'>No jargon - everything explained in simple terms</p>
</div>
<div>
<h4 style='color: {PRIMARY_COLOR}; margin: 0 0 5px 0; font-size: 1.1rem;'>✅ Visual Charts</h4>
<p style='color: {TEXT_SECONDARY}; margin: 0; font-size: 0.95rem;'>Colorful graphs and charts for quick understanding</p>
</div>
</div>""", unsafe_allow_html=True)

    with cols[1]:
        st.markdown(f"""<div class='glass-card'>
<div style='margin-bottom: 20px;'>
<h4 style='color: {PRIMARY_COLOR}; margin: 0 0 5px 0; font-size: 1.1rem;'>✅ Priority Ranking</h4>
<p style='color: {TEXT_SECONDARY}; margin: 0; font-size: 0.95rem;'>Risks sorted by importance (Critical, High, Medium, Low)</p>
</div>
<div style='margin-bottom: 20px;'>
<h4 style='color: {PRIMARY_COLOR}; margin: 0 0 5px 0; font-size: 1.1rem;'>✅ Ask Questions</h4>
<p style='color: {TEXT_SECONDARY}; margin: 0; font-size: 0.95rem;'>Chat with the AI to learn more about specific risks</p>
</div>
<div>
<h4 style='color: {PRIMARY_COLOR}; margin: 0 0 5px 0; font-size: 1.1rem;'>✅ Detailed Reports</h4>
<p style='color: {TEXT_SECONDARY}; margin: 0; font-size: 0.95rem;'>Full analysis with reasoning for each risk identified</p>
</div>
</div>""", unsafe_allow_html=True)
    
    # Historical runs
    output_dir = Path("./outputs")
    if output_dir.exists():
        # Get 5 most recent analysis reports
        recent_files = sorted(output_dir.glob("*_risk_packet.json"), key=os.path.getmtime, reverse=True)[:5]
        if recent_files:
            st.markdown("<br><h3 style='text-align: center;'>📚 Recent Analysis Reports</h3>", unsafe_allow_html=True)
            st.markdown("<p style='text-align: center; color: #94a3b8; margin-top: -10px;'>Click to view previously analyzed companies</p>", unsafe_allow_html=True)
            
            cols = st.columns(min(len(recent_files), 3))
            for idx, rf in enumerate(recent_files):
                t = rf.name.split('_')[0]
                dt = datetime.fromtimestamp(os.path.getmtime(rf)).strftime('%B %d, %Y')
                
                with cols[idx % 3]:
                    if st.button(f"📊 {t}\n{dt}", use_container_width=True, key=f"hist_{idx}"):
                        with open(rf, "r") as f:
                            packet = json.load(f)
                            st.session_state.analysis_result = {
                                "ticker": t,
                                "risks": packet.get("risks", []),
                                "risk_packet": packet,
                                "rag_results": packet.get("rag_results", {}),
                                "memo_content": packet.get("memo_content", "Archived report - memo not available."),
                                "status": "reloaded"
                            }
                            st.session_state.current_ticker = t
                            st.session_state.history = []
                            st.rerun()

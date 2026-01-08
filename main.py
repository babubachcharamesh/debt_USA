import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
from datetime import datetime

# Page Configuration
st.set_page_config(
    page_title="US Debt Premium Dashboard",
    page_icon="🇺🇸",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling (Glassmorphism & Polished UI)
st.markdown("""
    <style>
    .main {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        color: #f8fafc;
    }
    div[data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.05);
        padding: 20px;
        border-radius: 15px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        backdrop-filter: blur(10px);
    }
    div[data-testid="stMetricValue"] {
        color: #38bdf8;
    }
    .stPlotlyChart {
        background: rgba(255, 255, 255, 0.03);
        border-radius: 20px;
        padding: 10px;
        border: 1px solid rgba(255, 255, 255, 0.05);
    }
    h1, h2, h3 {
        font-family: 'Inter', sans-serif;
        font-weight: 700 !important;
        letter-spacing: -0.02em;
    }
    </style>
    """, unsafe_allow_html=True)

# --- Data Fetching Functions ---

@st.cache_data(ttl=3600)
def fetch_realtime_debt():
    """Fetches real-time debt data from US Treasury API."""
    url = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/debt_to_penny?sort=-record_date&limit=1"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        if data['data']:
            latest = data['data'][0]
            return {
                "date": latest['record_date'],
                "total_debt": float(latest['tot_pub_debt_out_amt']),
                "public_debt": float(latest['debt_held_public_amt']),
                "intragov_debt": float(latest['intragov_hold_amt'])
            }
    except Exception as e:
        st.error(f"Error fetching API data: {e}")
    return None

@st.cache_data
def load_historical_data():
    """Loads historical data from local Excel file."""
    try:
        xl = pd.ExcelFile('US_DEBT.xlsx')
        df_debt = pd.read_excel(xl, sheet_name='DEBT')
        df_budget = pd.read_excel(xl, sheet_name='DEBT_BUDGET')
        df_deficit = pd.read_excel(xl, sheet_name='DEBT_DEFICIT')
        return df_debt, df_budget, df_deficit
    except Exception as e:
        st.error(f"Error loading Excel data: {e}")
        return None, None, None

# --- Main Application ---

def main():
    st.title("🇺🇸 US Debt Executive Dashboard")
    st.markdown("### Strategic Financial Insights & Real-time Analytics")
    
    # Real-time Stats Row
    realtime_data = fetch_realtime_debt()
    
    if realtime_data:
        cols = st.columns(3)
        cols[0].metric("Total Public Debt Outstanding", f"${realtime_data['total_debt']:,.2f}", 
                      delta=f"As of {realtime_data['date']}", delta_color="off")
        cols[1].metric("Debt Held by the Public", f"${realtime_data['public_debt']:,.2f}")
        cols[2].metric("Intragovernmental Holdings", f"${realtime_data['intragov_debt']:,.2f}")
    
    st.divider()
    
    # Historical Data Loading
    df_debt, df_budget, df_deficit = load_historical_data()
    
    if df_debt is not None:
        # Sidebar Filters
        st.sidebar.header("Dashboard Controls")
        year_range = st.sidebar.slider(
            "Select Year Range",
            int(df_debt['Year'].min()),
            int(df_debt['Year'].max()),
            (1900, int(df_debt['Year'].max()))
        )
        
        filtered_debt = df_debt[(df_debt['Year'] >= year_range[0]) & (df_debt['Year'] <= year_range[1])]
        filtered_budget = df_budget[(df_budget['Year'] >= year_range[0]) & (df_budget['Year'] <= year_range[1])]
        
        # Dashboard Layout
        col_main, col_side = st.columns([2, 1])
        
        with col_main:
            # 1. Total Debt Over Time
            st.subheader("Historical Debt Trajectory")
            fig_debt = px.area(
                filtered_debt, x="Year", y="Debt (USD)",
                title="Total US Debt Growth",
                template="plotly_dark",
                color_discrete_sequence=['#38bdf8']
            )
            fig_debt.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.1)')
            )
            st.plotly_chart(fig_debt, use_container_width=True)
            
            # 2. Budget Surplus/Deficit
            st.subheader("Budget Surplus vs Deficit")
            fig_budget = px.bar(
                filtered_budget, x="Year", y="Surplus/Deficit",
                title="Annual Fiscal Balance",
                template="plotly_dark",
                color="Surplus/Deficit",
                color_continuous_scale="RdYlGn"
            )
            st.plotly_chart(fig_budget, use_container_width=True)
            
        with col_side:
            # 3. Debt per Capita
            st.subheader("Debt per Citizen")
            if 'Population' in filtered_budget.columns:
                # Assuming 'Debt (USD)' is the total debt column in budget sheet too, 
                # or we merge with df_debt. Let's merge for accuracy.
                merged = pd.merge(filtered_budget, filtered_debt[['Year', 'Debt (USD)']], on='Year', suffixes=('', '_historical'))
                merged['Debt_Per_Capita'] = merged['Debt (USD)'] / merged['Population']
                
                fig_capita = px.line(
                    merged, x="Year", y="Debt_Per_Capita",
                    title="Economic Burden per Person",
                    template="plotly_dark"
                )
                fig_capita.update_traces(line_color='#fbbf24', line_width=3)
                st.plotly_chart(fig_capita, use_container_width=True)
            
            # 4. Key Stats Summary
            st.subheader("Fiscal Highlights")
            max_debt_row = filtered_debt.loc[filtered_debt['Debt (USD)'].idxmax()]
            st.info(f"**Peak Debt Year:** {int(max_debt_row['Year'])}\n\n**Peak Debt:** ${max_debt_row['Debt (USD)']:,.2f}")
            
            avg_deficit = filtered_budget['Surplus/Deficit'].mean()
            st.warning(f"**Average Fiscal Balance:** ${avg_deficit:,.2f}")

    st.sidebar.divider()
    st.sidebar.markdown("Built with ❤️ for US Debt Analytics")

if __name__ == "__main__":
    main()
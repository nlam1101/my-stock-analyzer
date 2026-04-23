import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

st.set_page_config(page_title="股票財務與估值分析", layout="wide")
st.title("📊 股票財務數據與估值分析系統")
st.write("輸入股票代號，自動讀取年報數據並以每年 3 月底股價計算 PE、PB 及股息率。")

# 預設以用戶感興趣的騰訊作為例子
symbol = st.text_input("請輸入美股或港股代號 (例如: AAPL, 0700.HK, 0002.HK):", "0700.HK")

if st.button("獲取並計算資料"):
    with st.spinner("正在從網上獲取財務數據..."):
        try:
            stock = yf.Ticker(symbol)
            
            # 獲取年報財務數據 (通常包含最近4年)
            inc_stmt = stock.financials
            bal_sheet = stock.balance_sheet
            
            # 獲取歷史股價與派息紀錄 (用於尋找3月底收市價及計算股息率)
            hist = stock.history(period="10y")
            actions = stock.actions
            
            results = []
            
            # 遍歷年報中的每一個財政年度
            for date_col in inc_stmt.columns:
                year = date_col.year
                
                # 1. 基礎財務指標
                ebitda = inc_stmt.loc['Normalized EBITDA', date_col] if 'Normalized EBITDA' in inc_stmt.index else np.nan
                eps = inc_stmt.loc['Basic EPS', date_col] if 'Basic EPS' in inc_stmt.index else np.nan
                net_income = inc_stmt.loc['Net Income', date_col] if 'Net Income' in inc_stmt.index else np.nan
                
                total_equity = bal_sheet.loc['Stockholders Equity', date_col] if 'Stockholders Equity' in bal_sheet.index else np.nan
                shares_out = bal_sheet.loc['Ordinary Shares Number', date_col] if 'Ordinary Shares Number' in bal_sheet.index else np.nan
                
                # 計算每股資產值 (BVPS) 及 ROE
                bvps = total_equity / shares_out if pd.notna(total_equity) and pd.notna(shares_out) else np.nan
                roe = net_income / total_equity if pd.notna(net_income) and pd.notna(total_equity) else np.nan
                
                # 獲取該年度總派息並計算派息比率
                year_divs = actions[actions.index.year == year]['Dividends'].sum() if not actions.empty else 0
                payout_ratio = year_divs / eps if pd.notna(eps) and eps > 0 else 0
                
                # 2. 獲取每年 3 月最後一個交易日收市價
                march_data = hist[(hist.index.year == year) & (hist.index.month == 3)]
                march_close = march_data['Close'].iloc[-1] if not march_data.empty else np.nan
                
                # 估算市值 (以3月底股價 x 發行股數)
                market_cap = march_close * shares_out if pd.notna(march_close) and pd.notna(shares_out) else np.nan
                
                # 3. 計算特定日期的估值指標
                pe = march_close / eps if pd.notna(march_close) and pd.notna(eps) and eps > 0 else np.nan
                pb = march_close / bvps if pd.notna(march_close) and pd.notna(bvps) and bvps > 0 else np.nan
                div_yield = year_divs / march_close if pd.notna(march_close) and year_divs > 0 else 0
                
                results.append({
                    "財政年度": year,
                    "公司市值": market_cap,
                    "每股營利 (EPS)": eps,
                    "每股資產值 (BVPS)": bvps,
                    "派息比率": payout_ratio,
                    "ROE": roe,
                    "EBITDA": ebitda,
                    "3月底收市價": march_close,
                    "PE": pe,
                    "PB": pb,
                    "股息率": div_yield
                })
            
            # 整理並顯示數據表
            df = pd.DataFrame(results).sort_values("財政年度", ascending=False).set_index("財政年度")
            
            # 格式化顯示 (轉為百分比及小數位)
            format_dict = {
                "公司市值": "{:,.0f}", "每股營利 (EPS)": "{:.2f}", "每股資產值 (BVPS)": "{:.2f}",
                "派息比率": "{:.2%}", "ROE": "{:.2%}", "EBITDA": "{:,.0f}",
                "3月底收市價": "{:.2f}", "PE": "{:.2f}", "PB": "{:.2f}", "股息率": "{:.2%}"
            }
            st.dataframe(df.style.format(format_dict, na_rep="-"))
            
        except Exception as e:
            st.error(f"無法獲取該股票數據，請確認代號是否正確。錯誤細節: {e}")
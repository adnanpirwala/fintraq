import streamlit as st
import pandas as pd

# ---------------- PAGE CONFIG ----------------
st.set_page_config(page_title="Fintraq", layout="wide")

# ---------------- HEADER ----------------
st.markdown("""
    <h1 style='text-align: center;'>Fintraq</h1>
    <p style='text-align: center; color: grey;'>Smart Trading Audit & Tax Intelligence</p>
    <hr>
""", unsafe_allow_html=True)

# ---------------- MODE SELECTION ----------------
mode = st.radio("Select Input Method", ["Upload CSV", "Manual Entry"])

# ---------------- COMMON FUNCTIONS ----------------

def find_column(df, keywords):
    for col in df.columns:
        for key in keywords:
            if key.lower() in col.lower():
                return col
    return None

def clean_numeric(series):
    return pd.to_numeric(
        series.astype(str)
        .str.replace("₹", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.replace(r"[^\d\.-]", "", regex=True),
        errors="coerce"
    ).fillna(0)

def calculate_tax(income):
    if income <= 0:
        return 0

    # Simple business taxation assumption (can upgrade later)
    if income <= 250000:
        return 0
    elif income <= 500000:
        return income * 0.05
    elif income <= 1000000:
        return income * 0.2
    else:
        return income * 0.3

def audit_status(turnover):
    if turnover > 100000000:
        return "AUDIT REQUIRED", "red"
    elif turnover > 20000000:
        return "ALERT", "orange"
    else:
        return "SAFE", "green"

def danger_alert(turnover):
    if turnover > 80000000:
        return "⚠️ You are very close to audit limit (10 Cr)"
    elif turnover > 15000000:
        return "⚠️ Approaching audit threshold (2 Cr)"
    else:
        return "All good"

# =========================================================
# ===================== CSV MODE ===========================
# =========================================================

if mode == "Upload CSV":

    uploaded_file = st.file_uploader("Upload your trading CSV", type=["csv"])

    if uploaded_file:
        df = pd.read_csv(uploaded_file)

        # Detect columns
        type_col = find_column(df, ["type"])
        pnl_col = find_column(df, ["p&l", "profit"])
        charges_col = find_column(df, ["charge", "fee"])
        qty_col = find_column(df, ["qty", "quantity"])
        buy_col = find_column(df, ["buy"])
        sell_col = find_column(df, ["sell"])

        # Clean
        df[pnl_col] = clean_numeric(df[pnl_col])

        if charges_col:
            df[charges_col] = clean_numeric(df[charges_col])
        else:
            df["charges"] = 0
            charges_col = "charges"

        if not qty_col:
            df["qty"] = 0
            qty_col = "qty"

        if not buy_col:
            df["buy"] = 0
            buy_col = "buy"

        if not sell_col:
            df["sell"] = 0
            sell_col = "sell"

        df[qty_col] = clean_numeric(df[qty_col])
        df[buy_col] = clean_numeric(df[buy_col])
        df[sell_col] = clean_numeric(df[sell_col])

        # Segregation
        intraday_df = df[df[type_col].str.contains("intraday|eq", case=False, na=False)]
        fo_df = df[~df.index.isin(intraday_df.index)]

        # P&L
        intraday_pnl = intraday_df[pnl_col].sum()
        fo_pnl = fo_df[pnl_col].sum()
        net_pnl = intraday_pnl + fo_pnl

        # Charges
        total_charges = df[charges_col].sum()

        # Taxable
        taxable_income = net_pnl - total_charges

        # Turnover
        fo_turnover = fo_df[pnl_col].abs().sum()

        def intraday_turnover_calc(row):
            if row[qty_col] > 0 and row[buy_col] > 0 and row[sell_col] > 0:
                return row[qty_col] * (row[buy_col] + row[sell_col])
            return abs(row[pnl_col])

        intraday_turnover = intraday_df.apply(intraday_turnover_calc, axis=1).sum()

        net_turnover = fo_turnover + intraday_turnover

        # Tax
        tax = calculate_tax(taxable_income)
        profit_after_tax = taxable_income - tax

        # Audit
        status, color = audit_status(net_turnover)
        alert_msg = danger_alert(net_turnover)

        # UI
        st.success("Fintraq Report Generated")

        col1, col2, col3 = st.columns(3)
        col1.metric("Net P&L", f"₹ {net_pnl:,.2f}")
        col2.metric("Charges", f"₹ {total_charges:,.2f}")
        col3.metric("Taxable Income", f"₹ {taxable_income:,.2f}")

        st.markdown("---")

        col4, col5 = st.columns(2)
        col4.metric("F&O Turnover", f"₹ {fo_turnover:,.2f}")
        col5.metric("Intraday Turnover", f"₹ {intraday_turnover:,.2f}")

        st.metric("Net Turnover", f"₹ {net_turnover:,.2f}")

        st.markdown("---")

        col6, col7 = st.columns(2)
        col6.metric("Estimated Tax", f"₹ {tax:,.2f}")
        col7.metric("Profit After Tax", f"₹ {profit_after_tax:,.2f}")

        st.markdown(f"<h3 style='color:{color};'>Audit Status: {status}</h3>", unsafe_allow_html=True)
        st.warning(alert_msg)

# =========================================================
# =================== MANUAL MODE ==========================
# =========================================================

else:

    st.subheader("F&O Entry")
    fo_pnl = st.number_input("F&O P&L", value=0.0)
    fo_charges = st.number_input("F&O Charges", value=0.0)
    fo_turnover = st.number_input("F&O Turnover", value=0.0)

    st.subheader("Intraday Entry")
    intra_pnl = st.number_input("Intraday P&L", value=0.0)
    intra_charges = st.number_input("Intraday Charges", value=0.0)
    intra_turnover = st.number_input("Intraday Turnover", value=0.0)

    if st.button("Generate Report"):

        net_pnl = fo_pnl + intra_pnl
        total_charges = fo_charges + intra_charges
        taxable_income = net_pnl - total_charges
        net_turnover = fo_turnover + intra_turnover

        tax = calculate_tax(taxable_income)
        profit_after_tax = taxable_income - tax

        status, color = audit_status(net_turnover)
        alert_msg = danger_alert(net_turnover)

        st.success("Fintraq Report Generated")

        col1, col2, col3 = st.columns(3)
        col1.metric("Net P&L", f"₹ {net_pnl:,.2f}")
        col2.metric("Charges", f"₹ {total_charges:,.2f}")
        col3.metric("Taxable Income", f"₹ {taxable_income:,.2f}")

        st.markdown("---")

        st.metric("Net Turnover", f"₹ {net_turnover:,.2f}")

        st.markdown("---")

        col6, col7 = st.columns(2)
        col6.metric("Estimated Tax", f"₹ {tax:,.2f}")
        col7.metric("Profit After Tax", f"₹ {profit_after_tax:,.2f}")

        st.markdown(f"<h3 style='color:{color};'>Audit Status: {status}</h3>", unsafe_allow_html=True)
        st.warning(alert_msg)
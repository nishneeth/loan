import pandas as pd
import os

def read_gst_returns(file_path):
    result = {}
    fraud_signals = []
    try:
        sheets = pd.read_excel(file_path, sheet_name=None)
        gstr_3b = sheets.get('GSTR-3B')
        gstr_2a = sheets.get('GSTR-2A')
        if gstr_3b is not None:
            turnover = gstr_3b['Turnover'].sum() if 'Turnover' in gstr_3b else 0
            total_annual_declared_revenue = turnover
            total_itc_claimed = gstr_3b['ITC Claimed'].sum() if 'ITC Claimed' in gstr_3b else 0
            result['monthly_turnover'] = turnover
            result['total_declared_revenue'] = total_annual_declared_revenue
            result['total_itc_claimed'] = total_itc_claimed
        else:
            result['monthly_turnover'] = 0
            result['total_declared_revenue'] = 0
            result['total_itc_claimed'] = 0
        if gstr_2a is not None:
            total_supplier_purchases = gstr_2a['Purchase'].sum() if 'Purchase' in gstr_2a else 0
            itc_available = gstr_2a['ITC Available'].sum() if 'ITC Available' in gstr_2a else 0
            supplier_names = list(gstr_2a['Supplier Name'].unique()) if 'Supplier Name' in gstr_2a else []
            result['total_supplier_purchases'] = total_supplier_purchases
            result['itc_available'] = itc_available
            result['supplier_names'] = supplier_names
        else:
            result['total_supplier_purchases'] = 0
            result['itc_available'] = 0
            result['supplier_names'] = []
        gst_declared = result.get('total_declared_revenue', 0)
        gst_2a = result.get('total_supplier_purchases', 0)
        itc_claimed = result.get('total_itc_claimed', 0)
        itc_available = result.get('itc_available', 0)
        itc_mismatch = itc_claimed - itc_available
        itc_mismatch_pct = (itc_mismatch / itc_available * 100) if itc_available else 0
        result['itc_mismatch'] = itc_mismatch
        result['itc_mismatch_pct'] = itc_mismatch_pct
        if itc_mismatch_pct > 10:
            fraud_signals.append(f"CRITICAL: Excess ITC claimed. ITC mismatch {itc_mismatch_pct:.2f}%.")
        result['fraud_signals'] = fraud_signals
    except Exception as e:
        print(f"GST Returns reading failed: {e}")
        result['fraud_signals'] = [f"Error reading GST returns: {e}"]
    return result

def read_bank_statement(file_path):
    result = {}
    try:
        df = pd.read_excel(file_path)
        total_credits = df['Credit'].sum() if 'Credit' in df else 0
        total_debits = df['Debit'].sum() if 'Debit' in df else 0
        monthly_credits = df.groupby(df['Date'].dt.month)['Credit'].sum().tolist() if 'Date' in df and 'Credit' in df else []
        average_monthly_balance = df['Balance'].mean() if 'Balance' in df else 0
        number_of_transactions = len(df)
        actual_annual_revenue = total_credits
        result = {
            'total_credits': total_credits,
            'total_debits': total_debits,
            'monthly_credits': monthly_credits,
            'average_monthly_balance': average_monthly_balance,
            'number_of_transactions': number_of_transactions,
            'actual_annual_revenue': actual_annual_revenue
        }
    except Exception as e:
        print(f"Bank Statement reading failed: {e}")
        result = {'error': f"Error reading bank statement: {e}"}
    return result

def cross_check_gst_vs_bank(gst_data, bank_data):
    cross_check_result = {}
    fraud_signals = []
    try:
        gst_declared = gst_data.get('total_declared_revenue', 0)
        bank_actual = bank_data.get('actual_annual_revenue', 0)
        gap = gst_declared - bank_actual
        gap_pct = (gap / gst_declared * 100) if gst_declared else 0
        itc_mismatch_pct = gst_data.get('itc_mismatch_pct', 0)
        if gap_pct > 20:
            fraud_signals.append(f"CRITICAL: Revenue inflation detected. GST declared ₹{gst_declared} Cr vs bank inflows ₹{bank_actual} Cr. Gap of {gap_pct:.2f}%")
        elif gap_pct > 10:
            fraud_signals.append(f"WARNING: Moderate revenue mismatch of {gap_pct:.2f}%")
        if itc_mismatch_pct > 10:
            fraud_signals.append("CRITICAL: Excess ITC claimed")
        cross_check_result = {
            'gst_declared': gst_declared,
            'bank_actual': bank_actual,
            'gap': gap,
            'gap_pct': gap_pct,
            'itc_mismatch_pct': itc_mismatch_pct,
            'fraud_signals': fraud_signals
        }
    except Exception as e:
        print(f"Cross-check failed: {e}")
        cross_check_result = {'error': f"Error in cross-check: {e}"}
    return cross_check_result

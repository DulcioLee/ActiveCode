import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Backtest parameters for PHAT 7.5/10 Call Debit Spread
# Assumptions:
# - Option spread cost: $0.35 (debit)
# - Max gain: $2.50 - $0.35 = $2.15
# - Breakeven: $7.85
# - Expiry: June 20 (simulate over 14 days)

# === USER PARAMETERS ===
ticker = "PHAT"  # Stock ticker
lower_strike = 7.5  # Lower strike price
upper_strike = 10   # Upper strike price
entry_debit = 0.35  # Cost of the spread
expiry_label = "June 20 Expiration"  # Expiry label for plot
default_range = (lower_strike - 2, upper_strike + 2.5)

# Define price range to test (auto or custom)
price_range = np.linspace(default_range[0], default_range[1], 100)

# Calculate profit/loss for each price at expiration
spread_width = upper_strike - lower_strike
max_gain = spread_width - entry_debit

def calculate_pnl(stock_price):
    if stock_price <= lower_strike:
        return -entry_debit
    elif stock_price >= upper_strike:
        return max_gain
    else:
        intrinsic_value = stock_price - lower_strike
        return intrinsic_value - entry_debit

pnl = [calculate_pnl(p) for p in price_range]

# Create DataFrame
df = pd.DataFrame({
    f'{ticker}_Price_At_Expiry': price_range,
    'PnL': pnl
})

# Plot
plt.figure(figsize=(10, 6))
plt.plot(price_range, pnl, label='PnL at Expiration')
plt.axhline(0, color='black', linestyle='--')
plt.axvline(lower_strike, color='red', linestyle='--', label=f'Lower Strike (${lower_strike})')
plt.axvline(upper_strike, color='green', linestyle='--', label=f'Upper Strike (${upper_strike})')
plt.title(f'{ticker} ${lower_strike}/${upper_strike} Call Debit Spread ({expiry_label})')
plt.xlabel(f'{ticker} Price at Expiration')
plt.ylabel('Profit / Loss ($)')
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()

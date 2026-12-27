pm = df["pm2_5"].dropna()
print(f"skew raw: {pm.skew():.2f}   skew log10: {np.log10(pm).skew():.2f}")

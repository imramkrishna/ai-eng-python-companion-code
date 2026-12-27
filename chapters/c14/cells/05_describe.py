summary = df[NUMERIC].describe(percentiles=[0.05, 0.5, 0.95]).T
summary["skew"] = df[NUMERIC].skew()
summary["kurt"] = df[NUMERIC].kurt()  # excess kurtosis: normal = 0
summary["zeros"] = (df[NUMERIC] == 0).mean()
print(summary.drop(columns=["count", "std"]).round(1))

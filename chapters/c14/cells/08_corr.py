pearson = df[NUMERIC].corr()
spearman = df[NUMERIC].corr(method="spearman")
print(
    pd.DataFrame({"pearson": pearson["pm2_5"], "spearman": spearman["pm2_5"]})
    .drop(index="pm2_5")
    .round(2)
)

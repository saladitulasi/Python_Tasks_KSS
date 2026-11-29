# =====================================================================
#
#    ___ ____ _   _    ____  _______     _____ _______        ______  
#   |_ _/ ___| \ | |  |  _ \| ____\ \   / /_ _| ____\ \      / / ___| 
#    | | |  _|  \| |  | |_) |  _|  \ \ / / | ||  _|  \ \ /\ / /\___ \ 
#    | | |_| | |\  |  |  _ <| |___  \ V /  | || |___  \ V  V /  ___) |
#   |___\____|_| \_|  |_| \_\_____|  \_/  |___|_____|  \_/\_/  |____/ 
#
#   ==================  PIXELS & RATINGS  =============================
#
#   PROJECT NAME : PIXELS & RATINGS - A Data Journey Through Game Reviews
#   DATASET      : ign.csv (score_phrase, title, platform, score, genre,
#                           editors_choice, release_year/month/day)
#   TOOLS USED   : Pandas (data), NumPy (maths), Matplotlib (graphs)
#   STORY: Thousands of video games launch across consoles and PC every year.
#          In this project we load the review data, clean it, draw graphs,
#          and finally answer one big question:
#          "Which platforms and genres truly dominate the gaming world?"
#
#            .-----------------------------------------------.
#            |  [ + ]   IGN REVIEW ANALYTICS   ( B ) ( A )   |
#            '-----------------------------------------------'
#
#   HOW TO RUN : keep this ten.py and ign.csv in the same folder, then
#                python ten.py
#   NOTE       : All graphs and reports are saved automatically inside a
#                folder called "graphs"
# =====================================================================


# =====================================================================
# IMPORTS  (everything the project needs, with the reason for each)
# =====================================================================
import os                          # to create the "graphs" output folder
import pandas as pd                # to load the CSV and work with tables (DataFrame)
import numpy as np                 # for maths and array conversions (.to_numpy, np.arange)
import matplotlib.pyplot as plt    # to draw and save all visual charts


# =====================================================================
# SETTINGS  (change them here only, nowhere else)
# =====================================================================
CSV_FILE = "ign.csv"               # name of the dataset file
GRAPH_FOLDER = "graphs"            # folder where all graphs and reports will be saved
HIGH_SCORE_CUTOFF = 7.0            # threshold for "high-rated" games

# Create the graphs folder. exist_ok=True means "no error if it already exists"
os.makedirs(GRAPH_FOLDER, exist_ok=True)


# =====================================================================
# SCENARIO 1: DATA LOADING & PREPROCESSING
# =====================================================================
print("\n[1/5] Loading and cleaning dataset...")
df = pd.read_csv(CSV_FILE)

# Display basic inspection info
print("\n--- First 5 Rows ---")
print(df.head())
print("\n--- Last 5 Rows ---")
print(df.tail())

rows, cols = df.shape
print(f"\nDataset Shape: {rows} rows x {cols} columns")

# Remove unnecessary index column if present
if "Unnamed: 0" in df.columns:
    df.drop(columns=["Unnamed: 0"], inplace=True)

# Check missing values before cleaning
print("\n--- Missing Values (Before) ---")
print(df[["score", "genre", "platform"]].isnull().sum())

# Handle missing values (mean for numeric score, mode for categorical genre)
df["score"] = df["score"].fillna(df["score"].mean())
most_common_genre = next(iter(df["genre"].mode()))
df["genre"] = df["genre"].fillna(most_common_genre)

# Enforce exact data types
df["score"] = df["score"].astype(float)
df["release_year"] = df["release_year"].astype(int)
df["release_month"] = df["release_month"].astype(int)
df["release_day"] = df["release_day"].astype(int)


# =====================================================================
# SCENARIO 2: LINE GRAPH (SCORE TREND OVER YEARS)
# =====================================================================
print("[2/5] Generating yearly score trend line graph...")
yearly_avg = df.groupby("release_year")["score"].mean()

# Convert Pandas series to NumPy arrays
years = yearly_avg.index.to_numpy()
avg_scores = yearly_avg.values

plt.figure(figsize=(10, 5))
plt.plot(years, avg_scores, marker="o", linestyle="-", color="#1f77b4", linewidth=2)
plt.title("Average Game Score Over Years", fontsize=14, fontweight="bold")
plt.xlabel("Release Year", fontsize=11)
plt.ylabel("Average Score (out of 10)", fontsize=11)
plt.grid(True, linestyle="--", alpha=0.6)

plt.tight_layout()
plt.savefig(os.path.join(GRAPH_FOLDER, "avg_score_trend.png"), dpi=300)
plt.close()


# =====================================================================
# SCENARIO 3: FILTERING + BAR CHART (TOP PLATFORMS)
# =====================================================================
print("[3/5] Generating top platforms bar chart...")
high_rated = df[df["score"] > HIGH_SCORE_CUTOFF]
top_platforms = high_rated["platform"].value_counts().head(10)

# Convert to NumPy arrays
platforms = top_platforms.index.to_numpy()
game_counts = top_platforms.values

plt.figure(figsize=(12, 6))
bars = plt.bar(platforms, game_counts, color="#2ca02c", edgecolor="black")
plt.title(f"Top 10 Platforms with High-Rated Games (Score > {HIGH_SCORE_CUTOFF})", fontsize=14, fontweight="bold")
plt.xlabel("Platform", fontsize=11)
plt.ylabel("Number of High-Rated Games", fontsize=11)
plt.xticks(rotation=45, ha="right")

# Add count labels above each bar
for bar in bars:
    yval = bar.get_height()
    plt.text(bar.get_x() + bar.get_width() / 2, yval + (max(game_counts) * 0.015), int(yval), ha="center", va="bottom", fontsize=9)

plt.tight_layout()
plt.savefig(os.path.join(GRAPH_FOLDER, "top_platforms_bar.png"), dpi=300)
plt.close()


# =====================================================================
# SCENARIO 4: AGGREGATION + PIE CHART (GENRE DISTRIBUTION)
# =====================================================================
print("[4/5] Generating genre distribution pie chart...")
top_genres = df["genre"].value_counts().head(5)

genre_labels = top_genres.index.to_numpy()
genre_values = top_genres.values

plt.figure(figsize=(8, 8))
plt.pie(
    genre_values,
    labels=genre_labels,
    autopct="%1.1f%%",
    startangle=140,
    colors=plt.cm.Set3.colors,
    wedgeprops={"edgecolor": "white", "linewidth": 1.5}
)
plt.title("Top 5 Game Genres Distribution", fontsize=14, fontweight="bold")

plt.tight_layout()
plt.savefig(os.path.join(GRAPH_FOLDER, "genre_distribution.png"), dpi=300)
plt.close()


# =====================================================================
# SCENARIO 5: FEATURE ENGINEERING + MULTI-GRAPH DASHBOARD
# =====================================================================
print("[5/5] Running advanced analysis & innovative visualizations...")

# Part 1: Categorize scores into tiers
def categorize_score(score):
    if score >= 9.0:
        return "Excellent"
    elif score >= 7.0:
        return "Good"
    else:
        return "Average/Poor"

df["score_category"] = df["score"].apply(categorize_score)

# Part 2: Side-by-side Subplots
fig, axes = plt.subplots(1, 2, figsize=(15, 6))
ax_left, ax_right = axes

# Left Subplot: Score Category Counts
cat_counts = df["score_category"].value_counts()
ax_left.bar(cat_counts.index, cat_counts.values, color=["#ff7f0e", "#2ca02c", "#d62728"])
ax_left.set_title("Game Count by Score Category", fontsize=12, fontweight="bold")
ax_left.set_xlabel("Rating Tier")
ax_left.set_ylabel("Number of Games")

# Right Subplot: Monthly Release Seasonality
monthly_releases = df["release_month"].value_counts().sort_index()
ax_right.plot(monthly_releases.index, monthly_releases.values, marker="s", color="#9467bd", linewidth=2)
ax_right.set_title("Game Releases by Month (Seasonality)", fontsize=12, fontweight="bold")
ax_right.set_xlabel("Release Month (1 = Jan, 12 = Dec)")
ax_right.set_ylabel("Number of Releases")
ax_right.set_xticks(range(1, 13))
ax_right.grid(True, linestyle="--", alpha=0.6)

plt.tight_layout()
plt.savefig(os.path.join(GRAPH_FOLDER, "advanced_analysis_subplots.png"), dpi=300)
plt.close()


# =====================================================================
# INNOVATIVE ADDITIONS: DOMINANCE HEATMAP & EXECUTIVE SUMMARY REPORT
# =====================================================================
# 1. Cross-Tabulation Heatmap (Top 6 Platforms vs Top 6 Genres)
top_6_plat = df["platform"].value_counts().head(6).index
top_6_gen = df["genre"].value_counts().head(6).index
subset = df[df["platform"].isin(top_6_plat) & df["genre"].isin(top_6_gen)]
heatmap_data = pd.crosstab(subset["platform"], subset["genre"])

plt.figure(figsize=(10, 6))
plt.imshow(heatmap_data.values, cmap="YlGnBu", aspect="auto")
plt.colorbar(label="Number of Games")
plt.xticks(ticks=np.arange(len(heatmap_data.columns)), labels=heatmap_data.columns, rotation=30, ha="right")
plt.yticks(ticks=np.arange(len(heatmap_data.index)), labels=heatmap_data.index)
plt.title("Platform vs. Genre Dominance Heatmap", fontsize=14, fontweight="bold")

for i in range(len(heatmap_data.index)):
    for j in range(len(heatmap_data.columns)):
        plt.text(j, i, heatmap_data.values[i, j], ha="center", va="center", color="black", fontsize=9)

plt.tight_layout()
plt.savefig(os.path.join(GRAPH_FOLDER, "platform_genre_heatmap.png"), dpi=300)
plt.close()

# 2. Automated Executive Summary Text File
best_year = yearly_avg.idxmax()
best_year_score = yearly_avg.max()

top_plat_name = next(iter(top_platforms.index))
top_plat_count = next(iter(top_platforms.values))
top_genre_name = next(iter(top_genres.index))
top_genre_count = next(iter(top_genres.values))

mean_score = df["score"].mean()
excellent_count = int((df["score_category"] == "Excellent").sum())
editors_choice_count = int((df["editors_choice"] == "Y").sum()) if "editors_choice" in df.columns else 0
summary_lines = [
    "=====================================================================",
    "PIXELS & RATINGS - IGN EXECUTIVE SUMMARY REPORT",
    "=====================================================================",
    f"Total Games Analyzed   : {len(df)}",
    f"Overall Mean Score     : {mean_score:.2f} / 10",
    f"Highest-Rated Year     : {best_year} (Avg Score: {best_year_score:.2f})",
    f"Top Platform (>7.0)    : {top_plat_name} ({top_plat_count} games)",
    f"Most Popular Genre     : {top_genre_name} ({top_genre_count} games)",
    f"Excellent Games (>=9)  : {excellent_count}",
    f"Editor's Choice Awards : {editors_choice_count}",
    "====================================================================="
]

summary_text = "\n".join(summary_lines)

summary_path = os.path.join(GRAPH_FOLDER, "ign_executive_summary.txt")
with open(summary_path, "w", encoding="utf-8") as f:
    f.write(summary_text)

print("\n" + summary_text)

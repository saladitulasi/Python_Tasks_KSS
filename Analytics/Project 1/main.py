# =====================================================================
#
#    ____      _    ___ _ __        ___ __   __   ____    _   _   _  ____ _____ ____  
#   |  _ \    / \  |_ _| |\ \      / / \\ \ / /  / ___|  / \ | | | |/ ___| ____/ ___| 
#   | |_) |  / _ \  | || | \ \ /\ / / _ \\ V /  | |  _  / _ \| | | | |  _|  _| \___ \ 
#   |  _ <  / ___ \ | || |__\ V  V / ___ \| |   | |_| |/ ___ \ |_| | |_| | |___ ___) |
#   |_| \_\/_/   \_\___|_____\_/\_/_/   \_\_|    \____/_/   \_\___/ \____|_____|____/ 
#
#   ==================  TRACKS & TRANSITIONS  =========================
#
#   PROJECT NAME : TRACKS & TRANSITIONS - A Data Journey Through Railway Gauges
#   DATASET      : railway_gauges.csv (Year, Broad, Metre, Narrow, Total)
#   TOOLS USED   : Pandas (data), NumPy (maths), Matplotlib (graphs)
#   STORY: Railway networks evolve over decades as infrastructure modernizes.
#          In this project we load the track length data, clean it, draw graphs,
#          and finally answer one big question:
#          "Is the railway system shifting towards a single dominant gauge?"
#
#            .-----------------------------------------------.
#            |  [ === ]   RAILWAY GAUGE ANALYTICS   ( -> )   |
#            '-----------------------------------------------'
#
#   HOW TO RUN : keep this main.py and railway_gauges.csv in the same folder,
#                then run: python main.py
#   NOTE       : All graphs and reports are saved automatically inside a
#                folder called "graphs"
# =====================================================================


# =====================================================================
# IMPORTS  (everything the project needs, with the reason for each)
# =====================================================================
import os                          # to create the "graphs" output folder
import pandas as pd                # to load the CSV and work with tables (DataFrame)
import numpy as np                 # for maths, array conversions, and np.diff growth
import matplotlib.pyplot as plt    # to draw and save all visual charts


# =====================================================================
# SETTINGS  (change them here only, nowhere else)
# =====================================================================
CSV_FILE = "railway_gauges.csv"    # name of the dataset file
GRAPH_FOLDER = "graphs"            # folder where all graphs and reports will be saved
MODERN_YEAR_CUTOFF = 2000          # threshold for filtering modern expansion

# Create the graphs folder. exist_ok=True means "no error if it already exists"
os.makedirs(GRAPH_FOLDER, exist_ok=True)


# =====================================================================
# SCENARIO 1: BASIC DATA LOADING & CLEANING
# =====================================================================
print("\n[1/5] Loading and cleaning dataset...")
df = pd.read_csv(CSV_FILE)

# Strip any accidental spaces from column headers
df.columns = df.columns.str.strip()

# Display basic inspection info
print("\n--- First 5 Rows ---")
print(df.head())
print("\n--- Original Column Names ---")
print(df.columns.tolist())

rows, cols = df.shape
print(f"\nDataset Shape: {rows} rows x {cols} columns")

# Remove unnecessary index column if present
if "Unnamed: 0" in df.columns:
    df.drop(columns=["Unnamed: 0"], inplace=True)

# Auto-detect and standardize column names (handles 'Broad Gauge', 'broad_gauge', etc.)
rename_map = {}
for col in df.columns:
    col_low = col.lower()
    if "year" in col_low:
        rename_map[col] = "Year"
    elif "broad" in col_low:
        rename_map[col] = "Broad"
    elif "metre" in col_low or "meter" in col_low:
        rename_map[col] = "Metre"
    elif "narrow" in col_low:
        rename_map[col] = "Narrow"
    elif "total" in col_low:
        rename_map[col] = "Total"

df.rename(columns=rename_map, inplace=True)
print("--- Standardized Column Names ---")
print(df.columns.tolist())

# Check missing values before cleaning
print("\n--- Missing Values (Before) ---")
print(df.isnull().sum())

# Replace missing values with 0
df.fillna(0, inplace=True)

# Convert all gauge columns to numeric types (removes commas if numbers are strings)
gauge_cols = ["Broad", "Metre", "Narrow", "Total"]
for col in gauge_cols:
    if col in df.columns:
        df[col] = df[col].astype(str).str.replace(",", "", regex=False)
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    else:
        raise KeyError(f"Expected a '{col}' column, but found: {df.columns.tolist()}")

# If Total was missing/0 in raw data, compute it from the three gauges
if df["Total"].sum() == 0:
    df["Total"] = df["Broad"] + df["Metre"] + df["Narrow"]

# Create clean integer Year column for sorting and filtering (handles '2000-01' or 2000)
df["Year_Num"] = df["Year"].astype(str).str.extract(r"(\d{4})")[0].astype(int)
df = df.sort_values("Year_Num").reset_index(drop=True)


# =====================================================================
# SCENARIO 2: SIMPLE VISUALIZATION (TOTAL TRACK GROWTH)
# =====================================================================
print("[2/5] Generating total track growth line graph...")
year_total = df[["Year", "Total"]]

# Convert Pandas series to NumPy arrays
years_arr = year_total["Year"].to_numpy()
total_arr = year_total["Total"].to_numpy()

plt.figure(figsize=(10, 5))
plt.plot(years_arr, total_arr, marker="o", linestyle="-", color="#1f77b4", linewidth=2)
plt.title("Total Railway Track Growth Over Years", fontsize=14, fontweight="bold")
plt.xlabel("Year", fontsize=11)
plt.ylabel("Total Track Length (km)", fontsize=11)
plt.xticks(rotation=45, ha="right")
plt.grid(True, linestyle="--", alpha=0.6)

plt.tight_layout()
plt.savefig(os.path.join(GRAPH_FOLDER, "scenario2_total_track_growth.png"), dpi=300)
plt.close()

trend_direction = "Increasing" if total_arr[-1] > total_arr[0] else "Decreasing"
print(f"      -> Overall Track Trend: {trend_direction}")


# =====================================================================
# SCENARIO 3: FILTERING + GROUPED BAR CHART (MODERN EXPANSION)
# =====================================================================
print("[3/5] Generating post-2000 grouped bar chart...")
df_modern = df[df["Year_Num"] > MODERN_YEAR_CUTOFF].copy()

# Convert to NumPy arrays
modern_years = df_modern["Year"].to_numpy()
broad_mod = df_modern["Broad"].to_numpy()
metre_mod = df_modern["Metre"].to_numpy()
narrow_mod = df_modern["Narrow"].to_numpy()

x = np.arange(len(modern_years))
width = 0.25

plt.figure(figsize=(12, 6))
plt.bar(x - width, broad_mod, width, label="Broad Gauge", color="#1f77b4", edgecolor="black")
plt.bar(x, metre_mod, width, label="Metre Gauge", color="#ff7f0e", edgecolor="black")
plt.bar(x + width, narrow_mod, width, label="Narrow Gauge", color="#2ca02c", edgecolor="black")

plt.title(f"Modern Railway Expansion by Gauge (After {MODERN_YEAR_CUTOFF})", fontsize=14, fontweight="bold")
plt.xlabel("Year", fontsize=11)
plt.ylabel("Track Length (km)", fontsize=11)
plt.xticks(x, modern_years, rotation=45, ha="right")
plt.legend()
plt.grid(axis="y", linestyle="--", alpha=0.6)

plt.tight_layout()
plt.savefig(os.path.join(GRAPH_FOLDER, "scenario3_modern_grouped_bar.png"), dpi=300)
plt.close()

dominant_recent_gauge = df_modern[["Broad", "Metre", "Narrow"]].iloc[-1].idxmax()
print(f"      -> Dominant Gauge in Recent Years: {dominant_recent_gauge} Gauge")


# =====================================================================
# SCENARIO 4: FEATURE ENGINEERING + PIE CHART (GAUGE CONTRIBUTION)
# =====================================================================
print("[4/5] Generating gauge contribution pie chart...")
gauge_totals = df[["Broad", "Metre", "Narrow"]].sum()

gauge_labels = [f"{g} Gauge" for g in gauge_totals.index]
gauge_values = gauge_totals.values

plt.figure(figsize=(8, 8))
plt.pie(
    gauge_values,
    labels=gauge_labels,
    autopct="%1.1f%%",
    startangle=140,
    colors=["#1f77b4", "#ff7f0e", "#2ca02c"],
    explode=(0.05, 0, 0),
    wedgeprops={"edgecolor": "white", "linewidth": 1.5}
)
plt.title("Cumulative Contribution of Each Railway Gauge", fontsize=14, fontweight="bold")

plt.tight_layout()
plt.savefig(os.path.join(GRAPH_FOLDER, "scenario4_gauge_contribution_pie.png"), dpi=300)
plt.close()

top_contributor_gauge = gauge_totals.idxmax()
print(f"      -> Highest Overall Contributor: {top_contributor_gauge} Gauge")


# =====================================================================
# SCENARIO 5: ADVANCED ANALYSIS + MULTIPLE GRAPHS
# =====================================================================
print("[5/5] Running advanced analysis & multi-graph visualizations...")

# Part 1: Create Percentage Share Columns
df["% Broad Gauge"] = (df["Broad"] / df["Total"]) * 100
df["% Metre Gauge"] = (df["Metre"] / df["Total"]) * 100
df["% Narrow Gauge"] = (df["Narrow"] / df["Total"]) * 100

# Part 2: Calculate Yearly Growth using NumPy np.diff
yearly_diff = np.diff(df["Total"].to_numpy(), prepend=np.nan)
df["Yearly_Growth"] = yearly_diff

# Part 3: Side-by-Side Subplots (All Gauges Line Graph + Stacked Composition Bar Chart)
fig, axes = plt.subplots(1, 2, figsize=(16, 6))
ax_left, ax_right = axes

# Left Subplot: Line Graph for All Gauges
ax_left.plot(df["Year"], df["Broad"], marker="o", label="Broad Gauge", color="#1f77b4", linewidth=2)
ax_left.plot(df["Year"], df["Metre"], marker="s", label="Metre Gauge", color="#ff7f0e", linewidth=2)
ax_left.plot(df["Year"], df["Narrow"], marker="^", label="Narrow Gauge", color="#2ca02c", linewidth=2)
ax_left.set_title("Track Length Trends Across All Gauges", fontsize=12, fontweight="bold")
ax_left.set_xlabel("Year")
ax_left.set_ylabel("Track Length (km)")
ax_left.tick_params(axis="x", rotation=45)
ax_left.legend()
ax_left.grid(True, linestyle="--", alpha=0.6)

# Right Subplot: Stacked Bar Chart Showing Composition

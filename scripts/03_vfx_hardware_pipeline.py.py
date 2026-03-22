import pandas as pd
import os
import glob
import matplotlib.pyplot as plt
import seaborn as sns

# =================================================================
# 1. FOLDER CONFIGURATION (Absolute Paths)
# =================================================================
# We use 'r' before strings to handle Windows backslashes correctly
RAW_FOLDER = r"D:\VFX_Data_Project\Excel\Scrap"
MASTER_FOLDER = r"D:\VFX_Data_Project\Excel\Master_dataset"
PYTHON_FOLDER = r"D:\VFX_Data_Project\Python"

# Auto-create folders if they are missing
for folder in [MASTER_FOLDER, PYTHON_FOLDER]:
    if not os.path.exists(folder):
        os.makedirs(folder)
        print(f"📁 Created folder: {folder}")

print("🚀 Starting VFX Hardware Analysis Pipeline...")

# =================================================================
# 2. SMART DATA LOADING & MERGING
# =================================================================
# Search for any CSV starting with 'Blender' in the Scrap folder
csv_files = glob.glob(os.path.join(RAW_FOLDER, "Blender*.csv"))

if len(csv_files) < 2:
    print(f"❌ Error: Found {len(csv_files)} files. Need at least 2 (CPU & GPU) in {RAW_FOLDER}")
    exit()

print(f"📂 Found {len(csv_files)} files. Loading and identifying hardware...")

# Load files and automatically detect which is GPU based on higher scores
df_list = [pd.read_csv(f) for f in csv_files]
if df_list[0]['Median Score'].mean() > df_list[1]['Median Score'].mean():
    df_gpu, df_cpu = df_list[0], df_list[1]
else:
    df_gpu, df_cpu = df_list[1], df_list[0]

# Add labels and merge
df_gpu['Type'], df_cpu['Type'] = 'GPU', 'CPU'
df_master = pd.concat([df_gpu, df_cpu], ignore_index=True)

# Clean up device names (remove leading/trailing spaces)
df_master['Device Name'] = df_master['Device Name'].str.strip()

# =================================================================
# 3. ROI ANALYSIS (Value for Money)
# =================================================================
# Pricing Dictionary (Market estimates in USD)
prices = {
    "NVIDIA GeForce RTX 4090": 1700,
    "NVIDIA GeForce RTX 5090": 2000,
    "NVIDIA GeForce RTX 4080 SUPER": 1000,
    "NVIDIA GeForce RTX 4070 Ti SUPER": 800,
    "NVIDIA GeForce RTX 4070": 600,
    "NVIDIA GeForce RTX 3060": 290,
    "AMD Radeon RX 7900 XTX": 930,
    "Apple M3 Max (GPU - 40 cores)": 3200
}

# Map prices and calculate Score per Dollar
df_master['Price_USD'] = df_master['Device Name'].map(prices)
roi_df = df_master.dropna(subset=['Price_USD']).copy()
roi_df['Value_Score'] = roi_df['Median Score'] / roi_df['Price_USD']
roi_df = roi_df.sort_values('Value_Score', ascending=False)

# =================================================================
# 4. EXPORTS & VISUALS
# =================================================================
master_csv_path = os.path.join(MASTER_FOLDER, "blender_master_dataset.csv")

# PROTECTIVE SAVE: Checks if Excel has the file locked
try:
    df_master.to_csv(master_csv_path, index=False)
    print(f"✅ Master CSV Saved: {master_csv_path}")
except PermissionError:
    print(f"❌ ERROR: Permission Denied! Please CLOSE '{master_csv_path}' in Excel and run again.")
    exit()

# Generate and save the ROI Chart
chart_path = os.path.join(PYTHON_FOLDER, "vfx_roi_analysis.png")

plt.figure(figsize=(12, 7))
sns.set_style("whitegrid")
sns.barplot(data=roi_df, x='Value_Score', y='Device Name', palette='viridis')

plt.title('VFX Studio Buy Guide: Render Power per $1 USD', fontsize=16, pad=20)
plt.xlabel('Efficiency (Points / Price)', fontsize=12)
plt.ylabel('')
plt.tight_layout()

plt.savefig(chart_path)
print(f"📊 ROI Chart Saved: {chart_path}")

print("-" * 50)
print("🎉 PIPELINE COMPLETE!")
print("-" * 50)
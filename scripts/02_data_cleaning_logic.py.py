import pandas as pd
import os
import glob

# 1. Setup paths
data_folder = r"D:\VFX_Data_Project\Excel\Scrap"
output_folder = r"D:\VFX_Data_Project\Python"

print(f"🚀 Starting VFX Data Pipeline...")
print(f"Searching for data in: {data_folder}")

# 2. Smart Loading using Glob
all_csv_files = glob.glob(os.path.join(data_folder, "Blender*.csv"))

if len(all_csv_files) < 2:
    print("❌ Error: Could not find enough 'Blender' CSV files. Need at least two.")
    exit()

try:
    df1 = pd.read_csv(all_csv_files[0])
    df2 = pd.read_csv(all_csv_files[1])
    
    # Automatically detect which is GPU and which is CPU based on scores
    # GPUs generally have much higher median scores than CPUs
    if df1['Median Score'].mean() > df2['Median Score'].mean():
        df_gpu, df_cpu = df1, df2
    else:
        df_gpu, df_cpu = df2, df1
        
    df_gpu['Hardware Type'] = 'GPU'
    df_cpu['Hardware Type'] = 'CPU'
    print(f"✅ Loaded: {os.path.basename(all_csv_files[0])} and {os.path.basename(all_csv_files[1])}")

except Exception as e:
    print(f"❌ Error during loading: {e}")
    exit()

# 3. Vendor Tagging Logic
def tag_vendor(name):
    name = str(name).lower()
    if 'nvidia' in name: return 'NVIDIA'
    if 'amd' in name or 'ryzen' in name or 'epyc' in name: return 'AMD'
    if 'apple' in name or 'm1' in name or 'm2' in name or 'm3' in name: return 'Apple'
    if 'intel' in name: return 'Intel'
    return 'Other'

df_gpu['Vendor'] = df_gpu['Device Name'].apply(tag_vendor)
df_cpu['Vendor'] = df_cpu['Device Name'].apply(tag_vendor)

# 4. Merge into Master Dataset
df_master = pd.concat([df_gpu, df_cpu], ignore_index=True)

# 5. Final Cleaning (Removing duplicates and extra spaces)
df_master['Device Name'] = df_master['Device Name'].str.strip()
df_master = df_master.drop_duplicates()

# 6. Save the master file
output_path = os.path.join(output_folder, "blender_master_dataset.csv")
df_master.to_csv(output_path, index=False)

print("-" * 30)
print(f"🎉 SUCCESS! Pipeline Complete.")
print(f"📊 Total Records Merged: {len(df_master)}")
print(f"📁 Master File Saved: {output_path}")

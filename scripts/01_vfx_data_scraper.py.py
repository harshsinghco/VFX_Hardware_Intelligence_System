import pandas as pd
import time
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import numpy as np

def clean_median_score(score_str):
    """Clean and convert median score to numeric value."""
    if pd.isna(score_str) or score_str == '':
        return np.nan
    # Remove any non-numeric characters except decimal point
    cleaned = re.sub(r'[^\d.]', '', str(score_str))
    try:
        return float(cleaned)
    except:
        return np.nan

def setup_driver():
    """Setup Chrome driver with optimized options."""
    options = webdriver.ChromeOptions()
    options.add_argument("--incognito")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    # options.add_argument("--headless")  # Uncomment for headless mode
    
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def scrape_page(driver, results):
    """Scrape data from current page."""
    try:
        # Wait for table to be present and populated
        wait = WebDriverWait(driver, 20)
        table = wait.until(EC.presence_of_element_located((By.TAG_NAME, "table")))
        time.sleep(2)  # Extra wait for JS rendering
        
        # Get all data rows
        rows = driver.find_elements(By.XPATH, "//table/tbody/tr")
        print(f"Found {len(rows)} rows on this page")
        
        for row in rows:
            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) >= 6:
                data = {
                    "Device Name": cells[0].text.strip(),
                    "Compute Type": cells[1].text.strip(),
                    "OS": cells[2].text.strip(),
                    "Scene": cells[3].text.strip(),
                    "Blender Version": cells[4].text.strip(),
                    "Median Score": cells[5].text.strip(),
                    "Raw Score": cells[5].text  # Keep original for debugging
                }
                results.append(data)
                
    except TimeoutException:
        print("Table not found on this page")
    except Exception as e:
        print(f"Error scraping page: {e}")

def has_next_page(driver):
    """Check if there's a next page button and it's clickable."""
    try:
        next_button = driver.find_element(By.XPATH, "//a[contains(text(), 'Next')] | //button[contains(text(), 'Next')] | //span[contains(text(), 'Next')]//parent::*")
        # Check if button is disabled
        return next_button.is_enabled() and "disabled" not in next_button.get_attribute("class")
    except NoSuchElementException:
        return False

def main():
    driver = setup_driver()
    url = "https://opendata.blender.org/benchmarks/query/?device_category=GPU&device_category=CPU"
    results = []
    page_count = 0
    
    try:
        print("Navigating to Blender Open Data...")
        driver.get(url)
        print("Page loading...")
        
        while True:
            page_count += 1
            print(f"\n--- Scraping Page {page_count} ---")
            scrape_page(driver, results)
            
            # Check for next page
            if not has_next_page(driver):
                print("No more pages found. Scraping complete!")
                break
                
            # Click next page
            try:
                next_button = driver.find_element(By.XPATH, "//a[contains(text(), 'Next')] | //button[contains(text(), 'Next')]")
                driver.execute_script("arguments[0].click();", next_button)
                time.sleep(3)  # Wait for page transition
            except Exception as e:
                print(f"Could not navigate to next page: {e}")
                break
        
        print(f"\nTotal rows scraped: {len(results)}")
        
        # Convert to DataFrame
        df = pd.DataFrame(results)
        print("\nRaw data preview:")
        print(df.head())
        
        # Save raw data
        df.to_csv("blender_raw_data.csv", index=False)
        print("✓ Raw data saved to 'blender_raw_data.csv'")
        
        # === DATA CLEANING PHASE ===
        print("\n=== Data Cleaning ===")
        df_clean = df.copy()
        
        # Clean Median Score column
        df_clean['Median Score (Clean)'] = df_clean['Median Score'].apply(clean_median_score)
        
        # Extract GPU model from Device Name (common pattern)
        df_clean['GPU Model'] = df_clean['Device Name'].str.extract(r'([A-Z][a-z]+(?:\s[A-Z][a-z]+)*\s(?:\d{4}|RTX|GTX|RX|Arc))')
        
        # Create device type categorization
        def categorize_device(device_name):
            device_name = device_name.lower()
            if any(x in device_name for x in ['rtx', 'gtx', 'quadro', 'tesla']):
                return 'NVIDIA'
            elif any(x in device_name for x in ['rx', 'radeon']):
                return 'AMD'
            elif any(x in device_name for x in ['arc', 'xe']):
                return 'Intel'
            elif any(x in device_name for x in ['m1', 'm2']):
                return 'Apple'
            else:
                return 'Other'
        
        df_clean['Vendor'] = df_clean['Device Name'].apply(categorize_device)
        
        # Remove duplicates
        df_clean = df_clean.drop_duplicates(subset=['Device Name', 'Compute Type', 'Scene', 'Blender Version'])
        
        # Save cleaned data
        df_clean.to_csv("blender_cleaned_data.csv", index=False)
        print("✓ Cleaned data saved to 'blender_cleaned_data.csv'")
        
        # === ANALYSIS PHASE ===
        print("\n=== Analysis Results ===")
        
        # Basic stats
        print(f"Total unique devices: {df_clean['Device Name'].nunique()}")
        print(f"Total records: {len(df_clean)}")
        print(f"Average score: {df_clean['Median Score (Clean)'].mean():.2f}")
        print(f"Score range: {df_clean['Median Score (Clean)'].min():.2f} - {df_clean['Median Score (Clean)'].max():.2f}")
        
        # Top 10 GPUs by average score
        top_gpus = df_clean.groupby('Device Name')['Median Score (Clean)'].mean().sort_values(ascending=False).head(10)
        print("\nTop 10 GPUs by Average Score:")
        print(top_gpus)
        
        # Vendor performance
        vendor_perf = df_clean.groupby('Vendor')['Median Score (Clean)'].agg(['mean', 'count']).round(2)
        print("\nVendor Performance (Avg Score, Count):")
        print(vendor_perf)
        
        # Save analysis
        top_gpus.to_csv("top_gpus.csv")
        vendor_perf.to_csv("vendor_performance.csv")
        print("\n✓ Analysis saved to 'top_gpus.csv' and 'vendor_performance.csv'")
        
        # Display summary table
        print("\nSummary Statistics:")
        summary = df_clean.groupby(['Vendor', 'Compute Type'])['Median Score (Clean)'].agg(['mean', 'count', 'std']).round(2)
        print(summary)
        
        print("\n🎉 Data collection and analysis complete!")
        
    except Exception as e:
        print(f"❌ An error occurred: {e}")
    
    finally:
        driver.quit()

if __name__ == "__main__":
    main()

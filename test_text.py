import os
import rioxarray
import numpy as np
import pandas as pd
import geopandas as gpd
from glob import glob

def analyze_test_tiffs():
    # Load shapefile to get GRAND_ID
    shapefile_path = r"C:\Users\Kaust\OneDrive\Desktop\RAT_Project\GRanD_Version_1_3\GRanD_Version_1_3\GRanD_reservoirs_v1_3.shp"
    gdf = gpd.read_file(shapefile_path)
    
    # Input folder with TEST TIFF files
    tiff_folder = r"C:\Users\Kaust\OneDrive\Desktop\RAT_Project\test1\test_output"
    
    # Output TXT file
    output_txt = r"C:\Users\Kaust\OneDrive\Desktop\RAT_Project\test1\test_output\test_reservoir_analysis.txt"
    
    # Find all TIFF files
    tiff_files = glob(os.path.join(tiff_folder, "reservoir_*.tif"))
    
    results = []
    
    for tiff_file in tiff_files:
        try:
            # Extract reservoir index from filename
            filename = os.path.basename(tiff_file)
            reservoir_index = int(filename.replace("reservoir_", "").replace(".tif", "")) - 1
            
            # Get actual GRAND_ID from shapefile
            grand_id = gdf.iloc[reservoir_index]['GRAND_ID']
            
            # Calculate polygon area from shapefile
            reservoir_geom = gdf.iloc[reservoir_index].geometry
            reservoir_utm = gpd.GeoSeries([reservoir_geom], crs=gdf.crs).to_crs('EPSG:32605')
            polygon_area = reservoir_utm.area.iloc[0] / 1e6  # Convert m² to km²
            
            # Load NDWI data
            ndwi_data = rioxarray.open_rasterio(tiff_file).squeeze()
            
            # Use year/month format
            date_str = '2022-06'  
            
            # Water area calculation
            water_mask = ndwi_data > 0  # Water pixels where NDWI > 0
            water_pixels = water_mask.sum().values
            water_area = water_pixels * 30 * 30 / 1000000  # km²
            
            # Calculate mean NDWI value for water pixels
            water_ndwi_values = ndwi_data.where(water_mask)
            mean_ndwi = water_ndwi_values.mean().values
            
            results.append({
                'Id': grand_id,
                'Date': date_str,
                'Polygon': round(polygon_area, 3),  # Polygon area in km²
                'Rarea': round(water_area, 6),  # Water area in km²
                'NDWI': round(float(mean_ndwi), 3)  # Mean NDWI value
            })
            
            
        except Exception as e:
            pass
    
    # Save 
    df = pd.DataFrame(results)
    df.to_csv(output_txt, index=False, sep='\t')
    


if __name__ == "__main__":
    analyze_test_tiffs()
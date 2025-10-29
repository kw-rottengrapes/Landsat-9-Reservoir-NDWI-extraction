import geopandas as gpd
import numpy as np
import pystac_client
import planetary_computer
from odc.stac import load
import xarray as xr
import rioxarray
from shapely.geometry import mapping
import json
import os
from datetime import datetime

def process_test_reservoirs():
    # Load ALL reservoirs
    shapefile_path = r"C:\Users\Kaust\OneDrive\Desktop\RAT_Project\GRanD_Version_1_3\GRanD_Version_1_3\GRanD_reservoirs_v1_3.shp"
    
    gdf = gpd.read_file(shapefile_path)
    
    # PROCESS ONLY FIRST 20 RESERVOIRS FOR TESTING
    test_gdf = gdf.head(20)
    print(f"Testing with first 20 reservoirs only...")
    
    # Create test output folder inside test1
    output_folder = r"C:\Users\Kaust\OneDrive\Desktop\RAT_Project\test1\test_output"
    os.makedirs(output_folder, exist_ok=True)
    print(f"Created test output folder: {output_folder}")
    
    
    catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1",
        modifier=planetary_computer.sign_inplace,
    )
    
    # Process each test reservoir
    for i, reservoir in test_gdf.iterrows():
        output_path = os.path.join(output_folder, f"reservoir_{i+1}.tif")
        
        # Skip if already processed
        if os.path.exists(output_path):
            print(f"Skipping reservoir {i+1} - already exists")
            continue
            
        print(f"\nProcessing test reservoir {i+1}/20...")
        print(f"GRAND_ID: {reservoir['GRAND_ID']}")
        
        # Calculate polygon area in km²
        reservoir_utm = gpd.GeoSeries([reservoir.geometry], crs=gdf.crs).to_crs('EPSG:32605')
        polygon_area = reservoir_utm.area.iloc[0] / 1e6  # Convert m² to km²
        
        # Buffer individual reservoir
        buffered = reservoir_utm.buffer(1000)
        buffered_gdf = gpd.GeoDataFrame(geometry=buffered, crs='EPSG:32605').to_crs('EPSG:4326')
        
        geojson = mapping(buffered_gdf.geometry.iloc[0])
        
        search = catalog.search(
            collections=["landsat-c2-l2"],
            intersects=geojson,
            datetime="2022-06-01/2022-06-30",
            query={
                "platform": {"eq": "landsat-9"},
                "eo:cloud_cover": {"lt": 20}
            }
        )
        
        items = list(search.items())
        print(f"Found {len(items)} scenes for reservoir {i+1}")
        
        if not items:
            print(f"No scenes found for reservoir {i+1}!")
            continue
        
        try:
            data = load(
                items,
                geopolygon=geojson,
                bands=["green", "nir08"],
                groupby="solar_day",
                chunks={"x": 1024, "y": 1024},
                resolution=30
            )
            
            data_selected = data.isel(time=0)
            green = (data_selected.green * 0.0000275 - 0.2).clip(min=0.0001)
            nir = (data_selected.nir08 * 0.0000275 - 0.2).clip(min=0.0001)
            ndwi = (green - nir) / (green + nir)
            nndwi = ndwi.rio.clip([geojson],crs='EPSG:4326')
            
            # Calculate mean NDWI
            mean_ndwi = float(nndwi.mean().values)
            
            # Get date from data
            date_str = str(data_selected.time.values)[:10]
            
            # Save in test output folder
            nndwi.rio.to_raster(output_path)
            print(f"Saved: reservoir_{i+1}.tif")
            

            
        except Exception as e:
            print(f"Error processing reservoir {i+1}: {e}")
    
    
    print(f"\nTest processing complete!")
    print(f"Results saved in: {output_folder}")

if __name__ == "__main__":
    process_test_reservoirs()
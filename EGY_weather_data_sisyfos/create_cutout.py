import geopandas as gpd
import atlite
import os
import yaml


dirname = os.getcwd() 
 

#----INPUT----------------------------------------------------------
with open(os.path.join(dirname, "config.yaml"), "r", encoding="utf-8") as f:
    config = yaml.load(f, Loader=yaml.FullLoader)  

weather_years = config['weather_years']
gpkg_path = os.path.join(dirname, 'input_data', config['resource_areas_filename'])
layer_name = config['layer_name']
region_name = config['region_name']
features = config['features']
#--------------------------------------------------------------

# Read a specific layer into a GeoDataFrame
region = gpd.read_file(gpkg_path, layer=layer_name)

# outout directory
output_dir = os.path.join(dirname, 'cutouts')
os.makedirs(output_dir, exist_ok=True)

# calculate bounding box which is 0.3 degrees bigger
d = 0.3
bounds = region.total_bounds + [-d, -d, d, d]
print(f"Bounding box (EPSG:4326): \nminx: {bounds[0]}, miny: {bounds[1]}, maxx: {bounds[2]}, maxy: {bounds[3]}")

for weather_year in weather_years:
    print(f"\nDownloading weather data for year {weather_year} ...")

    # download settings
    cutout = atlite.Cutout(
        path=os.path.join(output_dir,f"{region_name}-{weather_year}-era5.nc"), 
        module="era5", 
        x=slice(bounds[0], bounds[2]),  
        y=slice(bounds[1], bounds[3]),
        time=str(weather_year)
    )

    # download
    print('check status: https://cds.climate.copernicus.eu/requests?tab=all\n')
    cutout.prepare(features=features)#, monthly_requests=True, concurrent_requests=True, compression=None) 
    #cutout.prepare(features=['influx', 'temperature'], monthly_requests=True, concurrent_requests=True, compression=None)

import requests
import pandas as pd
import json
import matplotlib.pyplot as plt
import yaml
import os
import geopandas as gpd
import time
from io import StringIO
import calendar


dirname = os.getcwd() 
with open(os.path.join(dirname, "config.yaml"), "r", encoding="utf-8") as f:
    config = yaml.load(f, Loader=yaml.FullLoader)  

# Output directory
output_dir = os.path.join(dirname, "output", 'REninja')
os.makedirs(output_dir, exist_ok=True)

# REninja API access
token = 'a34616d964c3f4cf329fc48f8f1fcb5d38c6c943' #jnsmr@ens.dk
#token = 'c16e3a902731720fe1b711fa2021ecdf01ac4185' #jonas_meier@gmx.de
api_base  = 'https://www.renewables.ninja/api/'

s = requests.session()
# Send token header with each request
s.headers = {'Authorization': 'Token ' + token}


def get_solar_data(lat, lon, year, dataset='merra2', capacity=1, system_loss=0.1, tracking=0, tilt=35, azim=180):

    # Wait 1s before making the request
    time.sleep(1)

    url = api_base + 'data/pv'

    args = {
        'lat': lat,
        'lon': lon,
        'date_from': f'{year}-01-01',
        'date_to': f'{year}-12-31',
        'dataset': dataset,
        'capacity': capacity,
        'system_loss': system_loss,
        'tracking': tracking,
        'tilt': tilt,
        'azim': azim,
        'format': 'json'
    }
    
    r = s.get(url, params=args)
    
    # Parse JSON to get a pandas.DataFrame of data and dict of metadata
    parsed_response = json.loads(r.text)

    #data = pd.read_json(json.dumps(parsed_response['data']), orient='index') #line from REninja example but gives warning
    data = pd.read_json(StringIO(json.dumps(parsed_response['data'])), orient='index')
    metadata = parsed_response['metadata']
    
    return data, metadata


def get_wind_data(lat, lon, turbine, year, capacity=1.0, height=100):

    # Wait 1s before making the request
    time.sleep(1)

    url = api_base + 'data/wind'
    
    args = {
        'lat': lat,
        'lon': lon,
        'date_from': f'{year}-01-01',
        'date_to': f'{year}-12-31',
        'capacity': capacity,
        'height': height,
        'turbine': turbine,
        'format': 'json'
    }
    
    r = s.get(url, params=args)
    
    # Parse JSON to get a pandas.DataFrame of data and dict of metadata
    parsed_response = json.loads(r.text)

    #data = pd.read_json(json.dumps(parsed_response['data']), orient='index') #line from REninja example but gives warning
    data = pd.read_json(StringIO(json.dumps(parsed_response['data'])), orient='index')
    metadata = parsed_response['metadata']
    
    return data, metadata


def drop_last_day_hours_leap(df, datetime_col=None):
    if datetime_col is None:
        dt_index = df.index
    else:
        dt_index = pd.to_datetime(df[datetime_col])
    if calendar.isleap(dt_index.year.unique()) == True:
        # Drop all hours on the last day
        mask = ~( (dt_index.month == 12) & (dt_index.day == 31) )
        df = df.loc[mask]
    return df



#--------main part--------

solar_coords = config['solar_coords']
# Prepare an empty DataFrame to store all sites
all_solar_data = pd.DataFrame()

# # Loop through each site 
# for year in config['weather_years']:
#     all_solar_data = pd.DataFrame()
#     for area, loc in solar_coords.items():
#         print(f"solar: {area} - {year}")
#         lat = loc['lat']
#         lon = loc['lon']
#         # Fetch solar data 
#         data, metadata = get_solar_data(lat, lon, year, dataset='merra2')
#         # Rename the single column to the area's name
#         data.columns = [area]
#         # Append to the master DataFrame
#         all_solar_data = pd.concat([all_solar_data, data], axis=1)  # axis=1 to add as new column
#     all_solar_data = rop_last_day_hours_leap(all_solar_data)
#     # Save each year's data to a separate CSV
#     all_solar_data.to_csv(os.path.join(output_dir, f'REninja_hourly_cf_solar0axis_{year}.csv'))


wind_coords = config['wind_coords']
for year in config['weather_years']:
    all_wind_data = pd.DataFrame()
    for area, loc in wind_coords.items():
        print(f"wind: {area} - {year}")
        lat = loc['lat']
        lon = loc['lon']
        # Fetch wind data (replace "Vestas V90 2000" and year as needed)
        data, metadata = get_wind_data(lat, lon, turbine="Vestas V90 3000", year=year)
        # Rename the single column to the area's name
        data.columns = [area]
        # Append to the master DataFrame
        all_wind_data = pd.concat([all_wind_data, data], axis=1)  # axis=1 to add as new column
    all_wind_data = drop_last_day_hours_leap(all_wind_data)
    # Save each year's data to a separate CSV
    all_wind_data.to_csv(os.path.join(output_dir, f'REninja_hourly_cf_wind_{year}.csv'))

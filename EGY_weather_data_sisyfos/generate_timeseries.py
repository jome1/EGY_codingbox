import os
import atlite
import geopandas as gpd
import pandas as pd
import calendar
import yaml

print(f"\natlite version: { atlite.__version__}\n")


# --- Directories ---
dirname = os.getcwd()
cutouts_folder = os.path.join(dirname, "cutouts")

with open(os.path.join(dirname, "config.yaml"), "r", encoding="utf-8") as f:
    config = yaml.load(f, Loader=yaml.FullLoader)  

# Output directory
output_dir = os.path.join(dirname, "output")
os.makedirs(output_dir, exist_ok=True)

# --- Input Data ---
nrea_lands_file = os.path.join(dirname, "input_data", "NREA_lands.gpkg")
nrea_lands_model_areas = (gpd.read_file(nrea_lands_file,crs=4326,layer="multipolygons_allG_model-areas",).set_index("model_area"))
model_areas_file = os.path.join(dirname,'input_data',"GADM_CUSTOM_model_regions_areas.gpkg")
model_areas = gpd.read_file(model_areas_file, layer='governorates').set_index("governorate_model_area_name")
turbine_models = config['turbine_models']
demand_hydro_battery_timeseries = pd.read_csv(os.path.join(dirname, 'input_data', 'demand_hydro_battery.csv'), delimiter=';')

# --- functions ---
def drop_leap_day_hours(df, datetime_col=None):
    if datetime_col is None:
        dt_index = df.index
    else:
        dt_index = pd.to_datetime(df[datetime_col])
    if calendar.isleap(dt_index.year.unique()) == True:
        if pd.Timestamp(year=year, month=2, day=29, hour=0) in df.index:
            # Drop Feb 29
            mask = ~((dt_index.month == 2) & (dt_index.day == 29))
            df = df.loc[mask]
    return df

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



# --------main part--------
files = [f for f in os.listdir(cutouts_folder) if f.endswith(".nc")]
for file in files:
    file_path = os.path.join(cutouts_folder, file)

    # Load cutout
    cutout = atlite.Cutout(file_path)
    # Extract year from cutout
    year = int(cutout.data.time[0].dt.year.values)
    print(f"Processing year: {year}")


    # --- WIND ---
    wind_dfs = []
    for turbine in turbine_models.keys():
        print(turbine)
        cf_wind = cutout.wind(
            turbine=turbine,
            per_unit=True,
            shapes=nrea_lands_model_areas,
        )
        cf_wind_df = cf_wind.to_pandas()
        # Drop Aswan and Benban (solar only)
        cf_wind_df = cf_wind_df.drop(columns=["Aswan", "Benban"])
        cf_wind_df = drop_leap_day_hours(cf_wind_df)
        # Add turbine name to every column name (use Balmorel turbine name which is stored in as dict in config)
        cf_wind_df.columns = [f"{turbine_models[turbine]}_" + col for col in cf_wind_df.columns]
        # Save to CSV
        #cf_wind_df.to_csv(os.path.join(output_dir, f"hourly_cf_wind_{year}_{turbine}.csv"))
        wind_dfs.append(cf_wind_df)

    # Concatenate all wind turbine DataFrames horizontally
    all_wind_df = pd.concat(wind_dfs, axis=1)

    print('solar')
    # --- SOLAR FIXED (0-axis) ---
    cf_pv_0axis = cutout.pv(
        panel="CSi",
        orientation={"slope": 35.0, "azimuth": 180.0},
        shapes=model_areas,
        tracking=None,
        per_unit=True,
    )
    cf_pv_0axis_df = cf_pv_0axis.to_pandas()
    # # Drop Benban (it uses tracking solar)
    # cf_pv_0axis_df = cf_pv_0axis_df.drop(columns=["Benban"])
    cf_pv_0axis_df = drop_leap_day_hours(cf_pv_0axis_df)
    # Add 'solar' to every column name
    cf_pv_0axis_df.columns = ["PV_" + col for col in cf_pv_0axis_df.columns]
    # Save to CSV
    #cf_pv_0axis_df.to_csv(os.path.join(output_dir, f"hourly_cf_solar0axis_{year}.csv"))

    # --- SOLAR TRACKING (1-axis horizontal) ---
    cf_pv_1axis = cutout.pv(
        panel="CSi",
        orientation={"slope": 0, "azimuth": 180.0},
        shapes=nrea_lands_model_areas.loc[["Benban"]],
        tracking="horizontal",
        per_unit=True,
    )
    cf_pv_1axis_df = cf_pv_1axis.to_pandas()
    # # Keep only Benban (tracking site)
    # cf_pv_1axis_df = cf_pv_1axis_df[["Benban"]]
    cf_pv_1axis_df = drop_leap_day_hours(cf_pv_1axis_df)
    # Add 'solar' to every column name
    cf_pv_1axis_df.columns = ["PV_" + col for col in cf_pv_1axis_df.columns]
    # Save to CSV
    #cf_pv_1axis_df.to_csv(os.path.join(output_dir, f"hourly_cf_solar1axis_{year}.csv"))

    # --- COMBINED CSV ---
    combined_df = pd.concat([all_wind_df, cf_pv_0axis_df, cf_pv_1axis_df], axis=1)
    combined_df.to_csv(os.path.join(output_dir, f"hourly_cf_timeseries_{year}.csv"))

    # Localize to Cairo timezone
    # combined_df = combined_df.tz_localize('UTC') 
    # combined_df = combined_df.tz_convert('Africa/Cairo') 
    # combined_df.to_csv(os.path.join(output_dir, f"local_hourly_cf_timeseries_{year}.csv"))

    # put two last rows to the top
    combined_df = pd.concat([combined_df.tail(2), combined_df.iloc[:-2]])

    # add hydro and demand timeseries
    #combined_df = combined_df.reset_index() #turn timeseries index into column
    combined_df = combined_df.reset_index(drop=True)
    combined_df2 = pd.concat([combined_df, demand_hydro_battery_timeseries], axis=1)
    combined_df2.to_csv(os.path.join(output_dir, f"TVAR{year}.csv"), index=False, sep=",")


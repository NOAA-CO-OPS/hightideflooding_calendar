## REGIONAL HIGH TIDE FLOODING (HTF) CALENDAR
##
## Description: Compiling daily likelihood of high tide flooding (HTF) for the next three months data from NOAA CO-OPS'S High Tide Flooding Outlook 
##              (https://tidesandcurrents.noaa.gov/high-tide-flooding/monthly-outlook.html) at various tide gauges to create
##               a singular csv importable into Google Calendar.
##
## This script uses the noaa_coops library to retrieve HTF predictions for the next three months for multiple stations defined from a bounding box, 
## formats it into a DataFrame, and saves it as a CSV file suitable for Google Calendar import based on the user input 
## for start and end date, threshold for HTF, region, and minimum likelihood. The CSV includes the station name, date, 
## likelihood percentage, and links to NOAA's tide predictions (long term forecast) and water level (real time data) 
## for the specified date, and the Coastal Inundation Dashboard for each station.
##
## Users will need to manually import the resulting ics file into Google Calendar, Outlook, or Apple Calendar as a new calendar (recommended separate from your personal calendar) to view the 
## HTF likelihood events for each station.     
##           
## Authors: Liana Heberer, Matthew Conlin, Karen Kavanaugh, Bret Folger, William Brooks, Doug Marcy, Aranzazu Lascurain


import argparse
import datetime
import logging
from ics import Calendar as IcsCalendar, Event as IcsEvent
from noaa_coops import Station, get_stations_from_bbox
from noaa_coops.station import COOPSAPIError
import numpy as np
import pandas as pd
from pprint import pformat
import requests


def get_region_station_ids(region):
    '''
    This function returns unique station IDs within the requested region, for use in later warning messages.
    '''
    if isinstance(region, str):
        states = state_by_region(region)
        region_bbox_list = [
            (state, bbox_by_state(state)) for state in states
        ]
    elif isinstance(region, list):
        if len(region) == 4 and all(isinstance(x, (float, int)) for x in region):
            region_bbox_list = [("custom bounding box", region)]
        else:
            region_bbox_list = []
            for region_name in region:
                states = state_by_region(region_name)
                region_bbox_list.extend(
                    (state, bbox_by_state(state)) for state in states
                )

    station_ids_in_region = []
    for state_name, region_bbox in region_bbox_list:
        lat_coords = [region_bbox[0], region_bbox[1]]
        lon_coords = [region_bbox[2], region_bbox[3]]
        station_ids = get_stations_from_bbox(lat_coords=lat_coords, lon_coords=lon_coords)
        logging.info(
            pformat(f"Station IDs for {state_name} {region_bbox}: {station_ids}")
        )
        for station_id in station_ids:
            if station_id not in station_ids_in_region:
                station_ids_in_region.append(station_id)
    return station_ids_in_region


def get_region_station_thresholds(station_ids):
    '''
    This function returns each station's name and whether its NOS/NWS minor threshold exists, used for providing warning messages to the user about potential gaps in the calendar data for stations without thresholds.
    '''
    station_thresholds = {}
    metadata_url = (
        "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/"
        "stations/{station_id}.json?expand=floodlevels&units=english"
    )
    for station_id in station_ids:
        response = requests.get(
            metadata_url.format(station_id=station_id),
            timeout=30,
        )
        response.raise_for_status()
        station_data = response.json().get("stations", [])
        if not station_data:
            raise ValueError(
                f"No station data returned for station {station_id} when checking flood levels."
            )
        station = station_data[0]
        floodlevels = station.get("floodlevels") or {}
        station_thresholds[station_id] = {
            "name": station.get("name") or "Unknown station",
            "state": station.get("state") or "Unknown state",
            "nos_minor": floodlevels.get("nos_minor") is not None,
            "nws_minor": floodlevels.get("nws_minor") is not None,
        }
    return station_thresholds


def get_region_htf_preds(region, threshold_type, verbose):
    '''
    This function retrieves the station IDs within the bounding box, constructs and prints the API request URLs for each station, 
    and outputs the data as JSON files for dataframe creation and eventual ics and csv export for import into Google Calendar, Outlook, and Apple Calendar 
    '''
    if verbose:
        logging.basicConfig(level=logging.INFO)
    else:
        logging.basicConfig(level=logging.WARNING)

    logging.info("Started at " + datetime.datetime.now().strftime('%m-%d-%Y %H:%M:%S'))

    start_date = datetime.datetime.now().replace(hour=0,minute=0,second=0,microsecond=0) # Today #
    end_date = start_date + pd.DateOffset(months=2) - pd.DateOffset(minutes=1)  # Through the next two months

    station_ids = get_region_station_ids(region)
    station_thresholds = get_region_station_thresholds(station_ids)
    stations_with_nos_minor = sum(
        station_info["nos_minor"] for station_info in station_thresholds.values()
    )
    stations_with_nws_minor = sum(
        station_info["nws_minor"] for station_info in station_thresholds.values()
    )
    stations_with_both_minor = sum(
        station_info["nws_minor"] and station_info["nos_minor"]
        for station_info in station_thresholds.values()
    )
    stations_without_nws_with_nos_minor = [
        f"{station_info['name']}, {station_info['state']} ({station_id})"
        for station_id, station_info in station_thresholds.items()
        if not station_info["nws_minor"] and station_info["nos_minor"]
    ]
    stations_without_nos_with_nws_minor = [
        f"{station_info['name']}, {station_info['state']} ({station_id})"
        for station_id, station_info in station_thresholds.items()
        if not station_info["nos_minor"] and station_info["nws_minor"]
    ]
    stations_without_minor_thresholds = [
        f"{station_info['name']}, {station_info['state']} ({station_id})"
        for station_id, station_info in station_thresholds.items()
        if not station_info["nws_minor"] and not station_info["nos_minor"]
    ]
    base_url = "https://api.tidesandcurrents.noaa.gov/dpapi/prod/webapi/htb.json"
    region_data_combined = []
    params = {"start_date": start_date.strftime('%Y%m%d'),
              "end_date": end_date.strftime('%Y%m%d'),
              "station_flood": "true",
              "units": "english"}
    
    # "any_minor" threshold_type uses nws_minor where present and otherwise nos_minor
    for station_id in station_ids:
        station_threshold = station_thresholds[station_id]
        station_threshold_type = threshold_type
        if threshold_type == "any_minor":
            if station_threshold["nws_minor"]:
                station_threshold_type = "nws_minor"
            elif station_threshold["nos_minor"]:
                station_threshold_type = "nos_minor"
            else:
                continue
        
    # Skip stations that don't have the requested threshold type
        if (
            threshold_type == "nws_minor"
            and not station_threshold["nws_minor"]
        ):
            continue
        params["threshold"] = station_threshold_type
        params["station"] = station_id
        response = requests.get(base_url, params=params, timeout=30)
        logging.info(f"URL: {response.url}, Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            station_records = [
                {
                    "date": daily_record["date"],
                    "likelihood": daily_record["likelihood"],
                    "threshold_type": station_threshold_type,
                    "threshold": daily_record["threshold"],
                    "stationName": data.get("stationName"),
                    "stationId": data.get("stationId"),
                    "distanceToThreshold": daily_record["disttothreshold"],
                    "updated": daily_record["updated"]
                }
                for threshold_data in data.get("floodLikelihood", [])
                for row in threshold_data.values()
                for daily_record in row
            ]
            region_data_combined.extend(station_records)
        else:
            logging.error(
                f"Please rerun the script. Failed to retrieve data for station {station_id}. Status code: {response.status_code}, Response: {response.text}"
            )

    # counts for stations with missing thresholds to inform the user of potential gaps in the calendar data
    return (
        region_data_combined,
        len(station_ids),
        stations_with_nos_minor,
        stations_with_nws_minor,
        stations_with_both_minor,
        stations_without_nws_with_nos_minor,
        stations_without_nos_with_nws_minor,
        stations_without_minor_thresholds,
    )

def log_station_threshold_counts(
    region,
    threshold_type,
    station_count,
    stations_with_nos_minor,
    stations_with_nws_minor,
    stations_with_both_minor,
    stations_without_nws_with_nos_minor,
    stations_without_nos_with_nws_minor,
    stations_without_minor_thresholds,
):
    '''
    For any named threshold_type, this function returns a logging warning with the count of stations in a region with each threshold type to inform users of potential data gaps. 

    '''
    if threshold_type not in {"any_minor", "nws_minor", "nos_minor"}:
        return

    if threshold_type == "nws_minor":
        missing_threshold_label = "nws_minor"
        stations_missing_threshold = (
            stations_without_nws_with_nos_minor
            + stations_without_minor_thresholds
        )
    elif threshold_type == "nos_minor":
        missing_threshold_label = "nos_minor"
        stations_missing_threshold = (
            stations_without_nos_with_nws_minor
            + stations_without_minor_thresholds
        )
    else:
        missing_threshold_label = "nos_minor or nws_minor"
        stations_missing_threshold = stations_without_minor_thresholds

    logging.warning(
        "Available threshold counts for %d total stations in %s region: "
        "%d with both nws_minor and nos_minor, %d with only nws_minor, %d with only nos_minor, %d with neither. "
        "The following stations do not have a %s threshold and therefore will not appear in the results even if there is a chance of flooding: %s.",
        station_count,
        region,
        stations_with_both_minor,
        stations_with_nws_minor - stations_with_both_minor,
        stations_with_nos_minor - stations_with_both_minor,
        len(stations_without_minor_thresholds),
        missing_threshold_label,
        ", ".join(stations_missing_threshold) or "None",
    )

def save_region_calendar(save_dir, region, save_name, region_data, threshold_type, minimum_likelihood, cal_language, verbose):
    '''
    This function returns a CSV and ics file formatted for import into your calendar of choice, with the likelihood of high tide flooding for each station on each date, 
    along with links to NOAA's tide predictions, water levels, weather, and the Coastal Inundation Dashboard for each station

    '''
    if verbose:
        logging.basicConfig(level=logging.INFO)
    else:
        logging.basicConfig(level=logging.WARNING)

    # template for Google Calendar import CSV
    calendar_columns = [
        "Subject", "Start Date", "Start Time", "End Date", "End Time",
        "All day event", "Description"
    ]
    ouptut_language = "_es" if cal_language == "es" else ""
    if save_name is None:
        if isinstance(region, list):
            save_name = "_".join(region)
        else:
            save_name = region
    output_path_csv = f"{save_dir}/htf_{save_name}_{minimum_likelihood}%min_{threshold_type}_MHHW_calendar{ouptut_language}.csv"
    output_path_ics = f"{save_dir}/htf_{save_name}_{minimum_likelihood}%min_{threshold_type}_MHHW_calendar{ouptut_language}.ics"

    # create an empty CSV or ics if no data is returned for a region
    if not region_data:
        pd.DataFrame(columns=calendar_columns).to_csv(output_path_csv, index=False)
        logging.warning(f"No data returned for {region}; created an empty CSV at {output_path_csv}")
        return

    # our dataframe will be created from the region_data list of dictionaries
    final_df = pd.DataFrame(region_data)
    
    # Add a monthly reminder on the last day of each returned month to remind users to rerun the script for the latest model results
    reminder_dates = (
        pd.to_datetime(final_df["date"])
        .dt.to_period("M")
        .drop_duplicates()
        .sort_values()
        .map(
            lambda month: datetime.date(
                month.year, month.month, month.days_in_month
            )
        )
    )

    # round the likelihood values and filter the DataFrame based on the minimum_likelihood
    final_df["likelihood"] = pd.to_numeric(final_df["likelihood"], errors="coerce")
    final_df["likelihood"] = final_df["likelihood"].apply(round_likelihood)
    final_df = final_df[final_df["likelihood"] >= minimum_likelihood].copy()

    # given the returned dates, retrieve the high and low tide predictions for each station and add them to the df
    final_df["Date"] = pd.to_datetime(final_df["date"])
    tide_lookup = {}
    for station_id, station_rows in final_df.groupby("stationId"):
        requested_dates = station_rows["Date"].dt.strftime("%Y%m%d")
        if len(requested_dates)==1:
            new_date = pd.Series([(pd.to_datetime(requested_dates.iloc[0]) + pd.DateOffset(days=1)).strftime('%Y%m%d')])
            requested_dates = pd.concat([requested_dates, new_date], ignore_index=True)
        daily_tides = get_daily_tides(
            station_id,
            start_date=requested_dates.min(),
            end_date=requested_dates.max(),
        )
        for date, tides in daily_tides.items():
            tide_lookup[(str(station_id), date)] = tides

    # add the high and low tide predictions to the final_df
    final_df["dailyTides"] = [
        tide_lookup.get(
            (str(station_id), date.strftime("%Y-%m-%d")),
            {"high": "", "low": ""},
        )
        for station_id, date in zip(final_df["stationId"], final_df["Date"])
    ]
    final_df["highTides"] = [tides.get("high", "") for tides in final_df["dailyTides"]]
    final_df["highTides"] = final_df["highTides"].replace('','Not found').replace(np.nan,'Not found')
    final_df["lowTides"] = [tides.get("low", "") for tides in final_df["dailyTides"]]
    final_df["lowTides"] = final_df["lowTides"].replace('','Not found').replace(np.nan,'Not found')
    if cal_language == "es":
        subject_label =  "Inundación durante mareas altas:  " 
        likelihood_label = "% de probabilidad"
    else:
        subject_label = "HTF: "
        likelihood_label = "% likely"
    final_df["Subject"] = (
            f"{subject_label} " + final_df["stationName"] + " (" +
            final_df["likelihood"].astype(str) + f"{likelihood_label}" + ")"
        )

    # format the dataframe to match the Google Calendar import template, with links in the description for NOAA CO-OPS predicted tides, 
    # real-time water levels, and the coastal inundation dashboard for each station
    final_df["Start Date"] = final_df["Date"].dt.strftime("%m/%d/%Y")
    final_df["Start Time"] = "12:01 AM"
    final_df["End Date"] = final_df["Date"].dt.strftime("%m/%d/%Y")
    final_df["End Time"] = "11:59 PM"
    final_df["All day event"] = "TRUE"
    if cal_language == "es":
        description_labels = {
            "model_date": "Fecha del modelo: ",
            "model_note": "\nLas simulaciones del modelo se realizan mensualmente. No olvide de actualizar este calendario con la simulación más reciente para disponer de resultados actualizados.",
            "station": "\nEstación de mareas: ",
            "threshold_type": "\nTipo de umbral: ",
            "threshold": f"\nUmbral (pies sobre MHHW): ",
            "distance": "\nDistancia al umbral (pies): ",
            "predicted_tides": "\n\nPredicciones de mareas de NOAA CO-OPS: ",
            "high_tides": f"\n - Mareas Altas (hora local, MHHW): ",
            "low_tides": f"\n - Mareas Bajas (hora local, MHHW): ",
            "chart": "\nTabla de mareas: ",
            "flood_warnings": "\n\nConsulte las alertas de inundaciones en tiempo real en el sitio de NOAA CO-OPS: ",
            "water_levels": "\n\nObserve los niveles de agua tanto en tiempo real como históricos en NOAA CO-OPS: ",
            "webcam": "\n\nVea imágenes en vivo desde las cámaras web de la red WebCOOS: https://webcoos.org/",
            "weather": "\n\nObtenga los últimos pronósticos del tiempo: https://www.weather.gov/"
        }
    else:
        description_labels = {
            "model_date": "Model run date: ",
            "model_note": "\nModel runs are completed monthly, be sure to update this calendar with the most recent model run for up-to-date results.",
            "station": "\nStation: ",
            "threshold_type": "\nThreshold type: ",
            "threshold": f"\nThreshold (ft above MHHW): ",
            "distance": f"\nDistance to Threshold (ft): ",
            "predicted_tides": "\n\nNOAA CO-OPS Predicted Tides:",
            "high_tides": f"\n - High tides (local, MHHW): ",
            "low_tides": f"\n - Low tides (local, MHHW): ",
            "chart": "\nTide Chart: ",
            "flood_warnings": "\n\nCheck for real-time flood warnings from NOAA CO-OPS Coastal Inundation Dashboard: ",
            "water_levels": "\n\nObserve real-time and past NOAA CO-OPS Water Levels: ",
            "webcam": "\n\nSee live webcam imagery from the WebCOOS network: https://webcoos.org/",
            "weather": "\n\nCheck the weather forecast: https://www.weather.gov/"
        }

    final_df["Description"] = (
    description_labels["model_date"] + final_df['updated'] +
    description_labels["model_note"] +
    "\n" +
    description_labels["station"] + final_df["stationName"] +
    description_labels["threshold_type"] + final_df["threshold_type"].astype(str) +
    description_labels["threshold"] + final_df["threshold"].astype(str) +
    description_labels["distance"] + final_df["distanceToThreshold"].astype(str) +
    description_labels["predicted_tides"] +
    description_labels["high_tides"] + final_df["highTides"].astype(str) +
    description_labels["low_tides"] + final_df["lowTides"].astype(str) +
    description_labels["chart"] + "https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id=" +
    final_df["stationId"].astype(str) +
    "&units=standard&bdate=" + final_df["Date"].dt.strftime("%Y%m%d") +
    "&edate=" + final_df["Date"].dt.strftime("%Y%m%d") +
    "&timezone=LST/LDT&clock=12hour&datum=MHHW&interval=hilo&action=dailychart" + 
    description_labels["flood_warnings"] + "https://tidesandcurrents.noaa.gov/inundationdb/index.html?id=" +
    final_df["stationId"].astype(str) +
    description_labels["water_levels"] + "https://tidesandcurrents.noaa.gov/waterlevels.html?id=" +
    final_df["stationId"].astype(str) +
    "&units=standard&bdate=" + final_df["Date"].dt.strftime("%Y%m%d") +
    "&edate=" + final_df["Date"].dt.strftime("%Y%m%d") +
    "&timezone=GMT&datum=MHHW&interval=6&action=" +
    description_labels["webcam"] +
    description_labels["weather"] 
    )
    if cal_language == "es":
        reminder_title = "Recordatorio: Vuelva a ejecutar el script noaa_htf_calendar y actualize el calendario"
        reminder_description = (
            "Favor de reejecutar el script noaa_htf_calendar para obtener"
            "los resultados más recientes del modelo, los cuales podrían"
            "cambiar la probabilidad de los eventos. Si vuelves a ejecutar el script"
            "desde el mismo directorio local, se sobrescribirá el archivo"
            "'.ics' existente. El archivo '.ics' actualizado debe volver "
            "a cargarse en este mismo calendario; esto actualizará"
            "automáticamente los eventos existentes y añadirá cualquier evento nuevo."
            "Para obtener más información, consulte el README en"
            "https://github.com/NOAA-CO-OPS/hightideflooding_calendar."
        )
    else:
        reminder_title = "Reminder: Rerun noaa_htf_calendar script and refresh calendar" 
        reminder_description = (
            "Please rerun the noaa_htf_calendar script for the latest model results "
            "which could change the likelihood of events. Rerunning the script from "
            "the same local directory will overwrite the existing ics file. The updated "
            "ics file should be reuploaded to this existing calendar and will update "
            "existing events automatically and add any new events. For more "
            "information, see the README at "
            "https://github.com/NOAA-CO-OPS/hightideflooding_calendar."
        )
    reminder_rows = [
        {
            "Subject": reminder_title,
            "Start Date": reminder_date.strftime("%m/%d/%Y"),
            "Start Time": "12:01 AM",
            "End Date": reminder_date.strftime("%m/%d/%Y"),
            "End Time": "11:59 PM",
            "All day event": "TRUE",
            "Description": reminder_description,
        }
        for reminder_date in reminder_dates
    ]
    calendar_output_df = pd.concat(
        [final_df[calendar_columns], pd.DataFrame(reminder_rows, columns=calendar_columns)],
        ignore_index=True,
    )
    calendar_output_df.to_csv(output_path_csv, index=False)

    # convert any NaN or float values to empty strings for pd  
    final_df["Description"] = final_df["Description"].fillna("").astype(str)
    
    # ensure all-day event for calendar import and create an ics file for import into Google Calendar, Outlook, and Apple Calendar
    ics_calendar = IcsCalendar()
    for _, calendar_row in final_df.iterrows():
        event_date = calendar_row["Date"].date()
        event = IcsEvent(
            name=calendar_row["Subject"],
            begin=datetime.datetime.combine(event_date, datetime.time.min),
            end=datetime.datetime.combine(event_date, datetime.time.min),
            description=calendar_row["Description"],
            uid=(f"{calendar_row['stationId']}-{event_date:%Y%m%d}-{threshold_type}@noaa-htf-calendar"),
        )
        event.make_all_day()
        ics_calendar.events.add(event)

    for reminder_date in reminder_dates:
        event = IcsEvent(
            name=reminder_title,
            begin=datetime.datetime.combine(reminder_date, datetime.time.min),
            end=datetime.datetime.combine(reminder_date, datetime.time.min),
            description=reminder_description,
            uid=(
                f"{save_name}-{threshold_type}-rerun-"
                f"{reminder_date:%Y%m}@noaa-htf-calendar"
            ),
        )
        event.make_all_day()
        ics_calendar.events.add(event)

    with open(output_path_ics, "w", encoding="utf-8") as ics_file:
        ics_file.write(ics_calendar.serialize())
    logging.warning(f"Saved {len(calendar_output_df)} rows to {output_path_csv}")
    logging.warning(f"Saved {len(ics_calendar.events)} events to {output_path_ics}")


def get_daily_tides(station_id, start_date, end_date):
    '''
    This function uses the NOAA Tides and Currents API to get the predictions by date and station, both of which are defined by the 
    save_region_calendar function  
    '''
    try:
        station = Station(station_id)
        df = station.get_data(begin_date=start_date,
                              end_date=end_date,
                              product='predictions',
                              datum='MHHW',
                              units='english',
                              time_zone='lst_ldt',
                              interval='hilo').reset_index()
    except COOPSAPIError as error:
        if "No Predictions data was found" not in str(error):
            raise
        logging.warning(
            "No MHHW tide predictions available for station %s; leaving tide details blank. %s",
            station_id,
            error,
        )
        return {}
    except requests.exceptions.JSONDecodeError as error:
        logging.warning(
            "Could not retrieve tide predictions for station %s because NOAA "
            "returned a non-JSON response: %s. Calendar events will omit tide "
            "details for this station.",
            station_id,
            error,
        )
        return {}
    df.loc[df['type']=='H','type'] = 'High'
    df.loc[df['type']=='L','type'] = 'Low'
    t_col = pd.to_datetime(df['t'])
    dates = t_col.dt.strftime('%Y-%m-%d')
    formatted_values = t_col.dt.strftime('%H:%M') + " (" + df['v'].astype(str) + " ft)"
    final_dict = (formatted_values
        .groupby([dates, df['type'].str.lower()])
        .agg('; '.join)
        .unstack()
        .to_dict(orient='index'))
    return final_dict

# Flood likelihood percentages are rounded based on the precision of the model: 0 to <5% rounds to 0%, 5 to 100% rounds to the nearest 5%.
def round_likelihood(value):
    '''
    Round likelihoods.
    '''
    if pd.isna(value):
        return 0
    else:
        if float(value) < 5:
            return 0
        else:
            return int(round(float(value) / 5) * 5)


def state_by_region(region_name):
    if region_name in ['Northeast','Mid-Atlantic','Southeast',
                   'GulfCoast','WestCoast','EasternPacificIslands',
                   'WesternPacificIslands','Caribbean']:
        if region_name == 'Northeast':
            states = ['ME','NH','MA','RI','CT']
        elif region_name == 'Mid-Atlantic':
            states = ['NY','NJ','PA','DE','MD','DC','VA']
        elif region_name == 'Southeast':
            states = ['NC','SC','GA','FL']
        elif region_name == 'GulfCoast':
            states = ['FL','AL','MS','LA','TX']
        elif region_name == 'WestCoast':
            states = ['CA','OR','WA']
        elif region_name == 'EasternPacificIslands':
            states = ['HI','MID','AS']
        elif region_name == 'WesternPacificIslands':
            states = ['WK','KW','GU']
        elif region_name == 'Caribbean':
            states = ['PR','USVI']
        return states
    else:
        return [region_name]


def bbox_by_state(state):
    '''
    This function returns the bounding box for a given region name, US coastal state abbreviation, and US territory abbreviation. 
    '''
    state_boxes = {
        "AL": [30.1, 35.0, -88.5, -84.9],
        "AK": [51.2, 71.4, -179.2, -129.9],
        "CA": [32.5, 42.0, -124.4, -114.1],
        "CT": [40.9, 42.0, -73.7, -71.8],
        "DC": [38.8, 39.0, -77.1, -76.9],
        "DE": [38.4, 39.8, -75.8, -75.0],
        "FL": [24.4, 31.0, -87.6, -80.0],
        "GA": [30.3, 35.0, -85.6, -80.8], 
        "HI": [18.9, 22.3, -160.3, -154.8],
        "LA": [28.9, 33.0, -94.0, -88.8],
        "ME": [43.0, 47.5, -71.1, -66.9],
        "MD": [37.9, 39.7, -79.5, -75.0],
        "MA": [41.2, 42.9, -73.5, -69.9],
        "MS": [30.1, 35.0, -91.7, -88.1],
        "NH": [42.7, 45.3, -72.6, -70.6],
        "NJ": [38.9, 41.4, -75.6, -73.9],
        "NY": [40.5, 45.0, -79.8, -73.5],
        "NC": [33.8, 36.6, -84.3, -75.4],
        "OR": [42.0, 46.3, -124.6, -116.5],
        "PA": [39.8, 40.15, -75.45, -74.7],
        "RI": [41.1, 42.0, -71.9, -71.1],
        "SC": [32.0, 35.2, -83.4, -78.5],
        "TX": [25.8, 36.5, -106.6, -93.5],
        "VA": [36.5, 39.5, -83.7, -75.2],
        "WA": [45.5, 49.0, -124.8, -116.9], 
        #US Territories
        "AS": [-14.4, -14.1, -170.9, -169.4], #American Samoa
        "MID": [28.1, 28.3, -177.5, -177.2],  #Midway Atoll
        'WK': [19.2, 19.33, -166.5, -166.7],  #Wake Island
        'KW': [8.6, 9.6, -166.6, -168.0], #Kwajalein
        "GU": [13.2, 13.7, 144.6, 145.0], #Guam
        "CNMI": [14.1, 20.6, 144.8, 146.1], #Commonwealth of the Northern Mariana Islands
        "PR": [17.9, 18.5, -68.0, -65.2], #Puerto Rico
        "USVI": [17.6, 18.4, -65.1, -64.5] #US Virgin Islands
    }
    return state_boxes.get(state)


def parse_region_arg(region_args):
    if not region_args:
        return None
    if len(region_args) == 4:
        try:
            return [float(x) for x in region_args]
        except ValueError:
            pass
    if len(region_args)==1:
        return region_args[0]
    return region_args


def check_threshold_type_arg(threshold_type):
    if threshold_type not in ['any_minor','nos_minor','nws_minor','0.5','1.0','1.5','2.0','2.5']:
        raise ValueError('threshold_type must be one of the following: any_minor, nos_minor, nws_minor, 0.5, 1.0, 1.5, 2.0, 2.5')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run HTF calendar creation from the command line')
    parser.add_argument('--region',
                        nargs='+',
                        default='WestCoast',
                        help="The region to query. Can be a single region, a n-element list of regions, or a four-element bounding box of floats in the following format: lat_min, lat_max, lon_min, lon_max. For example: --region WestCoast Gulfcoast ; --region CA OR ; --region Southeast MD ; --region 20 40 -80 -60. Default value is WestCoast.")
    parser.add_argument('--threshold_type',
                        type=str,
                        default='nws_minor',
                        help='The flood elevation threshold to use. "any_minor" uses nws_minor where present and otherwise nos_minor. Other options are "nos_minor", "nws_minor", "0.5", "1.0", "1.5", "2.0", and "2.5". Numeric values represent feet above mean higher high water datum. Default value is nws_minor.')
    parser.add_argument('--min_likelihood',
                        type=float,
                        default=10,
                        help='The minimum likelihood percentage for inclusion in the calendar. Events below this threshold will be excluded from the output CSV. Default value is 10.')
    parser.add_argument('--save_name',
                        type=str,
                        default=None,
                        help='Name to use in output filenames. Default value is the value of the --region arg.')
    parser.add_argument('--save_dir',
                        type=str,
                        default='.',
                        help='The directory in which to save the final csv file. Default is the current directory.')
    parser.add_argument('--cal_language',
                        type=str,
                        default='en',
                        help='The language for the calendar output. Default is English ("en"). Other options include Spanish ("es").') 
    parser.add_argument('--verbose',
                        action='store_true',
                        help='Print logging info to stdout if passed.')
        
    
    args = parser.parse_args()
    check_threshold_type_arg(args.threshold_type)
    region = parse_region_arg(args.region)
    (
        region_data,
        station_count,
        stations_with_nos_minor,
        stations_with_nws_minor,
        stations_with_both_minor,
        stations_without_nws_with_nos_minor,
        stations_without_nos_with_nws_minor,
        stations_without_minor_thresholds,
    ) = get_region_htf_preds(region, args.threshold_type, args.verbose)
    log_station_threshold_counts(region, args.threshold_type,
        station_count,
        stations_with_nos_minor,
        stations_with_nws_minor,
        stations_with_both_minor,
        stations_without_nws_with_nos_minor,
        stations_without_nos_with_nws_minor,
        stations_without_minor_thresholds,
    )
    save_region_calendar(args.save_dir, args.region, args.save_name, region_data, args.threshold_type, args.min_likelihood, args.cal_language, args.verbose)
    

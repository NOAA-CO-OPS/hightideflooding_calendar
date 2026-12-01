# noaa_htf_calendar

A digital calendar creator for NOAA CO-OPS High Tide Flooding Outlook likelihoods. 

---

## Table of Contents
- [Purpose](#purpose)
- [Highlights](#highlights)
- [Important Notes](#important-notes)
  - [Update Monthly](#update-monthly)
  - [Selecting a Flood Threshold](#selecting-a-flood-threshold)
  - [Notes on Methodology](#notes-on-methodology)
- [Installation](#installation)
- [Usage](#usage)
- [Uploading the ics file to your calendar](#uploading-the-ics-file-to-your-calendar)
  - [Initial upload](#initial-upload)
  - [Monthly Update](#monthly-update)
- [Example Output](#example-output)
- [NOAA Open Source Disclaimer](#noaa-open-source-disclaimer)
- [License](#license)

---

## Purpose

Many coastal managers don't regularly check the NOAA Center for Operational Oceanographic Products and Services (CO-OPS) Coastal Inundation Dashboard or NOAA CO-OPS Monthly High Tide Flooding Outlook webpages until a high tide flooding (HTF) event is occurring or has already occurred. This project brings those resources directly to your digital daily calendar so users can set dynamic alerts and notifications to anticipate likely coastal flooding events ahead of time. 

This code creates a digital calendar file with individual events for likely HTF events estimated to occur at each tide gauge in a regional bounding box for three months blocks. Users can quickly create and update calendars with various flooding thresholds, custom minimum likelihoods, and lists of regional extents as csv and ics file outputs formatted for direct upload to most digital daily calendar software (e.g. Google, Outlook, and Apple calendars). Event descriptions detail the HTF event, high tide timing, distance of predicted tide to threshold, and links to NOAA CO-OPS resources and other coastal hazard and weather alerts. Event titles and descriptions are available in either English or Spanish. 

---

## Highlights

The resulting calendar is intended to replicate the data served on the CO-OPs Monthly High Tide Flooding Outlook calendar, but with the added utility to: 
- **Set alerts:** set custom alerts and notifications to prepare for seasonal patterns months ahead of likely HTF events 
- **Create regional calendars:** set a custom bounding box extent to select multiple tide gauges, creating a localized set of HTF events for similar coastlines
- **Customize parameters:** choose thresholds and event likelihoods based on local planning needs and known flooding thresholds
- **See supporting data:** access date- and location-specific links to NOAA CO-OPS water level data, coastal hazard alerts, and weather forecasts for each event
- **Share with partners:** easily add to work or personal calendars, share calendar URL, and embed in webpages
- **Quickly update data**: easily refresh the calendar when data is updated or create multiple use-case calendars as needed
- **También disponible en español**: create Spanish event titles and descriptions to reach a wider audience  

<img width="1733" height="756" alt="csv_htf_calendar_es" src="https://github.com/user-attachments/assets/edf9d599-ed7f-4207-b013-cf007a1d44de" />

---

## Important Notes
### Update Monthly

> **Users must rerun the script monthly and reupload the updated ics file to their calendars to ensure events reflect the most recent monthly update of the underlying NOAA CO-OPS model.** 

The underlying High Tide Flooding Outlook model used to calculate daily likelihoods estimates is rerun monthly by NOAA CO-OPS to incorporate the prior month's oceanographic and meteorologic conditions that influence sea levels. This can increase estimates of likelihoods by 10-15% for certain events, particularly in seasons of high weather variability. The noaa_htf_calendar script outputs only three months of events from the run date to ensure the calendar reflects the most accurate data from the monthly model update. Please see the NOAA CO-OPS methodology for High Tide Flooding Outlooks for more technical information: Kavanaugh, K., Keeney, A., Callahan, J. A., & Sweet, W. (2023). Notice of Methodology Update: NOAA High Tide Flooding Outlooks. https://repository.library.noaa.gov/view/noaa/70863. 

Rerunning the script will automatically overwrite the prior csv and ics files in the same directory with updated information for existing events and add any new events. Due to ics file behavior, any events omitted from one month to the next (e.g. 10% likelihood in October downgraded to 0% likelihood in November) will remain in the calendar; however, this type of omission is rarer than new events added.  

A monthly "reminder" event is automatically included in the calendar to encourage users to rerun the script and upload the overwrite file to the existing calendar.  

### Selecting a Flood Threshold

Most NOAA tide stations have an NWS minor threshold, an NOS minor threshold, or both.  

> **NOAA recommends selecting the NWS minor (`nws_minor`) threshold if it is available for your area.** The NWS minor threshold was developed by regional Weather Forecast Offices (WFO) with local emergency management for real-time coastal flood monitoring, advisories, watches, and warnings using local geography, coastal infrastructure, and observed impacts.

For stations that do not have an nws_minor threshold, NOAA recommends using the NOS minor (`nos_minor`) threshold, which was derived statistically using a correlation between the NWS minor flood thresholds and the mean difference between high and low tide at that location. In some instances the NOS minor flood threshold may be lower or higher than the NWS minor flood threshold. 

The following `threshold_type` options are available:
- **Numerical threshold (e.g. `1.0`, `1.5`, `2.0`, etc.)**: All stations in the region exceeding this threshold above MHHW will be returned. 
- **Named threshold**: 
    - **`nws_minor` threshold:** 
All stations in the region with an nws_minor threshold will be returned. Stations without an nws_minor threshold will be omitted, even if they have another threshold. A warning message will return the counts of available thresholds for the region. 
    - **`nos_minor` threshold:** 
All stations in the region with an nos_minor threshold will be returned. Stations without an nos_minor threshold will be omitted, even if they have another threshold. A warning message will return the counts of available thresholds for the region. 
    - **`any_minor` threshold:** 
This threshold returns nws_minor data where present and returns nos_minor otherwise for all stations in a region. Use this to return the widest range of data in your region and/or if you are not familiar with your target stations or the available thresholds. A warning message will return the counts of available thresholds for the region.


### Notes on Methodology
Likelihood of high tide flooding is based on a probabilistic statistical model derived from past tide predictions, sea level rise trends, and seasonal changes in coastal sea level. Percentages represent the daily likelihood that a higher than normal high tide may exceed established flood thresholds. During these periods, high tide flooding may occur in flood-prone areas. The model does not account for real-time weather conditions. In the event of severe weather, coastal flooding may still occur outside of dates identified in this tool. For more information on this product, please visit [here](https://tidesandcurrents.noaa.gov/high-tide-flooding/monthly-outlook.html). 

Flood likelihood percentages are rounded to the nearest multiple of 5 based on the precision of the model. For example: 4% rounds to 0%, 14% rounds to 15%, and 32% rounds to 30%

Please see the [NOAA CO-OPS methodology for High Tide Flooding Outlooks](https://repository.library.noaa.gov/view/noaa/70863) for more information.

---

## Installation
```bash
git clone https://github.com/ocm-inundation/hightideflooding_calendar.git
cd hightideflooding_calendar
conda env create -f environment.yml
conda activate htf_cal
```

---

## Usage
There are two ways to run the code. Keep the ics and csv files in your save directory, as these will be overwritten during each monthly rerun. 
1. Open the Jupyter Notebook `noaa_htf_calendar.ipynb` by entering `jupyter notebook` on the command line, enter your inputs at the top, and click Play
2. Run the code directly from the command line by using the command line arguments. For example:
```bash
# Pre-defined bounding box call by region_name: 
python noaa_htf_calendar.py --save_dir . --region CA --threshold_type nos_minor --min_likelihood 10 --verbose --cal_language en

# Custom bounding box: 
python noaa_htf_calendar.py --save_dir . --save_name Chesapeake --region 36 39 -77 -75 --threshold_type nos_minor --min_likelihood 10 --verbose --cal_language en
```
Use `python noaa_htf_calendar.py --help` to see more info and options for each of the arguments.

Note: Pre-defined state boundary boxes are general and might include very closely positioned tide gauges on hydrology features shared between neighboring states. For example, due to the Columbia River constituting the border between WA and OR, calling 'OR' includes two nearby WA tide gauges situated along the Columbia River.     

---

## Uploading the ics file to your calendar
### Initial upload
**Google Calendar**
1. In the Main menu, navigate to "Other Calendars" > "Create New Calendar".
2. Name the new calendar (i.e. HTF: WestCoast, 10%, nos_minor). Press "Create Calendar". When the new calendar is created, it will appear on your "Settings for my calendars" list and display a success banner.
3. Under "General settings" > "Import & Export". Select the ics file in your script save directory. Be sure to select your newly created HTF calendar, **not your personal calendar**, as the destination calendar from the "Add to calendar" selection dropdown.
4. Click Import.

**Outlook Calendar**
1. In the main navigation pane, select "Add Calendar" > "Create blank calendar".  
2. Name the new calendar (i.e. HTF: WestCoast, 10%, nos_minor). Press "Save". When the new calendar is created, it will appear on your "My Calendars" list and display a success banner.
3. In the "Add Calendar" module, select "Upload from file" > "Browse".
4. Select the ics file in your script save directory. Be sure to select your newly created HTF calendar, **not your personal calendar**, as the destination calendar from the "Add to calendar" selection dropdown. Press "Add to calendar". 
### Monthly Update
Users must rerun the script monthly and reupload the updated ics file to their calendars to ensure events reflect the most recent monthly update of the model run for the next two months. 
Rerunning the script will automatically overwrite the prior csv and ics files in the same directory with updated information for existing events and new events added. Any events omitted from one month to the next (e.g. 10% likelihood in October downgraded to 0% likelihood in November) will remain in the calendar; however, this type of omission is rarer than new events added.  

1. Rerun the script:
    1. Ensure the prior csv and ics file are in your save directory for file overwrite access.  
    2. Run the code using the Jupyter Notebook or the command line.
    3. The modified timestamp in your file explorer should reflect your updated file.
2. Reupload the updated ics file to the existing HTF calendar:<br>
    
    **Google Calendar**
    1. Under "General settings" > "Import & Export". Select the ics file in your script save directory. Be sure to select the existing HTF calendar, **not your personal calendar**, as the destination calendar from the "Add to calendar" selection dropdown.
    2. Click Import.<br>

    **Outlook Calendar**
    1. In the "Add Calendar" module, select "Upload from file" > "Browse".
    2. Select the ics file in your script save directory. Be sure to select the existing HTF calendar, **not your personal calendar**, as the destination calendar from the "Add to calendar" selection dropdown. Press "Add to calendar". 

---

## Example Output
```
Model run date: 2026-10-15

Model runs are completed monthly, be sure to update this calendar with the most recent model run for up-to-date results.

Station: La Jolla, CA

Threshold type: nos_minor
Threshold (ft above MHHW): 1.85
Distance to Threshold (ft): 0.06

NOAA CO-OPS Predicted Tides:
 - High tides (local, MHHW): 08:23 (1.77 ft); 22:23 (-1.518 ft)
 - Low tides (local, MHHW): 02:01 (-3.337 ft); 15:47 (-7.206 ft)
Tide Chart: https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id=9410230&units=standard&bdate=20261224&edate=20261224&timezone=LST/LDT&clock=12hour&datum=MHHW&interval=hilo&action=dailychart

Check for real-time flood warnings from NOAA CO-OPS Coastal Inundation Dashboard: https://tidesandcurrents.noaa.gov/inundationdb/index.html?id=9410230

Observe real-time and past NOAA CO-OPS Water Levels: https://tidesandcurrents.noaa.gov/waterlevels.html?id=9410230&units=standard&bdate=20261224&edate=20261224&timezone=GMT&datum=MHHW&interval=6&action=

See live webcam imagery from the WebCOOS network: https://webcoos.org/

Check the weather forecast: https://www.weather.gov/
```

---

## NOAA Open Source Disclaimer
> This repository is a scientific product and is not official communication of the National Oceanic and Atmospheric Administration, or the United States Department of Commerce. All NOAA GitHub project code is provided on an 'as is' basis and the user assumes responsibility for its use. Any claims against the Department of Commerce or Department of Commerce bureaus stemming from the use of this GitHub project will be governed by all applicable Federal law. Any reference to specific commercial products, processes, or services by service mark, trademark, manufacturer, or otherwise, does not constitute or imply their endorsement, recommendation or favoring by the Department of Commerce. The Department of Commerce seal and logo, or the seal and logo of a DOC bureau, shall not be used in any manner to imply endorsement of any commercial product or activity by DOC or the United States Government.

---

## License

>Software code created by U.S. Government employees is not subject to copyright in the United States (17 U.S.C. §105). The United States/Department of Commerce reserves all rights to seek and obtain copyright protection in countries other than the United States for Software authored in its entirety by the Department of Commerce. To this end, the Department of Commerce hereby grants to Recipient a royalty-free, nonexclusive license to use, copy, and create derivative works of the Software outside of the United States.

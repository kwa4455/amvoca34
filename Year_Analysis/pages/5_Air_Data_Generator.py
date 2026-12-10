import streamlit as st
import pandas as pd
import numpy as np

from datetime import datetime, date, time
from zoneinfo import ZoneInfo
from io import BytesIO
import zipfile

MIN_DATE = date(2000, 1, 1)
MAX_DATE = date(2035, 12, 31)
PREVIEW_ROWS = 5000

# ============================================================
# PAGE SETUP
# ============================================================
st.set_page_config(page_title="Ghana Air Quality Data Generator",
                   page_icon="🌍", layout="wide")

st.markdown("""
<style>
.main-title {font-size: 32px; font-weight: 700; margin-bottom: 5px;}
.subtitle {font-size: 17px; color: #555; margin-bottom: 25px;}
.section-title {font-size: 22px; font-weight: 600; margin: 20px 0 10px;}
</style>
""", unsafe_allow_html=True)


def section(title):
    st.markdown(f'<div class="section-title">{title}</div>',
                unsafe_allow_html=True)


st.markdown('<div class="main-title">🌍 Ghana Air Quality Automatic Data Generator</div>',
            unsafe_allow_html=True)
st.markdown('<div class="subtitle">Generate hourly synthetic air-quality data and '
            'download hourly, daily or monthly datasets.</div>',
            unsafe_allow_html=True)

# ============================================================
# GHANA REGIONS AND CITIES
# ============================================================
ghana_regions = {
    "Greater Accra": ["Accra", "Tema", "Kasoa", "Madina", "Adenta", "Teshie",
                      "Nungua", "Dansoman", "Kaneshie", "Lapaz", "Achimota"],
    "Ashanti": ["Kumasi", "Obuasi", "Ejisu", "Konongo", "Mampong"],
    "Western": ["Takoradi", "Sekondi", "Tarkwa", "Axim", "Prestea"],
    "Western North": ["Sefwi Wiawso", "Bibiani", "Enchi"],
    "Central": ["Cape Coast", "Kasoa", "Winneba", "Elmina", "Mankessim"],
    "Eastern": ["Koforidua", "Nkawkaw", "Suhum", "Nsawam", "Akropong"],
    "Volta": ["Ho", "Hohoe", "Keta", "Aflao", "Kpando"],
    "Oti": ["Dambai", "Jasikan", "Nkwanta"],
    "Northern": ["Tamale", "Yendi", "Savelugu", "Bimbilla"],
    "Savannah": ["Damongo", "Bole", "Salaga"],
    "North East": ["Nalerigu", "Walewale", "Gambaga"],
    "Upper East": ["Bolgatanga", "Navrongo", "Bawku"],
    "Upper West": ["Wa", "Lawra", "Tumu"],
    "Bono": ["Sunyani", "Berekum", "Dormaa Ahenkro"],
    "Bono East": ["Techiman", "Kintampo", "Atebubu"],
    "Ahafo": ["Goaso", "Bechem", "Duayaw Nkwanta"],
    "Brong Ahafo": ["Sunyani", "Techiman", "Berekum"],
}

NORTHERN_REGIONS = ["Northern", "Savannah", "North East",
                    "Upper East", "Upper West"]

DEFAULT_SEASONS = {
    "Harmattan": {"pm1": (5.0, 80.0), "pm25": (10.0, 120.0), "pm10": (20.0, 250.0),
                  "temp": (22.0, 35.0), "humidity": (25.0, 70.0)},
    "Wet Season": {"pm1": (1.0, 40.0), "pm25": (3.0, 60.0), "pm10": (5.0, 120.0),
                   "temp": (23.0, 32.0), "humidity": (60.0, 98.0)},
    "Dry Season": {"pm1": (3.0, 60.0), "pm25": (5.0, 90.0), "pm10": (10.0, 180.0),
                   "temp": (24.0, 36.0), "humidity": (35.0, 80.0)},
}

# ============================================================
# SIDEBAR
# ============================================================
sb = st.sidebar
sb.header("⚙️ Generator Settings")

sb.markdown("### 📍 Location Information")
region = sb.selectbox("Region", list(ghana_regions))
city = sb.selectbox("City", ghana_regions[region])
location_id = sb.text_input("Location ID", value="001")
location_name = sb.text_input("Location Name", value=city)
location_type = sb.selectbox("Location Type", [
    "Urban", "Industrial", "Residential", "Commercial", "Traffic",
    "Background", "Rural", "Market", "Other"])
if location_type == "Other":
    location_type = sb.text_input("Enter Location Type")

sb.markdown("### 🏢 Provider Information")
provider_name = sb.text_input("Provider Name", value="Clarity")

sb.markdown("### 📡 Sensor Information")
sensor_type = sb.selectbox("Sensor Type", [
    "Low-Cost Sensor", "Reference Grade Monitor", "Gravimetric Sampler",
    "Optical Particle Counter", "Air Quality Monitor", "Other"])
if sensor_type == "Other":
    sensor_type = sb.text_input("Enter Sensor Type")
sensor_id = sb.text_input("Sensor ID",
                          value=f"{region[:3].upper()}_{city[:3].upper()}_001")

sb.markdown("### 🌐 Coordinates")
latitude = sb.number_input("Latitude", min_value=-90.0, max_value=90.0,
                           value=5.603700, step=0.000001, format="%.6f")
longitude = sb.number_input("Longitude", min_value=-180.0, max_value=180.0,
                            value=-0.187000, step=0.000001, format="%.6f")

sb.markdown("### 📅 Date Range")
start_date = sb.date_input("Start Date", value=date(2026, 1, 1),
                           min_value=MIN_DATE, max_value=MAX_DATE)
end_date = sb.date_input("End Date", value=date(2026, 1, 7),
                         min_value=MIN_DATE, max_value=MAX_DATE)

sb.markdown("### 🕐 Time Zone")
timezone_name = sb.selectbox("Local Time Zone", ["Africa/Accra", "UTC"])

sb.markdown("### 🏢 Place Opening Hours")
place_open_option = sb.selectbox("Opening Schedule", ["24/7", "Custom Hours"])
opening_time, closing_time = time(0, 0), time(23, 59)
if place_open_option == "Custom Hours":
    opening_time = sb.time_input("Opening Time", value=time(6, 0))
    closing_time = sb.time_input("Closing Time", value=time(18, 0))

sb.markdown("### 🌦️ Season")
season_mode = sb.selectbox("Season Mode", [
    "Automatic based on month", "Harmattan", "Wet Season",
    "Dry Season", "Custom Season"])
custom_season_name = "Custom Season"
if season_mode == "Custom Season":
    custom_season_name = sb.text_input("Custom Season Name", value="Custom Season")

sb.markdown("### 🧪 Seasonal PM Ranges")
sb.caption("Set separate PM ranges for each Ghanaian season. The generator "
           "applies the appropriate range to each date.")

PM_LABELS = {"pm1": "PM1", "pm25": "PM2.5", "pm10": "PM10"}
pm_ranges = {}
for season_name, icon, prefix in [("Harmattan", "🌫️", "harmattan"),
                                  ("Wet Season", "🌧️", "wet"),
                                  ("Dry Season", "☀️", "dry")]:
    with sb.expander(f"{icon} {season_name} PM Ranges",
                     expanded=season_name == "Harmattan"):
        pm_ranges[season_name] = {}
        for pm, label in PM_LABELS.items():
            low, high = DEFAULT_SEASONS[season_name][pm]
            pm_ranges[season_name][pm] = (
                st.number_input(f"{label} Minimum", min_value=0.0, value=low,
                                step=0.1, key=f"{prefix}_{pm}_min"),
                st.number_input(f"{label} Maximum", min_value=0.0, value=high,
                                step=0.1, key=f"{prefix}_{pm}_max"),
            )

default = DEFAULT_SEASONS.get(season_mode, DEFAULT_SEASONS["Wet Season"])

sb.markdown("### 🌡️ Meteorological Variables")
temperature_min = sb.number_input("Temperature Minimum (°C)",
                                  value=default["temp"][0], step=0.1)
temperature_max = sb.number_input("Temperature Maximum (°C)",
                                  value=default["temp"][1], step=0.1)
humidity_min = sb.number_input("Humidity Minimum (%)", min_value=0.0, max_value=100.0,
                               value=default["humidity"][0], step=0.1)
humidity_max = sb.number_input("Humidity Maximum (%)", min_value=0.0, max_value=100.0,
                               value=default["humidity"][1], step=0.1)

sb.markdown("### 🎲 Randomization")
random_seed = sb.number_input("Random Seed", min_value=1, value=12345, step=1)


# ============================================================
# DATA FUNCTIONS
# ============================================================
def determine_season(month):
    if season_mode == "Custom Season":
        return custom_season_name
    if season_mode != "Automatic based on month":
        return season_mode

    if region in NORTHERN_REGIONS:
        if month in [12, 1, 2, 3]:
            return "Harmattan"
        return "Dry Season" if month == 11 else "Wet Season"

    if month in [12, 1, 2]:
        return "Harmattan"
    return "Dry Season" if month == 8 else "Wet Season"


def draw(rng, low, high):
    """Random value between low and high; returns high if low exceeds it."""
    return rng.uniform(low, high) if low <= high else high


def generate_data():
    rng = np.random.default_rng(int(random_seed))
    tz = ZoneInfo(timezone_name)
    utc = ZoneInfo("UTC")
    timestamps = pd.date_range(
        start=datetime.combine(start_date, time(0, 0)),
        end=datetime.combine(end_date, time(23, 0)),
        freq="h")
    records = []

    for ts in timestamps:
        season = determine_season(ts.month)
        # A custom season uses the Wet Season PM ranges
        ranges = pm_ranges.get(season, pm_ranges["Wet Season"])

        current_time = time(ts.hour, 0)
        if place_open_option == "24/7":
            is_open = True
        elif opening_time <= closing_time:
            is_open = opening_time <= current_time <= closing_time
        else:  # open past midnight
            is_open = current_time >= opening_time or current_time <= closing_time

        local_dt = datetime(ts.year, ts.month, ts.day, ts.hour, tzinfo=tz)

        # Keep PM1 <= PM2.5 <= PM10
        pm1 = rng.uniform(*ranges["pm1"])
        pm25 = draw(rng, max(ranges["pm25"][0], pm1), ranges["pm25"][1])
        pm10 = draw(rng, max(ranges["pm10"][0], pm25), ranges["pm10"][1])
        temperature = rng.uniform(temperature_min, temperature_max)
        humidity = rng.uniform(humidity_min, humidity_max)

        records.append({
            "Data Type": "Synthetic",
            "Location ID": location_id,
            "Location Name": location_name,
            "Region": region,
            "City": city,
            "Location Type": location_type,
            "Provider Name": provider_name,
            "Sensor ID": sensor_id,
            "Sensor Type": sensor_type,
            "Place Open": "Yes" if is_open else "No",
            "Local Date/Time": local_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "UTC Date/Time": local_dt.astimezone(utc).strftime("%Y-%m-%d %H:%M:%S"),
            "PM2.5": round(pm25, 2),
            "Temperature (C)": round(temperature, 2),
            "Humidity (%)": round(humidity, 2),
            "PM1": round(pm1, 2),
            "PM10": round(pm10, 2),
            "latitude": round(latitude, 6),
            "longitude": round(longitude, 6),
            "Season": season,
        })

    return pd.DataFrame(records)


VALUE_COLUMNS = ["PM1", "PM2.5", "PM10", "Temperature (C)", "Humidity (%)"]
ID_COLUMNS = ["Data Type", "Location ID", "Location Name", "Region", "City",
              "Location Type", "Provider Name", "Sensor ID", "Sensor Type"]
END_COLUMNS = ["Season", "latitude", "longitude"]


def calculate_average(df, period):
    data = df.copy()
    stamps = pd.to_datetime(data["Local Date/Time"])
    if period == "daily":
        data["Date"] = stamps.dt.strftime("%Y-%m-%d")
        time_columns = ["Date"]
    else:
        data["Year"] = stamps.dt.year
        data["Month"] = stamps.dt.month
        data["Month Name"] = stamps.dt.strftime("%B")
        time_columns = ["Year", "Month", "Month Name"]

    groups = ID_COLUMNS + time_columns + END_COLUMNS
    return data.groupby(groups, as_index=False)[VALUE_COLUMNS].mean().round(2)


@st.cache_data(max_entries=6)
def to_csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8")


@st.cache_data(max_entries=6)
def to_zip_bytes(files):
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        for name, df in files.items():
            z.writestr(name, to_csv_bytes(df))
    return buffer.getvalue()


# ============================================================
# VALIDATION
# ============================================================
errors = []

for label, value in [("Location ID", location_id), ("Location Name", location_name),
                     ("Provider Name", provider_name), ("Sensor ID", sensor_id),
                     ("Sensor Type", sensor_type)]:
    if not str(value).strip():
        errors.append(f"{label} cannot be empty.")

if end_date < start_date:
    errors.append("End Date must be greater than or equal to Start Date.")

for season_name, ranges in pm_ranges.items():
    for pm, (low, high) in ranges.items():
        if high < low:
            errors.append(f"{season_name}: {PM_LABELS[pm]} maximum must be "
                          "greater than or equal to minimum.")
    if ranges["pm1"][1] > ranges["pm25"][1]:
        errors.append(f"{season_name}: PM1 maximum should not exceed PM2.5 maximum.")
    if ranges["pm25"][1] > ranges["pm10"][1]:
        errors.append(f"{season_name}: PM2.5 maximum should not exceed PM10 maximum.")

if temperature_max < temperature_min:
    errors.append("Temperature maximum must be greater than minimum.")
if humidity_max < humidity_min:
    errors.append("Humidity maximum must be greater than minimum.")

# ============================================================
# GENERATE
# ============================================================
section("🚀 Generate Dataset")

if errors:
    for error in errors:
        st.error(error)
elif st.button("🚀 Generate Hourly Data", type="primary", use_container_width=True):
    with st.spinner("Generating hourly air-quality data..."):
        hourly_df = generate_data()
        st.session_state["hourly_data"] = hourly_df
        st.session_state["daily_data"] = calculate_average(hourly_df, "daily")
        st.session_state["monthly_data"] = calculate_average(hourly_df, "monthly")
    st.success(f"Successfully generated {len(hourly_df):,} hourly records.")

if "hourly_data" in st.session_state:
    hourly_df = st.session_state["hourly_data"]
    daily_df = st.session_state["daily_data"]
    monthly_df = st.session_state["monthly_data"]

    # Describe the generated data, even if the sidebar has changed since
    first = hourly_df.iloc[0]
    period = f"{daily_df['Date'].min()}_{daily_df['Date'].max()}"
    safe = lambda text: str(text).replace(" ", "_").replace("/", "_")
    prefix = f"{safe(first['Location ID'])}_{safe(first['City'])}_{safe(first['Provider Name'])}"

    # ---------------- Summary metrics ----------------
    section("📊 Dataset Summary")
    metrics = [("Hourly Records", f"{len(hourly_df):,}"),
               ("Daily Records", f"{len(daily_df):,}"),
               ("Monthly Records", f"{len(monthly_df):,}"),
               ("Region", first["Region"]),
               ("City", first["City"]),
               ("Provider", first["Provider Name"])]
    for column, (label, value) in zip(st.columns(6), metrics):
        column.metric(label, value)

    # ---------------- Tabs ----------------
    tab1, tab2, tab3, tab4 = st.tabs(
        ["🕐 Hourly Data", "📅 Daily Average", "📆 Monthly Average", "📊 Summary"])

    with tab1:
        st.subheader("Hourly Generated Data")
        if len(hourly_df) > PREVIEW_ROWS:
            st.caption(f"Preview of the first {PREVIEW_ROWS:,} rows. "
                       "Downloads contain every row.")
        st.dataframe(hourly_df.head(PREVIEW_ROWS), use_container_width=True, height=550)
    with tab2:
        st.subheader("Daily Average Data")
        st.dataframe(daily_df, use_container_width=True, height=550)
    with tab3:
        st.subheader("Monthly Average Data")
        st.dataframe(monthly_df, use_container_width=True, height=550)
    with tab4:
        st.subheader("Pollutant Summary Statistics")
        st.dataframe(hourly_df[VALUE_COLUMNS].describe().T.round(2),
                     use_container_width=True)
        st.subheader("Season Summary")
        summary = (hourly_df["Season"].value_counts()
                   .rename_axis("Season").reset_index(name="Records"))
        summary["Percentage"] = (summary["Records"] / len(hourly_df) * 100).round(2)
        st.dataframe(summary, use_container_width=True, hide_index=True)

    # ---------------- Downloads ----------------
    section("📥 Download Hourly and Daily Data")
    b1, b2, b3 = st.columns(3)
    b1.download_button("🕐 Hourly CSV", to_csv_bytes(hourly_df),
                       f"{prefix}_hourly_{period}.csv", "text/csv",
                       use_container_width=True)
    b2.download_button("📅 Daily CSV", to_csv_bytes(daily_df),
                       f"{prefix}_daily_{period}.csv", "text/csv",
                       use_container_width=True)
    b3.download_button("📦 Hourly + Daily ZIP",
                       to_zip_bytes({"hourly_data.csv": hourly_df,
                                     "daily_average.csv": daily_df}),
                       f"{prefix}_hourly_daily_{period}.zip", "application/zip",
                       use_container_width=True)

    section("📆 Monthly and All Datasets")
    m1, m2 = st.columns(2)
    m1.download_button("📄 Monthly CSV", to_csv_bytes(monthly_df),
                       f"{prefix}_monthly_{period}.csv", "text/csv",
                       use_container_width=True)
    m2.download_button("📦 Hourly + Daily + Monthly ZIP",
                       to_zip_bytes({"hourly_data.csv": hourly_df,
                                     "daily_average.csv": daily_df,
                                     "monthly_average.csv": monthly_df}),
                       f"{prefix}_all_{period}.zip", "application/zip",
                       use_container_width=True)

    # ---------------- Data quality ----------------
    section("🔍 Data Quality Check")
    valid = ((hourly_df["PM1"] <= hourly_df["PM2.5"])
             & (hourly_df["PM2.5"] <= hourly_df["PM10"]))
    valid_count, total_count = int(valid.sum()), len(hourly_df)
    q1, q2, q3 = st.columns(3)
    q1.metric("Valid PM Records", f"{valid_count:,}")
    q2.metric("Total Records", f"{total_count:,}")
    q3.metric("Valid PM (%)", f"{valid_count / total_count * 100:.1f}%")
    if valid_count == total_count:
        st.success("✓ All records satisfy PM1 ≤ PM2.5 ≤ PM10.")
    else:
        st.warning("Some records do not satisfy PM1 ≤ PM2.5 ≤ PM10.")

    # ---------------- Configuration ----------------
    with st.expander("📋 Generator Configuration (current sidebar settings)"):
        config = {
            "Location ID": location_id, "Location Name": location_name,
            "Region": region, "City": city, "Location Type": location_type,
            "Provider Name": provider_name, "Sensor ID": sensor_id,
            "Sensor Type": sensor_type, "Latitude": f"{latitude:.6f}",
            "Longitude": f"{longitude:.6f}", "Start Date": start_date,
            "End Date": end_date, "Season Mode": season_mode,
            "Time Zone": timezone_name, "Opening Schedule": place_open_option,
        }
        for season_name, ranges in pm_ranges.items():
            for pm, (low, high) in ranges.items():
                config[f"{season_name} {PM_LABELS[pm]} Range"] = f"{low} - {high}"
        config["Temperature Range"] = f"{temperature_min} - {temperature_max} °C"
        config["Humidity Range"] = f"{humidity_min} - {humidity_max} %"
        st.dataframe(pd.DataFrame({"Parameter": list(config),
                                   "Value": [str(v) for v in config.values()]}),
                     use_container_width=True, hide_index=True)

# ============================================================
# FOOTER
# ============================================================
st.markdown("---")
st.caption("Ghana Air Quality Automatic Data Generator | "
           "Hourly, Daily and Monthly Synthetic Data")

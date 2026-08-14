import streamlit as st
import folium
from streamlit_folium import st_folium
import numpy as np
import xml.etree.ElementTree as ET
import os
import datetime
import requests
from math import radians, sin, cos, sqrt, atan2

# -----------------------------------------------------------------------------
# 1. CONFIGURATION & CONFIG CONSTANTS
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Fundraiser for Gaza",
    page_icon="🚴",
    layout="wide"
)

st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(circle at top, #172131 0%, #111827 50%, #0c1320 100%);
        color: #e5eef8;
    }

    [data-testid="stHeader"] {
        background: rgba(11, 18, 32, 0.86);
        backdrop-filter: blur(10px);
    }

    .block-container {
        padding-top: 1.25rem;
        padding-bottom: 5rem;
        max-width: 1280px;
    }

    @media (max-width: 768px) {
        .block-container {
            padding-bottom: 6rem;
        }
    }

    h1, h2, h3, h4 {
        letter-spacing: -0.02em;
        color: #f3f7fb;
    }

    div[data-testid="stMetric"] {
        background: rgba(15, 23, 42, 0.88);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 18px;
        padding: 0.9rem 1rem;
        box-shadow: 0 14px 34px rgba(0, 0, 0, 0.20);
        color: #f8fbff;
    }

    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-weight: 700;
        letter-spacing: -0.04em;
        text-shadow: 0 1px 0 rgba(0,0,0,0.2);
    }

    div[data-testid="stMetric"] [data-testid="stMetricLabel"] {
        color: #dfeaf8 !important;
        font-weight: 600;
    }

    div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
        color: #dbeafe !important;
        opacity: 1;
    }

    iframe {
        border-radius: 20px;
        border: 1px solid rgba(148, 163, 184, 0.18);
        box-shadow: 0 22px 50px rgba(0, 0, 0, 0.36);
        overflow: hidden;
    }

    .stMarkdown, .stMarkdown p, .stMarkdown li {
        color: #d7e2f0;
    }

    .hero-panel {
        background: rgba(15, 23, 42, 0.72);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 22px;
        padding: 1.1rem 1.25rem;
        box-shadow: 0 20px 42px rgba(0, 0, 0, 0.22);
        margin: 0.5rem 0 1rem;
    }

    .hero-panel p {
        margin-bottom: 0;
        color: #d7e2f0;
    }

    .section-label {
        color: #93c5fd;
        text-transform: uppercase;
        letter-spacing: 0.14em;
        font-size: 0.72rem;
        margin-bottom: 0.35rem;
    }

    .page-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.9rem 1.25rem;
        flex-wrap: wrap;
        margin: 0.2rem 0 1rem;
    }

    .page-header h1 {
        margin: 0;
    }

    .cta-row {
        display: flex;
        gap: 0.7rem;
        flex-wrap: wrap;
        margin-left: auto;
    }

    .cta-button {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 0.62rem 1rem;
        border-radius: 999px;
        font-weight: 600;
        text-decoration: none;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        white-space: nowrap;
    }

    .cta-button:hover {
        transform: translateY(-1px);
        box-shadow: 0 10px 20px rgba(0, 0, 0, 0.16);
    }

    .cta-button.primary {
        background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
        color: white;
    }

    .cta-button.secondary {
        background: #fc4c02;
        color: white;
    }

    .bottom-action {
        display: flex;
        justify-content: flex-end;
        margin-top: 0.9rem;
        padding-bottom: 0.25rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

TOTAL_GOAL_KM = 3392
START_DATE = datetime.date(2026, 7, 10)  # Campaign launch date
DEADLINE_DATE = datetime.date(2026, 10, 7)  # Campaign deadline
KML_FILE = "route.kml"


def get_config_value(key):
    """Reads a config value from Streamlit secrets first, then environment variables."""
    try:
        value = st.secrets[key]
        return str(value).strip() if value is not None else None
    except Exception:
        value = os.getenv(key)
        return value.strip() if value else None


def haversine(lon1, lat1, lon2, lat2):
    """Calculates the great-circle distance between two points in kilometers"""
    R = 6371.0
    dlon = radians(lon2 - lon1)
    dlat = radians(lat2 - lat1)
    a = sin(dlat / 2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2)**2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c

@st.cache_data
def load_exact_kml_route(filepath):
    """Parses native KML coordinate strings and computes cumulative distance metrics"""
    if not os.path.exists(filepath):
        return None, None, 3300.0  # Fallback target distance if file isn't uploaded yet
        
    tree = ET.parse(filepath)
    root = tree.getroot()
    
    raw_points = []
    
    # KML files package coordinates as a giant space-separated string block
    for elem in root.iter():
        if elem.tag.endswith('coordinates'):
            if elem.text:
                # Split the text block by whitespace to isolate each coordinate chunk
                coord_chunks = elem.text.strip().split()
                for chunk in coord_chunks:
                    # KML formatting standard: longitude,latitude,altitude
                    parts = chunk.split(',')
                    if len(parts) >= 2:
                        try:
                            lon = float(parts[0])
                            lat = float(parts[1])
                            # Folium requires [latitude, longitude] structure orientation
                            raw_points.append([lat, lon])
                        except ValueError:
                            continue
                break # Stop processing once the main track vector block is collected
                
    if not raw_points:
        return None, None, 3300.0

    formatted_coords = [raw_points[0]]
    cumulative_distances = [0.0]
    total_dist = 0.0
    
    # Trace through coordinates array to measure true road distance footprint
    for i in range(1, len(raw_points)):
        p1 = raw_points[i-1]
        p2 = raw_points[i]
        
        # Calculate precise segment gap: haversine(lon1, lat1, lon2, lat2)
        segment_kmeters = haversine(p1[1], p1[0], p2[1], p2[0])
        total_dist += segment_kmeters
        
        cumulative_distances.append(total_dist)
        formatted_coords.append(p2)
        
    return formatted_coords, cumulative_distances, round(total_dist, 1)

# Load the lightweight track metrics
ROUTE_COORDS, DISTANCE_ARRAY, TOTAL_GOAL_KM = load_exact_kml_route(KML_FILE)





# -----------------------------------------------------------------------------
# 2. HELPER FUNCTIONS
# -----------------------------------------------------------------------------
def get_current_coordinates(current_km):
    """
    Interpolates your exact current coordinates along the KML route
    based on your accumulated odometer.
    """
    if ROUTE_COORDS and DISTANCE_ARRAY:
        if current_km <= 0:
            return ROUTE_COORDS[0], "Start of the KML route"
        if current_km >= TOTAL_GOAL_KM:
            return ROUTE_COORDS[-1], "Destination of the KML route"

        for i in range(1, len(DISTANCE_ARRAY)):
            start_distance = DISTANCE_ARRAY[i - 1]
            end_distance = DISTANCE_ARRAY[i]
            if start_distance <= current_km <= end_distance:
                segment_dist = end_distance - start_distance
                progress_in_segment = current_km - start_distance
                fraction = progress_in_segment / segment_dist if segment_dist else 0

                start_coord = ROUTE_COORDS[i - 1]
                end_coord = ROUTE_COORDS[i]
                lat = start_coord[0] + (end_coord[0] - start_coord[0]) * fraction
                lon = start_coord[1] + (end_coord[1] - start_coord[1]) * fraction

                current_location_name = f"Along the KML route near segment {i}"
                return [lat, lon], current_location_name

        return ROUTE_COORDS[-1], "Destination of the KML route"

    return [46.0, 22.0], "Route file not loaded"


@st.cache_data(ttl=900)
def fetch_strava_distance():
    """Fetches the total ride distance from Strava activities since the campaign start date."""
    client_id = get_config_value("STRAVA_CLIENT_ID")
    client_secret = get_config_value("STRAVA_CLIENT_SECRET")
    refresh_token = get_config_value("STRAVA_REFRESH_TOKEN")

    if not client_id or not client_secret or not refresh_token:
        return 0.0

    token_url = "https://www.strava.com/oauth/token"
    token_payload = {
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }

    token_response = requests.post(token_url, data=token_payload, timeout=15)
    token_response.raise_for_status()
    token_data = token_response.json()
    access_token = token_data.get("access_token")
    if not access_token:
        return 0.0

    start_timestamp = int(
        datetime.datetime(
            START_DATE.year,
            START_DATE.month,
            START_DATE.day,
            tzinfo=datetime.timezone.utc,
        ).timestamp()
    )

    activities_url = "https://www.strava.com/api/v3/athlete/activities"
    headers = {"Authorization": f"Bearer {access_token}"}

    total_meters = 0.0
    page = 1
    while True:
        params = {
            "after": start_timestamp,
            "page": page,
            "per_page": 200,
        }
        response = requests.get(activities_url, headers=headers, params=params, timeout=15)
        response.raise_for_status()
        activities = response.json()

        if not isinstance(activities, list) or not activities:
            break

        for activity in activities:
            if isinstance(activity, dict) and activity.get("type") == "Ride":
                total_meters += float(activity.get("distance", 0.0))

        if len(activities) < 200:
            break

        page += 1

    return round(total_meters / 1000.0, 1)

# -----------------------------------------------------------------------------
# 3. DEPLOYMENT STATUS
# -----------------------------------------------------------------------------

if ROUTE_COORDS is None:
    st.warning(
        f"'{KML_FILE}' was not found, so the map will show a placeholder center until the route file is added."
    )

# Public deployment view: live distance is pulled from Strava when secrets are configured.
strava_configured = all(
    get_config_value(key)
    for key in ("STRAVA_CLIENT_ID", "STRAVA_CLIENT_SECRET", "STRAVA_REFRESH_TOKEN")
)

current_distance = min(fetch_strava_distance(), TOTAL_GOAL_KM)

# Time Tracking Logic
today = datetime.date.today()
days_total = (DEADLINE_DATE - START_DATE).days
days_passed = max(0, min((today - START_DATE).days, days_total))
days_remaining = max(0, (DEADLINE_DATE - today).days)

# -----------------------------------------------------------------------------
# 4. MAIN DASHBOARD DISPLAY
# -----------------------------------------------------------------------------
st.markdown(
    """
    <div class="page-header">
        <h1>Fundraiser for Gaza</h1>
        <div class="cta-row">
            <a class="cta-button primary" href="https://www.givengain.com/project/paul-raising-funds-for-tearfund-ireland-127528" target="_blank" rel="noopener noreferrer">Donate</a>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Metrics Grid Layout
m1, m2, m3, m4 = st.columns(4)
percent_complete = (current_distance / TOTAL_GOAL_KM) * 100

with m1:
    st.metric("Total Distance", f"{TOTAL_GOAL_KM:,} KM")
with m2:
    st.metric("Total Distance Completed", f"{current_distance:,} KM")
with m3:
    st.metric("Progress", f"{percent_complete:.1f} %")
with m4:
    st.metric("Time Remaining", f"{days_remaining} Days", f"Deadline: 7 Oct 2026")

# Get mapping info dynamically based on distance calculations
current_coords, _ = get_current_coordinates(current_distance)

# -----------------------------------------------------------------------------
# 5. FOLIUM MAP GENERATION
# -----------------------------------------------------------------------------
# Initialize Map centered roughly over the Balkans/Eastern Europe
m = folium.Map(
    location=[46.0, 22.0],
    zoom_start=4,
    control_scale=False,
    tiles=None,
    prefer_canvas=True,
)

folium.TileLayer(
    tiles="CartoDB positron",
    name="Clean Canvas",
    control=False,
    opacity=1,
).add_to(m)

# Plot full journey baseline line string
route_line_coords = ROUTE_COORDS or []
if route_line_coords:
    folium.PolyLine(
        route_line_coords,
        color="#475569",
        weight=4,
        opacity=0.55,
        dash_array="6, 10",
        tooltip="Total Intended Campaign Route",
    ).add_to(m)

# Highlight covered path in solid blue
if ROUTE_COORDS and DISTANCE_ARRAY:
    covered_coords = [coord for coord, distance in zip(ROUTE_COORDS, DISTANCE_ARRAY) if distance <= current_distance]
else:
    covered_coords = []

# Append the exact real-time moving pin coordinate to complete the line cleanly
covered_coords.append(current_coords)

if len(covered_coords) > 1:
    folium.PolyLine(
        covered_coords, 
        color="#0f766e", 
        weight=5, 
        opacity=0.88,
        tooltip="Completed Virtual Footprint"
    ).add_to(m)

# Start and finish markers derived from the route file only
if ROUTE_COORDS:
    folium.CircleMarker(
        location=ROUTE_COORDS[0],
        radius=4,
        color="#16a34a",
        fill=True,
        fill_color="#16a34a",
        fill_opacity=0.95,
        weight=2,
        popup="Route Start",
    ).add_to(m)

    folium.CircleMarker(
        location=ROUTE_COORDS[-1],
        radius=4,
        color="#dc2626",
        fill=True,
        fill_color="#dc2626",
        fill_opacity=0.95,
        weight=2,
        popup="Route End",
    ).add_to(m)

# Add custom animated pulse icon or distinguished pinpoint for current active position
folium.Marker(
    location=current_coords,
    popup=f"Current Status: {current_distance} KM reached.",
    tooltip="You are here!",
    icon=folium.Icon(color="green", icon="bicycle", prefix="fa")
).add_to(m)

# Render map within the Streamlit UI window wrapper
st_folium(m, width=1100, height=540, returned_objects=[], use_container_width=True)

st.caption("The distance I have travelled is mapped onto the route from where I live to Gaza's border. To view my activities, visit my Strava page.")
st.markdown(
    """
    <div class="bottom-action">
        <a class="cta-button secondary" href="https://www.strava.com/athletes/47335070" target="_blank" rel="noopener noreferrer">View Strava</a>
    </div>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# 6. MAP DISPLAY ONLY
# -----------------------------------------------------------------------------
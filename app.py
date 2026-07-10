import streamlit as st
import folium
from streamlit_folium import st_folium
import numpy as np
import datetime

# -----------------------------------------------------------------------------
# 1. CONFIGURATION & CONFIG CONSTANTS
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Apen to Syria: Humanitarian Ride Dashboard",
    page_icon="🚴",
    layout="wide"
)

TOTAL_GOAL_KM = 3300
START_DATE = datetime.date(2026, 8, 1)  # Adjust to your actual starting date
TOTAL_WEEKS = 10
END_DATE = START_DATE + datetime.timedelta(weeks=TOTAL_WEEKS)

# Approximate geographical route waypoints to plot the line and track progress
# (City Name, Latitude, Longitude, Cumulative Distance Mark in KM)
WAYPOINTS = [
    ("Apen, Germany", 53.2205, 7.7811, 0),
    ("Prague, Czechia", 50.0755, 14.4378, 650),
    ("Budapest, Hungary", 47.4979, 19.0402, 1180),
    ("Belgrade, Serbia", 44.7866, 20.4489, 1560),
    ("Sofia, Bulgaria", 42.6977, 23.3219, 1950),
    ("Istanbul, Turkey", 41.0082, 28.9784, 2500),
    ("Gaziantep, Turkey (Syrian Border Hub)", 37.0662, 37.3833, 3300)
]

# -----------------------------------------------------------------------------
# 2. HELPER FUNCTIONS
# -----------------------------------------------------------------------------
def get_current_coordinates(current_km):
    """
    Interpolates your exact current coordinates along the route 
    based on your accumulated odometer.
    """
    if current_km <= 0:
        return [WAYPOINTS[0][1], WAYPOINTS[0][2]], WAYPOINTS[0][0]
    if current_km >= TOTAL_GOAL_KM:
        return [WAYPOINTS[-1][1], WAYPOINTS[-1][2]], WAYPOINTS[-1][0]
    
    # Find which segment the current mileage falls into
    for i in range(len(WAYPOINTS) - 1):
        start_wp = WAYPOINTS[i]
        end_wp = WAYPOINTS[i+1]
        
        if start_wp[3] <= current_km <= end_wp[3]:
            # Calculate interpolation fraction
            segment_dist = end_wp[3] - start_wp[3]
            progress_in_segment = current_km - start_wp[3]
            fraction = progress_in_segment / segment_dist
            
            # Linear interpolation between coordinates
            lat = start_wp[1] + (end_wp[1] - start_wp[1]) * fraction
            lon = start_wp[2] + (end_wp[2] - start_wp[2]) * fraction
            
            current_location_name = f"Between {start_wp[0].split(',')[0]} and {end_wp[0].split(',')[0]}"
            return [lat, lon], current_location_name

def fetch_strava_distance():
    """
    Placeholder function for Strava API Integration.
    To make this live: Implement OAuth2 token exchange and fetch sum of 
    'distance' attributes from your activities filtered by date.
    """
    # Example hardcoded value when API is not fully configured
    return 330.0 

# -----------------------------------------------------------------------------
# 3. SIDEBAR / DATA SOURCE SELECTOR
# -----------------------------------------------------------------------------
st.sidebar.header("🚴 Campaign Control Panel")
data_source = st.sidebar.radio(
    "Select Odometer Data Source:",
    ("Manual Entry / Demo Simulation", "Live Strava Integration (Placeholder)")
)

if data_source == "Manual Entry / Demo Simulation":
    current_distance = st.sidebar.slider(
        "Simulate Total Cycled Distance (KM):", 
        min_value=0, 
        max_value=TOTAL_GOAL_KM, 
        value=330,
        step=10
    )
else:
    current_distance = fetch_strava_distance()
    st.sidebar.info("Connected to Strava API framework. Currently pulling data.")

# Time Tracking Logic
today = datetime.date.today()
days_total = (END_DATE - START_DATE).days
days_passed = max(0, min((today - START_DATE).days, days_total))
days_remaining = days_total - days_passed

# -----------------------------------------------------------------------------
# 4. MAIN DASHBOARD DISPLAY
# -----------------------------------------------------------------------------
st.title("🇪🇺 ➔ 🇸🇾 Apen to Syria: Humanitarian Commute")
st.markdown("""
Welcome to my fundraising campaign dashboard! Every week I am cycling a **66 km round-trip commute** from Augustfehn to Wecheloy to raise critical humanitarian relief funds. 
My goal is to match the exact **3,300 km overland gateway route** to the Turkish-Syrian border.
""")

st.write("---")

# Metrics Grid Layout
m1, m2, m3, m4 = st.columns(4)
percent_complete = (current_distance / TOTAL_GOAL_KM) * 100

with m1:
    st.metric("Total Distance Completed", f"{current_distance:,} KM", f"Goal: {TOTAL_GOAL_KM:,} KM")
with m2:
    st.metric("Progress to Border", f"{percent_complete:.1f} %")
with m3:
    st.metric("Campaign Time Elapsed", f"{days_passed} Days", f"{TOTAL_WEEKS} Weeks Total")
with m4:
    st.metric("Time Remaining", f"{days_remaining} Days")

# Visual Progress Bar
st.progress(min(percent_complete / 100.0, 1.0))

# Get mapping info dynamically based on distance calculations
current_coords, current_loc_text = get_current_coordinates(current_distance)

st.subheader(f"📍 Virtual Tracker: You are currently **{current_loc_text}**")

# -----------------------------------------------------------------------------
# 5. FOLIUM MAP GENERATION
# -----------------------------------------------------------------------------
# Initialize Map centered roughly over the Balkans/Eastern Europe
m = folium.Map(location=[46.0, 22.0], zoom_start=4, control_scale=True)

# Plot full journey baseline line string
route_line_coords = [[wp[1], wp[2]] for wp in WAYPOINTS]
folium.PolyLine(
    route_line_coords, 
    color="grey", 
    weight=3, 
    opacity=0.6, 
    dash_array="5, 10",
    tooltip="Total Intended Campaign Route"
).add_to(m)

# Highlight covered path in solid blue
covered_waypoints = [wp for wp in WAYPOINTS if wp[3] <= current_distance]
covered_coords = [[wp[1], wp[2]] for wp in covered_waypoints]
# Append the exact real-time moving pin coordinate to complete the line cleanly
covered_coords.append(current_coords)

if len(covered_coords) > 1:
    folium.PolyLine(
        covered_coords, 
        color="#1f77b4", 
        weight=5, 
        opacity=0.9,
        tooltip="Completed Virtual Footprint"
    ).add_to(m)

# Drop marker points on permanent geographic milestone hubs
for wp in WAYPOINTS:
    if wp[3] == 0:
        icon_color = "green"
        popup_txt = "START: Apen, Germany"
    elif wp[3] == TOTAL_GOAL_KM:
        icon_color = "red"
        popup_txt = "DESTINATION: Syrian Border Hub"
    else:
        icon_color = "blue"
        popup_txt = f"Milestone Node: {wp[0]} ({wp[3]} KM Mark)"
        
    folium.CircleMarker(
        location=[wp[1], wp[2]],
        radius=5,
        color=icon_color,
        fill=True,
        fill_color=icon_color,
        popup=popup_txt
    ).add_to(m)

# Add custom animated pulse icon or distinguished pinpoint for current active position
folium.Marker(
    location=current_coords,
    popup=f"Current Status: {current_distance} KM reached.",
    tooltip="You are here!",
    icon=folium.Icon(color="orange", icon="bicycle", prefix="fa")
).add_to(m)

# Render map within the Streamlit UI window wrapper
st_folium(m, width=1100, height=550, returned_objects=[])

# -----------------------------------------------------------------------------
# 6. FUNDRAISING INCENTIVES & INFO
# -----------------------------------------------------------------------------
st.write("---")
col_info, col_donate = st.columns(2)

with col_info:
    st.subheader("💡 Weekly Progress Log")
    st.markdown(f"""
    * **Current Segment Objectives:** Moving from **{WAYPOINTS[0][0]}** toward the target zone.
    * **Commute Frequency:** 5 days a week, 66 kilometers daily.
    * *Every kilometer logged translates directly into medical aid, clean water, and shelter distributed through our Christian NGO partners on the ground.*
    """)

with col_donate:
    st.subheader("❤️ Support This Mission")
    st.markdown("""
    All donations go securely and directly to humanitarian aid deployments in the Middle East conflict zones.
    """)
    # Replace button link with your final live Betterplace.org URL framework
    st.link_button("👉 Donate Directly on Betterplace.org", "https://www.betterplace.org/de/")
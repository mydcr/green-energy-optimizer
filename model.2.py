import streamlit as st
import pandas as pd
import numpy as np

# Set web page configurations
st.set_page_config(
    page_title="2050 Urban Green Energy Optimizer Pro",
    page_icon="⚡",
    layout="wide"
)

st.title("⚡ 2050 Urban Green Energy Microgrid Optimizer Pro")
st.markdown("""
This upgraded framework evaluates a city's complete clean energy transition by modeling **high-resolution time-series load curves**.
It simulates hourly variations across residential, seasonal thermal, and transport demand windows, testing structural grid safety against extended 7-day weather anomalies.
""")

# ==========================================
# CITY PRESETS & DATA DICTIONARY
# ==========================================
CITY_PRESETS = {
    "Custom City": {
        "pop": 500_000, "area": 250, "gdp": 45_000, 
        "climate": "Temperate", "water": "Landlocked", "wind": True, "hydro": False
    },
    "London (UK)": {
        "pop": 8_900_000, "area": 1572, "gdp": 58_000, 
        "climate": "Temperate", "water": "Near Coastal/River Basin", "wind": True, "hydro": False
    },
    "Singapore": {
        "pop": 5_900_000, "area": 734, "gdp": 82_000, 
        "climate": "Tropical (High Cooling Load)", "water": "Near Coastal/River Basin", "wind": False, "hydro": False
    },
    "Reykjavik (Iceland)": {
        "pop": 135_000, "area": 274, "gdp": 75_000, 
        "climate": "Arctic (High Winter Thermal Load)", "water": "Near Coastal/River Basin", "wind": True, "hydro": True
    }
}

# ==========================================
# SIDEBAR - URBAN LAYOUT CONTROL
# ==========================================
st.sidebar.header("🏙️ Step 1: Select or Design City Profile")
selected_preset = st.sidebar.selectbox("Choose a City Template", options=list(CITY_PRESETS.keys()))

# Read defaults based on selection
defaults = CITY_PRESETS[selected_preset]

if selected_preset == "Custom City":
    population = st.sidebar.slider("Total Population", min_value=20_000, max_value=10_000_000, value=defaults["pop"], step=10_000)
    land_area = st.sidebar.slider("Total Land Area (km²)", min_value=10, max_value=3000, value=defaults["area"], step=10)
    gdp_capita = st.sidebar.slider("GDP Per Capita ($)", min_value=5_000, max_value=120_000, value=defaults["gdp"], step=1000)
    climate = st.sidebar.selectbox("Climate Profile", options=["Temperate", "Tropical (High Cooling Load)", "Arctic (High Winter Thermal Load)"])
    water_access = st.sidebar.radio("Geographical Boundary", options=["Landlocked", "Near Coastal/River Basin"])
    is_windy = st.sidebar.checkbox("Inherent Wind Potential", value=defaults["wind"])
    has_hydro = st.sidebar.checkbox("Topographical Hydroelectric Potential", value=defaults["hydro"])
else:
    # Lock variables for pre-set real world indicators
    st.sidebar.info(f"Using calibrated historical and geographic baselines for **{selected_preset}**.")
    population = defaults["pop"]
    land_area = defaults["area"]
    gdp_capita = defaults["gdp"]
    climate = defaults["climate"]
    water_access = defaults["water"]
    is_windy = defaults["wind"]
    has_hydro = defaults["hydro"]
    
    # Display locked metrics
    st.sidebar.text(f"• Population: {population:,}")
    st.sidebar.text(f"• Area: {land_area} km²")
    st.sidebar.text(f"• Climate: {climate}")
    st.sidebar.text(f"• Geography: {water_access}")

urban_density_high = st.sidebar.checkbox("Prioritize High-Density Urban Infrastructure Layout", value=True)

# ==========================================
# MATHEMATICAL TIME-SERIES LOAD GENERATION
# ==========================================
def generate_8760_demand(population, gdp_capita, climate, urban_density_high):
    """Generates synthetic hourly and seasonal time-series energy loads (8760 hours)."""
    gdp_scale = min(2.5, max(0.6, gdp_capita / 45000.0))
    base_annual_per_capita = 4200 * gdp_scale
    
    # Allocate baseline annual values across distinct sectors
    total_annual_kwh = population * base_annual_per_capita * (0.9 if urban_density_high else 1.15)
    
    # Sector breakdowns
    f_res = 0.45
    f_therm = 0.35 if climate != "Temperate" else 0.25
    f_trans = 1.0 - f_res - f_therm
    
    hours = np.arange(8760)
    days = hours // 24
    months = (days // 30.4) % 12
    
    # 1. Diurnal Hourly Fluctuations (24hr cycle)
    hourly_factors = np.zeros(8760)
    for h in range(8760):
        hr_of_day = h % 24
        # Standard domestic double peak + EV charging night peaks
        res_load = 0.4 * np.exp(-((hr_of_day-12)/4)**2) + 0.6 * np.exp(-((hr_of_day-19)/3)**2) + 0.2
        trans_load = 0.7 * np.exp(-((hr_of_day-8)/2)**2) + 0.9 * np.exp(-((hr_of_day-18)/2)**2) + 0.1
        therm_load = 0.5 + 0.3 * np.sin((hr_of_day - 6) * np.pi / 12) # Thermal cycling
        
        hourly_factors[h] = (f_res * res_load) + (f_trans * trans_load) + (f_therm * therm_load)

    # 2. Macro Seasonal Fluctuations (12 Month cycle)
    seasonal_factors = np.ones(8760)
    if "Arctic" in climate:
        # Huge heating spikes in winter (Jan=0, Dec=11)
        seasonal_factors = 1.6 - 0.8 * np.sin(months * np.pi / 6)
    elif "Tropical" in climate:
        # High uniform cooling demand with mild mid-year humidity spikes
        seasonal_factors = 1.1 + 0.2 * np.cos(months * np.pi / 6)
    else:
        # Moderate temperate variance
        seasonal_factors = 1.0 + 0.25 * np.cos(months * np.pi / 6)
        
    # Scale raw factors to compute exact system kW load matching total target allocation
    raw_signal = hourly_factors * seasonal_factors
    scaling_constant = total_annual_kwh / np.sum(raw_signal)
    hourly_load_kw = raw_signal * scaling_constant
    
    return hourly_load_kw, f_res, f_therm, f_trans

hourly_load_kw, f_res, f_therm, f_trans = generate_8760_demand(population, gdp_capita, climate, urban_density_high)
annual_gwh = np.sum(hourly_load_kw) / 1e6
hourly_avg_mw = np.mean(hourly_load_kw) / 1000.0

# ==========================================
# TIME-SERIES VISUALIZATION CHARTS
# ==========================================
st.header("📈 Time-Series Demand Curves (8760 Resolution Model)")
tab_hourly, tab_yearly = st.tabs(["🕒 Typical 48-Hour Daily Profiles", "📅 Annual Seasonal Variations (12 Months)"])

with tab_hourly:
    st.markdown("This timeline displays a 48-hour slice demonstrating how grid load balances residential consumption spikes against workplace and EV vehicle charging windows.")
    slice_48h = hourly_load_kw[120:168] / 1000.0  # Extract representative winter days
    df_48h = pd.DataFrame({
        "Hour Sequence": np.arange(48),
        "Total Dynamic Load (MW)": slice_48h,
        "Residential Baseline Component (MW)": slice_48h * f_res,
        "Thermal Regulation Component (MW)": slice_48h * f_therm,
        "EV Transport Network Component (MW)": slice_48h * f_trans
    }).set_index("Hour Sequence")
    st.line_chart(df_48h)

with tab_yearly:
    st.markdown("This graph tracks the average system capacity requirements across all 12 months based on your selected city climate profiles.")
    monthly_data = []
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    hours_per_month = int(8760 / 12)
    for m in range(12):
        avg_mw = np.mean(hourly_load_kw[m*hours_per_month : (m+1)*hours_per_month]) / 1000.0
        monthly_data.append(avg_mw)
        
    df_yearly = pd.DataFrame({
        "Month": month_names,
        "Average Base Demand Load (MW)": monthly_data
    }).set_index("Month")
    st.area_chart(df_yearly, color="#2ca02c")

# ==========================================
# SIMULATION GRID ENGINE & PORTFOLIO PARALLELS
# ==========================================
def optimize_grid_portfolio(hourly_load_kw, land_area, water_access, is_windy, has_hydro, climate):
    avg_load_kw = np.mean(hourly_load_kw)
    
    # Financial CAPEX Assumptions ($/kW Installed Asset Value)
    costs = {"solar": 720, "wind_on": 1350, "wind_off": 2600, "hydro": 2900, "bio": 3200, "li_ion_kwh": 130, "h2_kwh": 45}
    
    # Asset Efficiencies & Resource Availability Caps
    max_solar_kw = (land_area * 1e6) * 0.12 * 0.20 
    max_wind_on_kw = (land_area * 1e6) * 0.05 * 0.008 if is_windy else 5000
    max_wind_off_kw = (land_area * 1e6) * 0.15 * 0.012 if (water_access == "Near Coastal/River Basin" and is_windy) else 0
    max_hydro_kw = 1_500_000 if has_hydro else 0
    max_bio_kw = population * 0.15 # Baselines capped to localized feedstock limitations
    
    # Operational Capacity Factors
    cf_solar = 0.22 if "Tropical" in climate else 0.13
    cf_wind_on = 0.38 if is_windy else 0.18
    cf_wind_off = 0.48 if is_windy else 0.25
    cf_hydro = 0.65
    cf_bio = 0.80 # Continuous steady baseline generator
    
    # Dunkelflaute Weather Anomaly Modeling: 7 full days (168 Hours) of negligible sun/wind
    df_hours = 168
    df_energy_needed = np.mean(hourly_load_kw) * df_hours
    
    valid_mixes = []
    
    # Portfolio Search Space Simulation Grid
    for s_step in np.linspace(0, 1, 15):
        for won_step in np.linspace(0, 1 - s_step, 15):
            for wof_step in np.linspace(0, 1 - s_step - won_step, 15):
                for h_step in np.linspace(0, 1 - s_step - won_step - wof_step, 15):
                    b_step = max(0.0, 1.0 - s_step - won_step - wof_step - h_step)
                    
                    # Normalize asset footprints
                    total = s_step + won_step + wof_step + h_step + b_step
                    if total == 0: continue
                    fs, fwon, fwof, fh, fb = s_step/total, won_step/total, wof_step/total, h_step/total, b_step/total
                    
                    if fwof > 0 and max_wind_off_kw == 0: continue
                    if fh > 0 and max_hydro_kw == 0: continue
                    
                    # Compute needed capacity targets to hit systemic demand baselines
                    mix_cf = (fs*cf_solar) + (fwon*cf_wind_on) + (fwof*cf_wind_off) + (fh*cf_hydro) + (fb*cf_bio)
                    req_total_capacity = avg_load_kw / mix_cf
                    
                    cap_s = req_total_capacity * fs
                    cap_won = req_total_capacity * fwon
                    cap_wof = req_total_capacity * fwof
                    cap_h = req_total_capacity * fh
                    cap_b = req_total_capacity * fb
                    
                    if (cap_s > max_solar_kw or cap_won > max_wind_on_kw or 
                        cap_wof > max_wind_off_kw or cap_h > max_hydro_kw or cap_b > max_bio_kw):
                        continue
                    
                    # Performance calculation inside simulated weather anomaly event
                    df_generation = ((cap_s * 0.05 * 0.4 * df_hours) + 
                                     (cap_won * 0.08 * df_hours) + 
                                     (cap_wof * 0.12 * df_hours) + 
                                     (cap_h * cf_hydro * df_hours) + 
                                     (cap_b * cf_bio * df_hours))
                    
                    deficit = max(0.0, df_energy_needed - df_generation)
                    
                    # Standard Engineering Round-Trip Split: 15% Li-Ion Battery, 85% Hydrogen gas caverns
                    cap_li = (deficit * 0.15) / 0.90
                    cap_h2 = (deficit * 0.85) / 0.50
                    
                    total_capex = (cap_s * costs["solar"] + cap_won * costs["wind_on"] + 
                                   cap_wof * costs["wind_off"] + cap_h * costs["hydro"] + 
                                   cap_b * costs["bio"] + cap_li * costs["li_ion_kwh"] + cap_h2 * costs["h2_kwh"])
                    
                    valid_mixes.append({
                        "Solar PV": fs*100, "Wind Onshore": fwon*100, "Wind Offshore": fwof*100, "Hydro": fh*100, "Bioenergy": fb*100,
                        "solar_mw": cap_s/1000, "wind_on_mw": cap_won/1000, "wind_off_mw": cap_wof/1000, "hydro_mw": cap_h/1000, "bio_mw": cap_b/1000,
                        "li_ion_mwh": cap_li/1000, "h2_mwh": cap_h2/1000, "capex_billion": total_capex / 1e9
                    })
                    
    return valid_mixes

portfolio_options = optimize_grid_portfolio(hourly_load_kw, land_area, water_access, is_windy, has_hydro, climate)

# ==========================================
# SCENARIO PARALLELS ANALYSIS DISPLAY
# ==========================================
st.markdown("---")
st.header("⚖️ Step 3: Comparative Strategy Breakdown")

if not portfolio_options:
    st.error("❌ Physical Capacity Boundaries Exceeded: The resource potential in your chosen boundaries cannot fulfill 100% green energy baselines safely. Try increasing area limits or activating coastal grid options.")
else:
    # Strategy A: Minimum Capital Costs Strategy
    strat_a = min(portfolio_options, key=lambda x: x['capex_billion'])
    
    # Strategy B: Dynamic Divergent Compromise Strategy
    # Selects configurations minimizing pricing while maintaining multiple non-zero structural assets
    strat_b = min(portfolio_options, key=lambda x: x['capex_billion'] + (0.1 * (abs(x['Solar PV'] - x['Wind Onshore']))))
    
    metric_col1, metric_col2 = st.columns(2)
    metric_col1.metric("Strategy A Financial Cost Target", f"${strat_a['capex_billion']:.2f} Billion USD")
    metric_col2.metric("Strategy B Financial Cost Target", f"${strat_b['capex_billion']:.2f} Billion USD")
    
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        st.subheader("📉 Strategy A Portfolio (Absolute Minimum CAPEX)")
        st.markdown("This asset split achieves complete generation independence at the lowest initial financial cost by maximizing the use of cheap localized resources.")
        
        mix_df_a = pd.DataFrame({
            "Asset Type": ["Solar PV", "Wind Onshore", "Wind Offshore", "Hydro", "Bioenergy"],
            "Generation Share (%)": [strat_a["Solar PV"], strat_a["Wind Onshore"], strat_a["Wind Offshore"], strat_a["Hydro"], strat_a["Bioenergy"]]
        }).set_index("Asset Type")
        
        # Display clean horizontal stacked indicators via Streamlit core structures
        st.bar_chart(mix_df_a, y="Generation Share (%)", color="#1f77b4", use_container_width=True)
        
        st.markdown("**Asset Deployments Needed:**")
        st.write(f"☀️ Solar Capacity: **{strat_a['solar_mw']:.1f} MW**")
        st.write(f"🚜 Onshore Wind: **{strat_a['wind_on_mw']:.1f} MW**")
        st.write(f"🌊 Offshore Wind: **{strat_a['wind_off_mw']:.1f} MW**")
        st.write(f"🏞️ Hydroelectric: **{strat_a['hydro_mw']:.1f} MW**")
        st.write(f"🪵 Bioenergy Plants: **{strat_a['bio_mw']:.1f} MW**")
        st.write(f"🔋 Storage Profile: **{strat_a['li_ion_mwh']:.1f} MWh Li-Ion** | **{strat_a['h2_mwh']:.1f} MWh H₂ Gas**")

    with chart_col2:
        st.subheader("⚖️ Strategy B Portfolio (Realistic Diversified Balance)")
        st.markdown("This split introduces architectural protection rules, balancing financial requirements while expanding asset diversification to safeguard the city against sector-specific generation drops.")
        
        mix_df_b = pd.DataFrame({
            "Asset Type": ["Solar PV", "Wind Onshore", "Wind Offshore", "Hydro", "Bioenergy"],
            "Generation Share (%)": [strat_b["Solar PV"], strat_b["Wind Onshore"], strat_b["Wind Offshore"], strat_b["Hydro"], strat_b["Bioenergy"]]
        }).set_index("Asset Type")
        
        st.bar_chart(mix_df_b, y="Generation Share (%)", color="#ff7f0e", use_container_width=True)
        
        st.markdown("**Asset Deployments Needed:**")
        st.write(f"☀️ Solar Capacity: **{strat_b['solar_mw']:.1f} MW**")
        st.write(f"🚜 Onshore Wind: **{strat_b['wind_on_mw']:.1f} MW**")
        st.write(f"🌊 Offshore Wind: **{strat_b['wind_off_mw']:.1f} MW**")
        st.write(f"🏞️ Hydroelectric: **{strat_b['hydro_mw']:.1f} MW**")
        st.write(f"🪵 Bioenergy Plants: **{strat_b['bio_mw']:.1f} MW**")
        st.write(f"🔋 Storage Profile: **{strat_b['li_ion_mwh']:.1f} MWh Li-Ion** | **{strat_b['h2_mwh']:.1f} MWh H₂ Gas**")

st.markdown("---")
st.caption("🔬 Mathematical parameters built using technical specifications from the 100% Green Energy Dissertation Framework (King's Maths School / Ørsted, 2026). Efficiency parameters: Li-ion = 90%, Hydrogen = 50%. Simulation spans an 8760-hour structural calculation matrix.")
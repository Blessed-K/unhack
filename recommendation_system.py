import pandas as pd
from geopy.geocoders import Nominatim
from soil_api_data_retrival import SoilData
from datetime import datetime

def get_coordinates(town,country_hint="Kenya"):
    geolocator=Nominatim(user_agent="plant_recommendation_system")
    query = f"{town}, {country_hint}" if country_hint else town
    location=geolocator.geocode(query)
    if location:
        latitude=location.latitude
        longitude=location.longitude
        return latitude, longitude
    else:
        return None, None

def ppm_to_kg_ha(ppm, bd, depth=20):
    return ppm * bd * depth * 0.1

def gperkg_to_kg_ha(g_per_kg, bd, depth=20):
    ppm = g_per_kg * 1000
    return ppm_to_kg_ha(ppm, bd, depth)

def convert_to_kg_ha(df, bd, depth=20):
    rows = []
    for _, d in df.iterrows():
        prop = d["Property"]
        unit = d["Unit"]
        val = d["Value"]
        lower = d["90% CI Lower"]
        upper = d["90% CI Upper"]

        # ppm conversion
        if unit == "ppm":
            kg_ha = ppm_to_kg_ha(val, bd, depth)
            lower_kg = ppm_to_kg_ha(lower, bd, depth)
            upper_kg = ppm_to_kg_ha(upper, bd, depth)
            rows.append({
                "Property": prop,
                "Original": f"{val} ppm",
                "kg/ha": round(kg_ha,2),
                "90% CI lower (kg/ha)": round(lower_kg,2),
                "90% CI upper (kg/ha)": round(upper_kg,2)
            })

        # g/kg conversion
        elif unit == "g/kg":
            kg_ha = gperkg_to_kg_ha(val, bd, depth)
            lower_kg = gperkg_to_kg_ha(lower, bd, depth)
            upper_kg = gperkg_to_kg_ha(upper, bd, depth)
            rows.append({
                "Property": prop,
                "Original": f"{val} g/kg",
                "kg/ha": round(kg_ha,2),
                "90% CI lower (kg/ha)": round(lower_kg,2),
                "90% CI upper (kg/ha)": round(upper_kg,2)
            })

        # if no unit → leave row unchanged
        elif unit is None or str(unit).lower() in ["none","nan"]:
            rows.append(d.to_dict())

        # any other unit → leave row unchanged
        else:
            rows.append(d.to_dict())

    return pd.DataFrame(rows)

def get_soil_data(town):
    latitude,longitude=get_coordinates(town)
    soil=SoilData(longitude=longitude,latitude=latitude)
    df=soil.get_dataset()
    df=convert_to_kg_ha(df=df,bd=df.Value[12])
    return df

def data_standardization(town):
    converted_df=get_soil_data(town)
    soil_ph = converted_df.loc[converted_df['Property'] == 'ph', 'Value'].values[0]
    soil_ph_min = converted_df.loc[converted_df['Property'] == 'ph', '90% CI Lower'].values[0].astype(float)
    soil_ph_max = converted_df.loc[converted_df['Property'] == 'ph', '90% CI Upper'].values[0].astype(float)
    soil_type = converted_df.loc[converted_df['Property'] == 'texture_class', 'Value'].values[0].capitalize()
    N = converted_df.loc[converted_df['Property'] == 'nitrogen_total', 'kg/ha'].values[0].astype(float)
    N_max = converted_df.loc[converted_df['Property'] == 'nitrogen_total', 'kg/ha'].values[0].astype(float)
    N_min = converted_df.loc[converted_df['Property'] == 'nitrogen_total', 'kg/ha'].values[0].astype(float)
    P = converted_df.loc[converted_df['Property'] == 'phosphorous_extractable', 'kg/ha'].values[0].astype(float)
    P_max = converted_df.loc[converted_df['Property'] == 'phosphorous_extractable', '90% CI upper (kg/ha)'].values[0].astype(float)
    P_min = converted_df.loc[converted_df['Property'] == 'phosphorous_extractable', '90% CI lower (kg/ha)'].values[0].astype(float)
    K = converted_df.loc[converted_df['Property'] == 'potassium_extractable', 'kg/ha'].values[0].astype(float)
    K_max = converted_df.loc[converted_df['Property'] == 'potassium_extractable', '90% CI upper (kg/ha)'].values[0].astype(float)
    K_min = converted_df.loc[converted_df['Property'] == 'potassium_extractable', '90% CI lower (kg/ha)'].values[0].astype(float)
    return soil_ph,soil_ph_min,soil_ph_max,soil_type,N,N_max,N_min,P,P_max,P_min,K,K_max,K_min

def filtering_climate_data(town,window=4):
    climate_df=pd.read_csv("weather_data.csv")
    month_order = ["January","February","March","April","May","June","July",
                   "August","September","October","November","December"]
    month=datetime.now().strftime("%B")
    start_idx = month_order.index(month)
    months_window = [month_order[(start_idx + i) % 12] for i in range(window)]
    
    # Filter climate data for the town & months in window
    climate_window = climate_df[(climate_df["Town"] == town) & 
                                 (climate_df["Month"].isin(months_window))]
    
    # Average the climate metrics over the selected window
    climate_avg = climate_window[["Min_Temp_C", "Max_Temp_C", "Avg_Sun_hours"]].mean()
    return climate_avg,months_window

def interval_overlap(lo1, hi1, lo2, hi2):
    """Compute fraction of crop's range covered by climate/soil range."""
    overlap = max(0, min(hi1, hi2) - max(lo1, lo2))
    crop_width = max(1e-9, hi2 - lo2)
    return overlap / crop_width

def classify_score(score):
    """Classify score into categories."""
    if score >= 0.8:
        return "🌟 Will perfom the Best"
    elif score >= 0.5:
        return "✅ Will perfom Better"
    else:
        return "⚠️ would  be Good"

def rule_based_recommender(town):
    threshold=0.5
    climate_avg, months_window = filtering_climate_data(town)
    crop_df=pd.read_csv("crop_requirements_refined.csv")
    
    soil_ph,soil_ph_min,soil_ph_max,soil_type,N,N_max,N_min,P,P_max,P_min,K,K_max,K_min=data_standardization(town)
    soil_lo, soil_hi = soil_ph_min,soil_ph_max
    results = []
    for _, crop in crop_df.iterrows():
        # pH suitability
        if soil_ph_min>= crop["Soil_pH_min"] and soil_ph_max<=crop["Soil_pH_max"]:
            ph_score = 1.0
        else:
            ph_score = interval_overlap(soil_lo, soil_hi, crop["Soil_pH_min"], crop["Soil_pH_max"])
        
        # Temperature suitability
        temp_score = interval_overlap(float(climate_avg["Min_Temp_C"]), 
                                      float(climate_avg["Max_Temp_C"]),
                                      crop["Temp_min_C"], crop["Temp_max_C"])
        
        # Sun suitability (handle NaN)
        if pd.notna(crop["Sun_hours_min"]) and pd.notna(crop["Sun_hours_max"]):
            sun_val = float(climate_avg["Avg_Sun_hours"])
            sun_score = 1.0 if crop["Sun_hours_min"] <= sun_val <= crop["Sun_hours_max"] else 0.0
        else:
            sun_score = 1.0  # if no sun requirement, assume suitable
        if N_min>= crop["N_req_min_kg_ha"] and N_max<=crop["N_req_max_kg_ha"]:
            n_score = 1.0
        else:
            n_score = interval_overlap(N_min, N_max, crop["N_req_min_kg_ha"], crop["N_req_max_kg_ha"])

        if P_min>= crop["P2O5_req_min_kg_ha"] and P_max<=crop["P2O5_req_max_kg_ha"]:
            p_score = 1.0
        else:
            p_score = interval_overlap(P_min, P_max, crop["P2O5_req_min_kg_ha"], crop["P2O5_req_max_kg_ha"])

        if K_min>= crop["K2O_req_min_kg_ha"] and K_max<=crop["K2O_req_max_kg_ha"]:
            k_score = 1.0
        else:
            k_score = interval_overlap(K_min, K_max, crop["K2O_req_min_kg_ha"], crop["K2O_req_max_kg_ha"])

        
        nutrient_score = (n_score + p_score + k_score) / 3.0

        # Final score (average of conditions)
        final_score = (ph_score + temp_score + sun_score+nutrient_score) / 4.0
        
        if final_score >= threshold:
            results.append((crop["Crop"], classify_score(final_score)))
    
    # Return sorted list of recommended crops
    results = sorted(results, key=lambda x: x[1], reverse=True)
    high_scores = [r for r in results if classify_score(final_score) == "🌟 Will perfom the Best"]
    if high_scores:
        return high_scores
    else:
        return results[:3]
    
import streamlit as st
import pandas as pd
import json
import os

st.set_page_config(
    page_title="Input Form - DFEDT",
    page_icon="📝",
    layout="wide"
)

st.title("📝 Input Form")
st.markdown("Enter the details about your freight operation to generate a process model and simulation.")

# Initialize session state if not already done
if 'freight_data' not in st.session_state:
    st.session_state.freight_data = {
        "freight_type": "",
        "vessel_profile": {},
        "operational_assumptions": {},
        "site_constraints": {},
        "commercial_scenario": {}
    }

# Pre-defined templates and options
FREIGHT_TYPES = ["Automotive", "Wind Components", "RoRo (Roll-on/Roll-off)", "Container", "Bulk", "Break Bulk"]
DISCHARGE_METHODS = ["Direct Ramp", "Shore Crane", "Ship Crane", "Container Crane", "Conveyor System"]
QA_TYPES = ["None", "Visual Inspection", "Full Technical Inspection", "Sample Testing"]

# Form for user inputs
with st.form("freight_input_form"):
    st.subheader("1. Freight Type")
    freight_type = st.selectbox("Select Freight Type", FREIGHT_TYPES, 
                               index=FREIGHT_TYPES.index(st.session_state.freight_data["freight_type"]) if st.session_state.freight_data["freight_type"] in FREIGHT_TYPES else 0)
    
    st.subheader("2. Vessel Profile")
    col1, col2 = st.columns(2)
    with col1:
        vessel_size = st.number_input("Vessel Size (TEU or Units)", 
                                    min_value=10, max_value=20000, 
                                    value=st.session_state.freight_data.get("vessel_profile", {}).get("vessel_size", 1000))
        visits_per_week = st.number_input("Visits per Week", 
                                         min_value=0.1, max_value=50.0, step=0.1, 
                                         value=st.session_state.freight_data.get("vessel_profile", {}).get("visits_per_week", 1.0))
    with col2:
        discharge_method = st.selectbox("Discharge Method", DISCHARGE_METHODS,
                                       index=DISCHARGE_METHODS.index(st.session_state.freight_data.get("vessel_profile", {}).get("discharge_method", "")) if st.session_state.freight_data.get("vessel_profile", {}).get("discharge_method", "") in DISCHARGE_METHODS else 0)
        discharge_units_per_hour = st.number_input("Discharge Rate (units/hour)", 
                                                  min_value=1, max_value=500, 
                                                  value=st.session_state.freight_data.get("vessel_profile", {}).get("discharge_units_per_hour", 50))
    
    st.subheader("3. Operational Assumptions")
    col1, col2 = st.columns(2)
    with col1:
        dwell_time_days = st.number_input("Average Dwell Time (days)", 
                                        min_value=0.1, max_value=60.0, step=0.1, 
                                        value=st.session_state.freight_data.get("operational_assumptions", {}).get("dwell_time_days", 3.0))
        qa_percentage = st.slider("QA Inspection Percentage (%)", 
                                 min_value=0, max_value=100, 
                                 value=st.session_state.freight_data.get("operational_assumptions", {}).get("qa_percentage", 10))
    with col2:
        qa_type = st.selectbox("QA Type", QA_TYPES,
                              index=QA_TYPES.index(st.session_state.freight_data.get("operational_assumptions", {}).get("qa_type", "")) if st.session_state.freight_data.get("operational_assumptions", {}).get("qa_type", "") in QA_TYPES else 0)
        handling_units_per_hour = st.number_input("Yard Handling Rate (units/hour)", 
                                                min_value=1, max_value=200, 
                                                value=st.session_state.freight_data.get("operational_assumptions", {}).get("handling_units_per_hour", 20))
    
    st.subheader("4. Site Constraints")
    col1, col2 = st.columns(2)
    with col1:
        land_available_sqm = st.number_input("Land Available (square meters)", 
                                           min_value=1000, max_value=1000000, 
                                           value=st.session_state.freight_data.get("site_constraints", {}).get("land_available_sqm", 50000))
        berth_length = st.number_input("Berth Length (meters)", 
                                      min_value=50, max_value=1000, 
                                      value=st.session_state.freight_data.get("site_constraints", {}).get("berth_length", 200))
    with col2:
        road_access = st.selectbox("Road Access", ["Limited", "Standard", "Excellent"],
                                  index=["Limited", "Standard", "Excellent"].index(st.session_state.freight_data.get("site_constraints", {}).get("road_access", "")) if st.session_state.freight_data.get("site_constraints", {}).get("road_access", "") in ["Limited", "Standard", "Excellent"] else 1)
        rail_access = st.selectbox("Rail Access", ["None", "Limited", "Full"],
                                  index=["None", "Limited", "Full"].index(st.session_state.freight_data.get("site_constraints", {}).get("rail_access", "")) if st.session_state.freight_data.get("site_constraints", {}).get("rail_access", "") in ["None", "Limited", "Full"] else 0)
    
    st.subheader("5. Commercial Scenario")
    col1, col2 = st.columns(2)
    with col1:
        lease_duration_years = st.number_input("Lease Duration (years)", 
                                             min_value=1, max_value=50, 
                                             value=st.session_state.freight_data.get("commercial_scenario", {}).get("lease_duration_years", 10))
        revenue_model = st.selectbox("Revenue Model", ["Per Unit", "Fixed Fee + Variable", "Fixed Fee Only"],
                                    index=["Per Unit", "Fixed Fee + Variable", "Fixed Fee Only"].index(st.session_state.freight_data.get("commercial_scenario", {}).get("revenue_model", "")) if st.session_state.freight_data.get("commercial_scenario", {}).get("revenue_model", "") in ["Per Unit", "Fixed Fee + Variable", "Fixed Fee Only"] else 0)
    with col2:
        service_type = st.selectbox("Service Type", ["Public Terminal", "Dedicated Facility", "Hybrid Model"],
                                   index=["Public Terminal", "Dedicated Facility", "Hybrid Model"].index(st.session_state.freight_data.get("commercial_scenario", {}).get("service_type", "")) if st.session_state.freight_data.get("commercial_scenario", {}).get("service_type", "") in ["Public Terminal", "Dedicated Facility", "Hybrid Model"] else 0)
        expected_annual_throughput = st.number_input("Expected Annual Throughput (units)", 
                                                   min_value=100, max_value=1000000, 
                                                   value=st.session_state.freight_data.get("commercial_scenario", {}).get("expected_annual_throughput", 10000))
    
    # Submit button
    submitted = st.form_submit_button("Save Input Data")
    
    if submitted:
        # Save form data to session state
        st.session_state.freight_data = {
            "freight_type": freight_type,
            "vessel_profile": {
                "vessel_size": vessel_size,
                "visits_per_week": visits_per_week,
                "discharge_method": discharge_method,
                "discharge_units_per_hour": discharge_units_per_hour
            },
            "operational_assumptions": {
                "dwell_time_days": dwell_time_days,
                "qa_percentage": qa_percentage,
                "qa_type": qa_type,
                "handling_units_per_hour": handling_units_per_hour
            },
            "site_constraints": {
                "land_available_sqm": land_available_sqm,
                "berth_length": berth_length,
                "road_access": road_access,
                "rail_access": rail_access
            },
            "commercial_scenario": {
                "lease_duration_years": lease_duration_years,
                "revenue_model": revenue_model,
                "service_type": service_type,
                "expected_annual_throughput": expected_annual_throughput
            }
        }
        
        st.success("Input data saved successfully! You can now proceed to the Process Generator.")
        st.balloons()

# Display current data
if st.session_state.freight_data and st.session_state.freight_data["freight_type"]:
    st.subheader("Current Input Data Summary")
    
    # Create a readable summary
    summary = f"""
    - **Freight Type**: {st.session_state.freight_data["freight_type"]}
    - **Vessel Profile**: {st.session_state.freight_data["vessel_profile"]["vessel_size"]} units, {st.session_state.freight_data["vessel_profile"]["visits_per_week"]} visits/week
    - **Discharge Method**: {st.session_state.freight_data["vessel_profile"]["discharge_method"]} at {st.session_state.freight_data["vessel_profile"]["discharge_units_per_hour"]} units/hour
    - **Dwell Time**: {st.session_state.freight_data["operational_assumptions"]["dwell_time_days"]} days
    - **QA Process**: {st.session_state.freight_data["operational_assumptions"]["qa_percentage"]}% of cargo undergoes {st.session_state.freight_data["operational_assumptions"]["qa_type"]}
    - **Land Available**: {st.session_state.freight_data["site_constraints"]["land_available_sqm"]} sqm
    - **Expected Annual Throughput**: {st.session_state.freight_data["commercial_scenario"]["expected_annual_throughput"]} units
    """
    
    st.markdown(summary)
    
    st.markdown("---")
    st.markdown("👉 **Next Step**: Go to the Process Generator page to visualize your value stream process.")
else:
    st.info("Please fill out and submit the form to get started.")

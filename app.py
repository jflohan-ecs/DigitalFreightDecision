import streamlit as st
import os
import json

# Set page configuration
st.set_page_config(
    page_title="Digital Front-End Decision Tool (DFEDT)",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state variables if they don't exist
if 'freight_data' not in st.session_state:
    st.session_state.freight_data = {
        "freight_type": "",
        "vessel_profile": {},
        "operational_assumptions": {},
        "site_constraints": {},
        "commercial_scenario": {}
    }

if 'process_flow' not in st.session_state:
    st.session_state.process_flow = {}

if 'simulation_results' not in st.session_state:
    st.session_state.simulation_results = {}

if 'asset_calculations' not in st.session_state:
    st.session_state.asset_calculations = {}

# Main page content
st.title("🔧 Digital Front-End Decision Tool (DFEDT)")

st.markdown("""
### Welcome to the Digital Front-End Decision Tool

This tool helps you convert freight category and operational assumptions into:
- A mapped value stream process
- A Discrete Event Model (DEM) of that process
- System-level outputs: spatial requirements, CapEx, bottlenecks, and throughput viability

### How to Use This Tool

1. **Input Form**: Enter freight type, vessel profile, operational assumptions, site constraints, and commercial scenario
2. **Process Generator**: View the generated value stream map based on your freight type
3. **Simulation**: Run a discrete event simulation to analyze system performance
4. **Asset Calculator**: Generate spatial requirements and CapEx estimates
5. **Export**: Download your results as PDF or Excel reports

Use the sidebar navigation to move between pages.
""")

# Display system architecture diagram
st.subheader("System Architecture")
st.markdown("""
1. **User Input Layer** → 2. **Process Generator** → 3. **Simulation Engine** → 4. **Asset Calculator** → 5. **Export Layer**

This tool follows a structured workflow that converts your inputs into actionable insights:
""")

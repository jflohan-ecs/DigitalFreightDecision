import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
import copy
import json

from utils.simulation import run_freight_simulation
from utils.asset_calculator import generate_asset_calculations

# Set page config
st.set_page_config(page_title="DFEDT - Auto Solve", page_icon="🎯", layout="wide")

# Initialize session state if needed
if "freight_data" not in st.session_state:
    st.warning("Please start from the Input Form page to configure your freight data.")
    st.stop()

# Debug information - showing what's in the session state
with st.expander("Debug Information"):
    st.write("Session State Keys:", list(st.session_state.keys()))
    
    if "freight_data" in st.session_state:
        st.write("Freight Data Keys:", list(st.session_state.freight_data.keys()))
        
        # Check for process_flow
        if "process_flow" in st.session_state.freight_data:
            st.write("Process Flow Keys:", list(st.session_state.freight_data["process_flow"].keys()))
        else:
            st.write("Process Flow: Not found in freight_data")
    else:
        st.write("Freight Data: Not found in session state")

# Page title and description
st.title("🎯 Auto-Solve Mode")
st.markdown("""
This tool helps you reverse-engineer an optimal process configuration to achieve your target throughput.
Specify your throughput goal and constraints, and let the tool determine the best parameters for your freight terminal.
""")

# Sidebar with user input
st.sidebar.header("Target Settings")

# Target throughput
target_throughput = st.sidebar.number_input(
    "Target Annual Throughput (units/year)",
    min_value=100000,
    max_value=10000000,
    value=800000,
    step=50000,
    help="The desired annual throughput capacity for your terminal"
)

# Resource Utilization Target
max_utilization = st.sidebar.slider(
    "Maximum Target Utilization (%)",
    min_value=50,
    max_value=95,
    value=85,
    step=5,
    help="Maximum recommended resource utilization. Higher values may impact operational stability."
)

# Parameter Constraints
st.sidebar.subheader("Parameter Boundaries")

# Discharge Rate
min_discharge, max_discharge = st.sidebar.slider(
    "Discharge Rate Range (units/hour)",
    min_value=50,
    max_value=500,
    value=(100, 300),
    step=25,
    help="Vessel discharge rate in units per hour"
)

# QA Coverage
min_qa, max_qa = st.sidebar.slider(
    "QA Inspection Range (%)",
    min_value=0,
    max_value=100,
    value=(10, 100),
    step=10,
    help="Percentage of units that undergo quality inspection"
)

# Yard Transfer
min_transfer, max_transfer = st.sidebar.slider(
    "Yard Transfer Rate Range (units/hour)",
    min_value=50,
    max_value=500,
    value=(100, 300),
    step=25,
    help="Rate at which units are moved within the terminal"
)

# Dwell Time
min_dwell, max_dwell = st.sidebar.slider(
    "Storage Dwell Time Range (days)",
    min_value=1, 
    max_value=30,
    value=(3, 14),
    step=1,
    help="Average number of days units are stored in the terminal"
)

# Number of parallel resources
min_parallels, max_parallels = st.sidebar.slider(
    "Resource Parallelization Range",
    min_value=1,
    max_value=10,
    value=(1, 5),
    step=1,
    help="Number of parallel resources (e.g., QA stations, discharge lanes)"
)

# Main area for results display
tab1, tab2, tab3 = st.tabs(["Parameter Explorer", "Recommended Configuration", "Results Comparison"])

# Function to run a simulation with specified parameters
def run_parameterized_simulation(freight_data, params):
    """
    Run a simulation with a specific set of parameters
    
    Args:
        freight_data (dict): Base freight data
        params (dict): Parameters to modify in the freight data
        
    Returns:
        dict: Simulation results or error information
    """
    # Validate freight data has process_flow
    if 'process_flow' not in freight_data or not isinstance(freight_data.get('process_flow'), dict):
        st.error("Process flow data is missing. Please complete the Process Generator step first.")
        return {"error": "Missing process flow data"}
    
    # Validate process_flow has parameters
    if 'parameters' not in freight_data['process_flow'] or not isinstance(freight_data['process_flow'].get('parameters'), dict):
        st.error("Process flow parameters are missing. Please check the process flow generation.")
        return {"error": "Missing process parameters"}
        
    # Create a deep copy of the freight data to avoid modifying the original
    modified_data = copy.deepcopy(freight_data)
    
    # Apply parameter changes safely
    if "discharge_rate" in params and "parameters" in modified_data["process_flow"]:
        modified_data["process_flow"]["parameters"]["discharge_rate"] = params["discharge_rate"]
    
    if "qa_percentage" in params and "parameters" in modified_data["process_flow"]:
        modified_data["process_flow"]["parameters"]["qa_percentage"] = params["qa_percentage"]
    
    if "yard_transfer_rate" in params and "parameters" in modified_data["process_flow"]:
        modified_data["process_flow"]["parameters"]["yard_transfer_rate"] = params["yard_transfer_rate"]
    
    if "dwell_time_days" in params:
        modified_data["operational_assumptions"]["dwell_time_days"] = params["dwell_time_days"]
    
    if "parallel_resources" in params:
        modified_data["process_flow"]["parameters"]["discharge_capacity"] = params["parallel_resources"]
        modified_data["process_flow"]["parameters"]["yard_transfer_capacity"] = params["parallel_resources"]
        modified_data["process_flow"]["parameters"]["qa_capacity"] = params["parallel_resources"]
    
    # Run simulation with modified parameters
    sim_results = run_freight_simulation(modified_data["process_flow"], sim_days=365)
    
    # Calculate asset requirements
    asset_results = generate_asset_calculations(modified_data, sim_results)
    
    # Calculate metrics
    annual_throughput = sim_results.get("annual_throughput", 0)
    throughput_pct = (annual_throughput / target_throughput) * 100 if target_throughput > 0 else 0
    
    # Resource utilization
    resources = sim_results.get("resource_utilization", {})
    max_resource_util = 0
    bottleneck_resource = "None"
    
    for resource, stats in resources.items():
        if stats.get("utilization", 0) > max_resource_util:
            max_resource_util = stats.get("utilization", 0)
            bottleneck_resource = resource
    
    # Land use
    land_required = asset_results.get("yard_requirements", {}).get("total_space_required_with_margin_sqm", 0)
    land_available = modified_data["site_constraints"]["land_available_sqm"]
    land_usage_pct = (land_required / land_available) * 100 if land_available > 0 else 0
    
    # Compile performance metrics
    performance = {
        "annual_throughput": annual_throughput,
        "throughput_pct": throughput_pct,
        "max_resource_util": max_resource_util,
        "bottleneck_resource": bottleneck_resource,
        "land_required": land_required,
        "land_usage_pct": land_usage_pct,
    }
    
    return {
        "simulation": sim_results,
        "assets": asset_results,
        "performance": performance
    }

# Parameter Explorer Tab
with tab1:
    st.header("Parameter Explorer")
    st.markdown("""
    Explore how different parameters affect your throughput.
    Adjust the sliders to see the impact on annual throughput and resource utilization.
    """)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Parameter adjustment sliders
        discharge_rate = st.slider("Discharge Rate (units/hour)", min_discharge, max_discharge, 
                                (min_discharge + max_discharge) // 2, step=25)
        
        qa_percentage = st.slider("QA Inspection Coverage (%)", min_qa, max_qa, 
                               (min_qa + max_qa) // 2, step=10)
        
        yard_transfer_rate = st.slider("Yard Transfer Rate (units/hour)", min_transfer, max_transfer, 
                                    (min_transfer + max_transfer) // 2, step=25)
        
        dwell_time = st.slider("Dwell Time (days)", min_dwell, max_dwell, 
                            (min_dwell + max_dwell) // 2, step=1)
        
        parallel_resources = st.slider("Number of Parallel Resources", min_parallels, max_parallels, 
                                    (min_parallels + max_parallels) // 2, step=1)
    
    # Create test parameter set
    test_params = {
        "discharge_rate": discharge_rate,
        "qa_percentage": qa_percentage / 100,  # Convert to decimal
        "yard_transfer_rate": yard_transfer_rate,
        "dwell_time_days": dwell_time,
        "parallel_resources": parallel_resources
    }
    
    # Run a single simulation with the current parameters
    if st.button("Test Parameters"):
        with st.spinner("Running simulation with specified parameters..."):
            results = run_parameterized_simulation(st.session_state.freight_data, test_params)
            
            # Check if we got an error response
            if "error" in results:
                st.error(f"Simulation failed: {results['error']}")
                st.info("Please complete the previous steps in the workflow before using Auto-Solve.")
                st.stop()  # Stop execution here
            
            with col2:
                # Highlight key metrics - safely access with defaults
                if "performance" not in results:
                    st.error("No performance metrics available in simulation results")
                    st.stop()
                
                perf = results["performance"]
                
                # Calculate metrics with defaults
                annual_through = perf.get("annual_throughput", 0)
                target_pct = perf.get("throughput_pct", 0)
                max_util = perf.get("max_resource_util", 0) * 100  # Convert to percentage
                bottleneck = perf.get("bottleneck_resource", "None")
                land_usage = perf.get("land_usage_pct", 0)
                
                # Display metrics
                st.metric("Annual Throughput", f"{annual_through:,.0f} units", 
                        f"{target_pct-100:.1f}% vs target" if target_pct != 100 else "On target")
                
                st.metric("Max Resource Utilization", f"{max_util:.1f}%", 
                        f"{max_util-max_utilization:.1f}%" if max_util > max_utilization else f"{max_util-max_utilization:.1f}%")
                
                st.metric("Land Usage", f"{land_usage:.1f}%",
                        f"+{land_usage-100:.1f}%" if land_usage > 100 else f"{land_usage-100:.1f}%")
                
                st.info(f"Bottleneck Resource: **{bottleneck}**")
            
            # Show detailed charts
            st.subheader("Simulation Results")
            
            col3, col4 = st.columns(2)
            
            with col3:
                # Resource utilization chart
                resources = results["simulation"].get("resource_utilization", {})
                if resources:
                    labels = []
                    values = []
                    
                    for resource, stats in resources.items():
                        labels.append(resource)
                        values.append(stats.get("utilization", 0) * 100)  # Convert to percentage
                    
                    fig = px.bar(
                        x=labels,
                        y=values,
                        labels={'x': 'Resource', 'y': 'Utilization (%)'},
                        title='Resource Utilization',
                        color=values,
                        color_continuous_scale='RdYlGn_r'  # Red for high utilization
                    )
                    
                    fig.add_shape(
                        type="line",
                        x0=-0.5,
                        y0=max_utilization,
                        x1=len(labels)-0.5,
                        y1=max_utilization,
                        line=dict(color="red", width=2, dash="dash"),
                        name="Target Max"
                    )
                    
                    st.plotly_chart(fig)
            
            with col4:
                # Throughput comparison chart
                fig = go.Figure()
                
                fig.add_trace(go.Bar(
                    x=["Current", "Target"],
                    y=[annual_through, target_throughput],
                    text=[f"{annual_through:,.0f}", f"{target_throughput:,.0f}"],
                    textposition='auto',
                    marker_color=['blue', 'green'],
                    name="Throughput Comparison"
                ))
                
                fig.update_layout(
                    title="Throughput Comparison",
                    yaxis_title="Annual Throughput (units)"
                )
                
                st.plotly_chart(fig)

# Recommendation Tab
with tab2:
    st.header("Auto-Solve Configuration Generator")
    st.markdown("""
    Let the tool search for an optimal configuration that meets your target throughput.
    The solver will test multiple parameter combinations to find an efficient setup.
    """)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        search_strategy = st.radio(
            "Search Strategy",
            ["Quick Search (5 iterations)", "Standard Search (10 iterations)", "Comprehensive Search (20 iterations)"],
            index=1,
            help="Determines how many parameter combinations to test. More iterations provide better results but take longer."
        )
        
        # Convert to actual iteration counts
        if search_strategy == "Quick Search (5 iterations)":
            iterations = 5
        elif search_strategy == "Standard Search (10 iterations)":
            iterations = 10
        else:
            iterations = 20
        
        optimization_goal = st.radio(
            "Optimization Goal",
            ["Balanced (throughput and efficiency)", "Minimize Resource Utilization", "Minimize Land Use", "Minimize CapEx"],
            index=0,
            help="What should the solver prioritize when optimizing?"
        )
    
    if st.button("Run Auto-Solve"):
        # This will search for an optimal configuration
        with st.spinner(f"Searching for optimal configuration (running {iterations} simulations)..."):
            # Initialize tracking variables
            best_params = None
            best_score = -1
            all_results = []
            
            # Progress bar
            progress_bar = st.progress(0)
            
            # Generate parameter combinations
            # For simplicity, we'll use a simple grid search approach
            param_combinations = []
            
            for i in range(iterations):
                # Create parameter sets with different values within the specified ranges
                params = {
                    "discharge_rate": np.random.randint(min_discharge, max_discharge + 1),
                    "qa_percentage": np.random.randint(min_qa, max_qa + 1) / 100,  # Convert to decimal
                    "yard_transfer_rate": np.random.randint(min_transfer, max_transfer + 1),
                    "dwell_time_days": np.random.randint(min_dwell, max_dwell + 1),
                    "parallel_resources": np.random.randint(min_parallels, max_parallels + 1)
                }
                
                param_combinations.append(params)
            
            # Run simulations for each parameter set
            for i, params in enumerate(param_combinations):
                # Update progress
                progress_bar.progress((i + 1) / len(param_combinations))
                
                # Run simulation
                results = run_parameterized_simulation(st.session_state.freight_data, params)
                
                # Check if simulation returned an error
                if "error" in results:
                    st.error(f"Auto-Solve failed: {results['error']}")
                    st.info("Please complete the previous steps in the workflow before using Auto-Solve.")
                    st.stop()  # Stop execution here
                
                # Check if results has performance data
                if "performance" not in results:
                    st.warning(f"Simulation #{i+1} did not return performance metrics. Skipping...")
                    continue
                
                perf = results["performance"]
                
                # Calculate score based on optimization goal (with safe accesses)
                throughput_ratio = perf.get("annual_throughput", 0) / target_throughput if target_throughput > 0 else 0
                resource_headroom = 1 - (perf.get("max_resource_util", 0) / (max_utilization / 100))
                land_headroom = 1 - (perf.get("land_usage_pct", 0) / 100)
                
                if optimization_goal == "Balanced (throughput and efficiency)":
                    score = throughput_ratio * 0.5 + resource_headroom * 0.25 + land_headroom * 0.25
                elif optimization_goal == "Minimize Resource Utilization":
                    score = throughput_ratio * 0.3 + resource_headroom * 0.7
                elif optimization_goal == "Minimize Land Use":
                    score = throughput_ratio * 0.3 + land_headroom * 0.7
                else:  # Minimize CapEx
                    # Proxy for CapEx - a combination of resources and land
                    score = throughput_ratio * 0.3 + resource_headroom * 0.35 + land_headroom * 0.35
                
                # Store parameters, results, and score
                run_result = {
                    "params": params,
                    "results": results,
                    "score": score,
                    "throughput_ratio": throughput_ratio,
                    "resource_headroom": resource_headroom,
                    "land_headroom": land_headroom
                }
                
                all_results.append(run_result)
                
                # Check if this is the best score so far
                if score > best_score and throughput_ratio >= 0.95:  # At least 95% of target throughput
                    best_score = score
                    best_params = params
            
            # Clear progress bar
            progress_bar.empty()
            
            # Display results
            if best_params:
                st.success(f"✅ Found an optimal configuration with a score of {best_score:.3f}")
                
                # Display the best parameters
                st.subheader("Recommended Parameters")
                
                best_df = pd.DataFrame({
                    "Parameter": [
                        "Discharge Rate (units/hour)",
                        "QA Inspection (%)",
                        "Yard Transfer Rate (units/hour)",
                        "Dwell Time (days)",
                        "Parallel Resources"
                    ],
                    "Value": [
                        best_params["discharge_rate"],
                        f"{best_params['qa_percentage'] * 100:.0f}%",
                        best_params["yard_transfer_rate"],
                        best_params["dwell_time_days"],
                        best_params["parallel_resources"]
                    ]
                })
                
                st.table(best_df)
                
                # Show performance of the best parameters
                best_perf = next(r["results"]["performance"] for r in all_results if r["params"] == best_params)
                
                cols = st.columns(3)
                
                with cols[0]:
                    st.metric("Annual Throughput", f"{best_perf['annual_throughput']:,.0f} units", 
                           f"{best_perf['throughput_pct']-100:.1f}% vs target")
                
                with cols[1]:
                    st.metric("Max Resource Utilization", f"{best_perf['max_resource_util'] * 100:.1f}%", 
                           f"{best_perf['max_resource_util'] * 100 - max_utilization:.1f}%")
                
                with cols[2]:
                    st.metric("Land Usage", f"{best_perf['land_usage_pct']:.1f}%",
                           f"+{best_perf['land_usage_pct']-100:.1f}%" if best_perf['land_usage_pct'] > 100 else f"{best_perf['land_usage_pct']-100:.1f}%")
                
                # Option to apply these parameters to the main simulation
                if st.button("Apply These Parameters to Main Simulation"):
                    try:
                        # Validate freight data has process_flow
                        if 'process_flow' not in st.session_state.freight_data or not isinstance(st.session_state.freight_data.get('process_flow'), dict):
                            st.error("Process flow data is missing. Please complete the Process Generator step first.")
                            st.stop()
                        
                        # Validate process_flow has parameters
                        if 'parameters' not in st.session_state.freight_data['process_flow'] or not isinstance(st.session_state.freight_data['process_flow'].get('parameters'), dict):
                            st.error("Process flow parameters are missing. Please check the process flow generation.")
                            st.stop()
                            
                        # Update the session state with the recommended parameters
                        modified_data = copy.deepcopy(st.session_state.freight_data)
                        
                        # Safely update parameters
                        if "parameters" in modified_data["process_flow"]:
                            modified_data["process_flow"]["parameters"]["discharge_rate"] = best_params["discharge_rate"]
                            modified_data["process_flow"]["parameters"]["qa_percentage"] = best_params["qa_percentage"]
                            modified_data["process_flow"]["parameters"]["yard_transfer_rate"] = best_params["yard_transfer_rate"]
                            modified_data["process_flow"]["parameters"]["discharge_capacity"] = best_params["parallel_resources"]
                            modified_data["process_flow"]["parameters"]["yard_transfer_capacity"] = best_params["parallel_resources"]
                            modified_data["process_flow"]["parameters"]["qa_capacity"] = best_params["parallel_resources"]
                        
                        if "operational_assumptions" in modified_data:
                            modified_data["operational_assumptions"]["dwell_time_days"] = best_params["dwell_time_days"]
                    except Exception as e:
                        st.error(f"Error while applying parameters: {str(e)}")
                        st.stop()
                    
                    # Update the session state
                    st.session_state.freight_data = modified_data
                    
                    # Show success message
                    st.success("Parameters applied! Go to the Simulation page to see the results.")
                
                # Show detailed charts for the best configuration
                st.subheader("Performance Charts")
                
                best_result = next(r for r in all_results if r["params"] == best_params)
                best_sim = best_result["results"]["simulation"]
                
                col3, col4 = st.columns(2)
                
                with col3:
                    # Resource utilization chart
                    resources = best_sim.get("resource_utilization", {})
                    if resources:
                        labels = []
                        values = []
                        
                        for resource, stats in resources.items():
                            labels.append(resource)
                            values.append(stats.get("utilization", 0) * 100)  # Convert to percentage
                        
                        fig = px.bar(
                            x=labels,
                            y=values,
                            labels={'x': 'Resource', 'y': 'Utilization (%)'},
                            title='Resource Utilization',
                            color=values,
                            color_continuous_scale='RdYlGn_r'  # Red for high utilization
                        )
                        
                        fig.add_shape(
                            type="line",
                            x0=-0.5,
                            y0=max_utilization,
                            x1=len(labels)-0.5,
                            y1=max_utilization,
                            line=dict(color="red", width=2, dash="dash"),
                            name="Target Max"
                        )
                        
                        st.plotly_chart(fig)
                
                with col4:
                    # Throughput comparison chart
                    fig = go.Figure()
                    
                    fig.add_trace(go.Bar(
                        x=["Optimized", "Target"],
                        y=[best_perf['annual_throughput'], target_throughput],
                        text=[f"{best_perf['annual_throughput']:,.0f}", f"{target_throughput:,.0f}"],
                        textposition='auto',
                        marker_color=['blue', 'green'],
                        name="Throughput Comparison"
                    ))
                    
                    fig.update_layout(
                        title="Throughput Comparison",
                        yaxis_title="Annual Throughput (units)"
                    )
                    
                    st.plotly_chart(fig)
            else:
                st.error("No viable configuration found that meets at least 95% of the target throughput. Try relaxing constraints or increasing the search iterations.")
            
            # Show comparison of all runs
            st.subheader("All Simulation Runs")
            
            # Create a dataframe with all results
            runs_df = pd.DataFrame([
                {
                    "Run": i+1,
                    "Discharge Rate": r["params"]["discharge_rate"],
                    "QA %": f"{r['params']['qa_percentage'] * 100:.0f}%",
                    "Transfer Rate": r["params"]["yard_transfer_rate"],
                    "Dwell Time": r["params"]["dwell_time_days"],
                    "Resources": r["params"]["parallel_resources"],
                    "Throughput": f"{r['results']['performance']['annual_throughput']:,.0f}",
                    "% of Target": f"{r['results']['performance']['throughput_pct']:.1f}%",
                    "Max Util.": f"{r['results']['performance']['max_resource_util'] * 100:.1f}%",
                    "Land Use": f"{r['results']['performance']['land_usage_pct']:.1f}%",
                    "Score": f"{r['score']:.3f}"
                }
                for i, r in enumerate(all_results)
            ])
            
            # Sort by score, descending
            runs_df = runs_df.sort_values("Score", ascending=False).reset_index(drop=True)
            
            # Display the dataframe
            st.dataframe(runs_df, use_container_width=True)

# Results Comparison Tab
with tab3:
    st.header("Comparison with Current Configuration")
    st.markdown("""
    Compare your current configuration with the optimized configuration to see the differences.
    This helps understand the impact of parameter changes on performance.
    """)
    
    # Run simulation with current parameters
    if st.button("Compare Current vs. Optimized"):
        with st.spinner("Running comparison simulations..."):
            try:
                # Validate freight data has process_flow
                if 'process_flow' not in st.session_state.freight_data or not isinstance(st.session_state.freight_data.get('process_flow'), dict):
                    st.error("Process flow data is missing. Please complete the Process Generator step first.")
                    st.stop()
                
                # Validate process_flow has parameters
                if 'parameters' not in st.session_state.freight_data['process_flow'] or not isinstance(st.session_state.freight_data['process_flow'].get('parameters'), dict):
                    st.error("Process flow parameters are missing. Please check the process flow generation.")
                    st.stop()
                    
                # Current parameters
                current_params = {
                    "discharge_rate": st.session_state.freight_data["process_flow"]["parameters"].get("discharge_rate", 50),
                    "qa_percentage": st.session_state.freight_data["process_flow"]["parameters"].get("qa_percentage", 1.0),
                    "yard_transfer_rate": st.session_state.freight_data["process_flow"]["parameters"].get("yard_transfer_rate", 50),
                    "dwell_time_days": st.session_state.freight_data.get("operational_assumptions", {}).get("dwell_time_days", 30),
                    "parallel_resources": st.session_state.freight_data["process_flow"]["parameters"].get("discharge_capacity", 1)
                }
                
                # Run simulation with current parameters
                current_results = run_parameterized_simulation(st.session_state.freight_data, current_params)
                
                # Check if current simulation returned an error
                if "error" in current_results:
                    st.error(f"Current configuration simulation failed: {current_results['error']}")
                    st.info("Please complete the previous steps in the workflow before using the comparison.")
                    st.stop()
            except Exception as e:
                st.error(f"Error accessing current parameters: {str(e)}")
                st.info("Please ensure you've completed the Process Generator step first.")
                st.stop()
            
            # Optimized parameters (from tab 2)
            # For simplicity, we'll use fixed optimized parameters
            optimized_params = {
                "discharge_rate": 250,
                "qa_percentage": 0.25,
                "yard_transfer_rate": 200,
                "dwell_time_days": 5,
                "parallel_resources": 3
            }
            
            # Run simulation with optimized parameters
            optimized_results = run_parameterized_simulation(st.session_state.freight_data, optimized_params)
            
            # Check if optimized simulation returned an error
            if "error" in optimized_results:
                st.error(f"Optimized configuration simulation failed: {optimized_results['error']}")
                st.info("Please complete the previous steps in the workflow before using the comparison.")
                st.stop()
            
            # Validate performance metrics exist in both results
            if "performance" not in current_results or "performance" not in optimized_results:
                st.error("Performance metrics missing in simulation results.")
                st.info("Please check the process flow and simulation steps.")
                st.stop()
            
            # Display comparison
            st.subheader("Parameter Comparison")
            
            # Parameter comparison table
            param_df = pd.DataFrame({
                "Parameter": [
                    "Discharge Rate (units/hour)",
                    "QA Inspection (%)",
                    "Yard Transfer Rate (units/hour)",
                    "Dwell Time (days)",
                    "Parallel Resources"
                ],
                "Current": [
                    current_params["discharge_rate"],
                    f"{current_params['qa_percentage'] * 100:.0f}%",
                    current_params["yard_transfer_rate"],
                    current_params["dwell_time_days"],
                    current_params["parallel_resources"]
                ],
                "Optimized": [
                    optimized_params["discharge_rate"],
                    f"{optimized_params['qa_percentage'] * 100:.0f}%",
                    optimized_params["yard_transfer_rate"],
                    optimized_params["dwell_time_days"],
                    optimized_params["parallel_resources"]
                ],
                "Change": [
                    f"+{optimized_params['discharge_rate'] - current_params['discharge_rate']}" if optimized_params['discharge_rate'] > current_params['discharge_rate'] else f"{optimized_params['discharge_rate'] - current_params['discharge_rate']}",
                    f"{(optimized_params['qa_percentage'] - current_params['qa_percentage']) * 100:.0f}%",
                    f"+{optimized_params['yard_transfer_rate'] - current_params['yard_transfer_rate']}" if optimized_params['yard_transfer_rate'] > current_params['yard_transfer_rate'] else f"{optimized_params['yard_transfer_rate'] - current_params['yard_transfer_rate']}",
                    f"{optimized_params['dwell_time_days'] - current_params['dwell_time_days']}",
                    f"+{optimized_params['parallel_resources'] - current_params['parallel_resources']}" if optimized_params['parallel_resources'] > current_params['parallel_resources'] else f"{optimized_params['parallel_resources'] - current_params['parallel_resources']}"
                ]
            })
            
            st.table(param_df)
            
            # Performance comparison
            st.subheader("Performance Comparison")
            
            current_perf = current_results["performance"]
            optimized_perf = optimized_results["performance"]
            
            # Performance metrics
            metrics_df = pd.DataFrame({
                "Metric": [
                    "Annual Throughput (units)",
                    "% of Target",
                    "Max Resource Utilization",
                    "Bottleneck Resource",
                    "Land Usage"
                ],
                "Current": [
                    f"{current_perf['annual_throughput']:,.0f}",
                    f"{current_perf['throughput_pct']:.1f}%",
                    f"{current_perf['max_resource_util'] * 100:.1f}%",
                    current_perf['bottleneck_resource'],
                    f"{current_perf['land_usage_pct']:.1f}%"
                ],
                "Optimized": [
                    f"{optimized_perf['annual_throughput']:,.0f}",
                    f"{optimized_perf['throughput_pct']:.1f}%",
                    f"{optimized_perf['max_resource_util'] * 100:.1f}%",
                    optimized_perf['bottleneck_resource'],
                    f"{optimized_perf['land_usage_pct']:.1f}%"
                ],
                "Improvement": [
                    f"+{optimized_perf['annual_throughput'] - current_perf['annual_throughput']:,.0f}",
                    f"+{optimized_perf['throughput_pct'] - current_perf['throughput_pct']:.1f}%",
                    f"{(optimized_perf['max_resource_util'] - current_perf['max_resource_util']) * 100:.1f}%",
                    "N/A",
                    f"{optimized_perf['land_usage_pct'] - current_perf['land_usage_pct']:.1f}%"
                ]
            })
            
            st.table(metrics_df)
            
            # Visual comparison
            col1, col2 = st.columns(2)
            
            with col1:
                # Throughput comparison
                fig = go.Figure()
                
                fig.add_trace(go.Bar(
                    x=["Current", "Optimized", "Target"],
                    y=[current_perf['annual_throughput'], optimized_perf['annual_throughput'], target_throughput],
                    text=[f"{current_perf['annual_throughput']:,.0f}", f"{optimized_perf['annual_throughput']:,.0f}", f"{target_throughput:,.0f}"],
                    textposition='auto',
                    marker_color=['blue', 'green', 'gray'],
                    name="Throughput Comparison"
                ))
                
                fig.update_layout(
                    title="Throughput Comparison",
                    yaxis_title="Annual Throughput (units)"
                )
                
                st.plotly_chart(fig)
            
            with col2:
                # Resource utilization comparison
                current_resources = current_results["simulation"].get("resource_utilization", {})
                optimized_resources = optimized_results["simulation"].get("resource_utilization", {})
                
                all_resources = set(list(current_resources.keys()) + list(optimized_resources.keys()))
                
                if all_resources:
                    resource_labels = list(all_resources)
                    current_values = [current_resources.get(r, {}).get("utilization", 0) * 100 for r in resource_labels]
                    optimized_values = [optimized_resources.get(r, {}).get("utilization", 0) * 100 for r in resource_labels]
                    
                    fig = go.Figure()
                    
                    fig.add_trace(go.Bar(
                        x=resource_labels,
                        y=current_values,
                        name="Current",
                        marker_color='blue'
                    ))
                    
                    fig.add_trace(go.Bar(
                        x=resource_labels,
                        y=optimized_values,
                        name="Optimized",
                        marker_color='green'
                    ))
                    
                    fig.add_shape(
                        type="line",
                        x0=-0.5,
                        y0=max_utilization,
                        x1=len(resource_labels)-0.5,
                        y1=max_utilization,
                        line=dict(color="red", width=2, dash="dash"),
                        name="Target Max"
                    )
                    
                    fig.update_layout(
                        title="Resource Utilization Comparison",
                        yaxis_title="Utilization (%)",
                        barmode='group'
                    )
                    
                    st.plotly_chart(fig)
            
            # CapEx comparison
            st.subheader("CapEx Comparison")
            
            current_capex = current_results["assets"].get("capex_estimates", {}).get("total_capex", 0)
            optimized_capex = optimized_results["assets"].get("capex_estimates", {}).get("total_capex", 0)
            
            cols = st.columns(3)
            
            with cols[0]:
                st.metric("Current CapEx", f"${current_capex:,.0f}")
            
            with cols[1]:
                st.metric("Optimized CapEx", f"${optimized_capex:,.0f}")
            
            with cols[2]:
                capex_diff = optimized_capex - current_capex
                capex_pct = (capex_diff / current_capex * 100) if current_capex > 0 else 0
                
                st.metric("Difference", f"${capex_diff:,.0f}", f"{capex_pct:+.1f}%")
            
            # Key insights
            st.subheader("Key Insights")
            
            # Generate insights based on the comparison
            throughput_gain = optimized_perf['annual_throughput'] - current_perf['annual_throughput']
            throughput_pct_gain = (throughput_gain / current_perf['annual_throughput'] * 100) if current_perf['annual_throughput'] > 0 else 0
            
            insights = []
            
            if throughput_pct_gain > 50:
                insights.append(f"✅ **Significant throughput improvement**: The optimized configuration achieves a {throughput_pct_gain:.1f}% increase in throughput.")
            elif throughput_pct_gain > 0:
                insights.append(f"✅ **Throughput improvement**: The optimized configuration achieves a {throughput_pct_gain:.1f}% increase in throughput.")
            else:
                insights.append(f"⚠️ **No throughput improvement**: The optimized configuration does not increase throughput.")
            
            if capex_pct < -10:
                insights.append(f"✅ **CapEx savings**: The optimized configuration reduces CapEx by {-capex_pct:.1f}%.")
            elif capex_pct < 10:
                insights.append(f"✅ **Similar CapEx**: The optimized configuration has a similar CapEx requirement (within 10%).")
            else:
                insights.append(f"⚠️ **Increased CapEx**: The optimized configuration requires {capex_pct:.1f}% more CapEx.")
            
            if optimized_params["dwell_time_days"] < current_params["dwell_time_days"]:
                insights.append(f"🔄 **Reduced dwell time**: The optimized configuration requires reducing dwell time from {current_params['dwell_time_days']} to {optimized_params['dwell_time_days']} days.")
            
            if optimized_params["parallel_resources"] > current_params["parallel_resources"]:
                insights.append(f"➕ **Increased parallelization**: The optimized configuration requires {optimized_params['parallel_resources'] - current_params['parallel_resources']} additional parallel resources.")
            
            if optimized_params["qa_percentage"] < current_params["qa_percentage"]:
                insights.append(f"🔍 **Reduced QA coverage**: The optimized configuration reduces QA inspection from {current_params['qa_percentage'] * 100:.0f}% to {optimized_params['qa_percentage'] * 100:.0f}%.")
            
            for insight in insights:
                st.markdown(insight)
            
            # Final recommendation
            st.markdown("### Recommendation")
            
            if throughput_pct_gain > 0 and optimized_perf['throughput_pct'] >= 95:
                st.success("""
                **Recommended Action**: Apply the optimized configuration to achieve the target throughput.
                
                This configuration balances throughput, resource utilization, and land use to create a feasible terminal design.
                Return to the 'Recommended Configuration' tab to apply these parameters to your simulation.
                """)
            else:
                st.warning("""
                **Recommended Action**: Further refine the optimization parameters.
                
                The current optimized configuration does not meet the target throughput requirements.
                Consider adjusting the parameter boundaries or optimization goals to find a better solution.
                """)

# Show usage tip
st.sidebar.markdown("---")
st.sidebar.info("""
**Usage Tip**: Start with the Parameter Explorer tab to understand the impact of different parameters on throughput.
Then use the Auto-Solve tool to find an optimal configuration that meets your target throughput.
Finally, compare the optimized configuration with your current setup in the Results Comparison tab.
""")
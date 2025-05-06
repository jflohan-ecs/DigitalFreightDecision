import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import time
from utils.simulation import run_freight_simulation

st.set_page_config(
    page_title="Simulation - DFEDT",
    page_icon="⚙️",
    layout="wide"
)

st.title("⚙️ Discrete Event Simulation")
st.markdown("This page runs a SimPy-based discrete event simulation of your freight process to identify bottlenecks, throughput, and asset utilization.")

# Check if necessary data is available
if 'freight_data' not in st.session_state or not st.session_state.freight_data["freight_type"]:
    st.warning("Please complete the Input Form first.")
    st.stop()

if 'process_flow' not in st.session_state or not st.session_state.process_flow:
    st.warning("Please generate a process flow first.")
    st.stop()

# Simulation parameters section
st.subheader("Simulation Parameters")

# Sidebar for simulation parameters
with st.form("simulation_parameters"):
    col1, col2, col3 = st.columns(3)
    
    with col1:
        sim_days = st.number_input("Simulation Duration (days)", 
                                 min_value=7, max_value=365, value=30)
        random_seed = st.number_input("Random Seed", 
                                     min_value=1, max_value=9999, value=42)
    
    with col2:
        # Add vessel-specific parameters from the freight data
        vessel_size = st.number_input("Vessel Size (units/TEU)", 
                                    min_value=10, max_value=20000, 
                                    value=st.session_state.freight_data["vessel_profile"]["vessel_size"])
        visits_per_week = st.number_input("Vessel Visits per Week", 
                                        min_value=0.1, max_value=50.0, step=0.1, 
                                        value=st.session_state.freight_data["vessel_profile"]["visits_per_week"])
    
    with col3:
        # Additional simulation parameters
        discharge_rate = st.number_input("Discharge Rate (units/hour)", 
                                      min_value=1, max_value=500, 
                                      value=st.session_state.freight_data["vessel_profile"]["discharge_units_per_hour"])
        qa_percentage = st.slider("QA Inspection Percentage", 
                                min_value=0, max_value=100, 
                                value=st.session_state.freight_data["operational_assumptions"]["qa_percentage"])
    
    # Update parameters in the process flow
    process_flow = st.session_state.process_flow.copy()
    process_flow["parameters"]["vessel_size"] = vessel_size
    process_flow["parameters"]["visits_per_week"] = visits_per_week
    process_flow["parameters"]["discharge_units_per_hour"] = discharge_rate
    process_flow["parameters"]["qa_percentage"] = qa_percentage
    
    # Run simulation button
    run_simulation = st.form_submit_button("Run Simulation")

# Progress indicator
if run_simulation:
    with st.spinner("Running discrete event simulation..."):
        # Add a progress bar
        progress_bar = st.progress(0)
        
        # Simulate progress steps
        for i in range(100):
            time.sleep(0.03)  # Simulate computation time
            progress_bar.progress(i + 1)
        
        # Run the actual simulation
        try:
            simulation_results = run_freight_simulation(
                process_flow, 
                sim_days=sim_days, 
                random_seed=random_seed
            )
            # Store results in session state only if simulation succeeds
            st.session_state.simulation_results = simulation_results
            st.success("Simulation completed successfully!")
        except Exception as e:
            st.error(f"Simulation failed: {str(e)}")
            # Try to provide a more detailed error message for easier debugging
            import traceback
            st.code(traceback.format_exc(), language="python")
            st.warning("Please fix the errors and try again.")
        


# Display simulation results if available
if 'simulation_results' in st.session_state and st.session_state.simulation_results:
    results = st.session_state.simulation_results
    
    # Overview metrics
    st.subheader("Simulation Results Overview")
    
    # Create 3 columns for KPIs
    kpi1, kpi2, kpi3 = st.columns(3)
    
    with kpi1:
        st.metric(
            label="Daily Throughput (units)",
            value=f"{results['throughput_per_day']:.0f}"
        )
        
    with kpi2:
        st.metric(
            label="Avg. Cycle Time",
            value=f"{results['avg_cycle_time_hours']:.1f} hours"
        )
        
    with kpi3:
        # Calculate annual throughput based on daily rate scaled to annual
        # The current way of calculating is incorrect because it doesn't account for vessel schedule
        # Daily throughput * 365 days = incorrect annual throughput
        
        # Use vessel size and weekly visits for more accurate projections
        vessel_size = process_flow["parameters"].get("vessel_size", 1000)
        visits_per_week = process_flow["parameters"].get("visits_per_week", 1)
        
        # Calculate theoretical annual throughput based on vessel arrivals
        theoretical_annual = vessel_size * visits_per_week * 52
        
        # Calculate how much of the theoretical throughput can actually be processed based on simulation results
        # Scale the simulation result (which is for sim_days) to a full year
        completion_rate = results.get("completion_rate", 1.0)  # Default to 100% if not available
        
        # Use the completion rate to adjust the theoretical throughput
        annual_throughput = theoretical_annual * completion_rate
        
        # Print debug information
        print(f"DEBUG - Daily throughput from simulation: {results['throughput_per_day']:.2f} units/day")
        print(f"DEBUG - Naive annual calculation (daily * 365): {results['throughput_per_day'] * 365:.0f} units")
        print(f"DEBUG - Vessel size: {vessel_size} units")
        print(f"DEBUG - Visits per week: {visits_per_week}")
        print(f"DEBUG - Theoretical annual throughput: {theoretical_annual} units")
        print(f"DEBUG - Completion rate: {completion_rate:.2%}")
        print(f"DEBUG - Adjusted annual throughput: {annual_throughput:.0f} units")
        st.metric(
            label="Projected Annual Throughput",
            value=f"{annual_throughput:,.0f} units"
        )
    
    # Create two columns for detailed results
    col1, col2 = st.columns(2)
    
    with col1:
        # Bottlenecks analysis
        st.subheader("Bottleneck Analysis")
        
        if results['bottlenecks']:
            bottleneck_df = pd.DataFrame(results['bottlenecks'])
            bottleneck_df.columns = ["Process ID", "Process Name", "Avg. Wait Time (hours)"]
            st.table(bottleneck_df)
            
            # Create a bar chart of bottlenecks
            fig, ax = plt.subplots(figsize=(8, 4))
            ax.barh(bottleneck_df["Process Name"], bottleneck_df["Avg. Wait Time (hours)"], color='orange')
            ax.set_xlabel("Average Wait Time (hours)")
            ax.set_ylabel("Process Step")
            ax.set_title("Bottlenecks by Average Wait Time")
            plt.tight_layout()
            st.pyplot(fig)
        else:
            st.info("No significant bottlenecks detected in the simulation.")
    
    with col2:
        # Resource utilization
        st.subheader("Resource Utilization")
        
        utilization_df = pd.DataFrame(results['utilization'])
        utilization_df.columns = ["Process ID", "Process Name", "Utilization (%)"]
        st.table(utilization_df)
        
        # Create a bar chart of utilization
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.barh(utilization_df["Process Name"], utilization_df["Utilization (%)"], color='blue')
        ax.set_xlabel("Utilization (%)")
        ax.set_ylabel("Process Step")
        ax.set_title("Resource Utilization by Process Step")
        ax.set_xlim(0, 100)
        plt.tight_layout()
        st.pyplot(fig)
    
    # Queue lengths
    st.subheader("Maximum Queue Lengths")
    
    queue_df = pd.DataFrame(results['max_queue_lengths'])
    queue_df.columns = ["Process ID", "Process Name", "Max Queue Length"]
    
    # Sort by max queue
    queue_df = queue_df.sort_values("Max Queue Length", ascending=False)
    
    # Create a bar chart of queue lengths
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(queue_df["Process Name"], queue_df["Max Queue Length"], color='purple')
    ax.set_xlabel("Process Step")
    ax.set_ylabel("Maximum Queue Length (units)")
    ax.set_title("Maximum Queue Lengths by Process Step")
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    st.pyplot(fig)
    
    # Storage requirements
    st.subheader("Peak Storage Requirements")
    
    if 'peak_storage_units' in results:
        peak_units = results['peak_storage_units']
        
        # Calculate space requirements
        if st.session_state.freight_data["freight_type"] == "Container":
            unit_space = process_flow["parameters"]["unit_size_sqm"] * process_flow["parameters"]["spacing_factor"] / process_flow["parameters"]["stacking_height"]
            space_required = peak_units * unit_space
        elif st.session_state.freight_data["freight_type"] == "Bulk":
            # For bulk, convert to tonnage
            space_required = peak_units / process_flow["parameters"]["unit_density_tonnes_per_sqm"]
        else:
            unit_space = process_flow["parameters"]["unit_size_sqm"] * process_flow["parameters"]["spacing_factor"]
            space_required = peak_units * unit_space
        
        # Create 2 columns for storage KPIs
        store1, store2 = st.columns(2)
        
        with store1:
            st.metric(
                label="Peak Storage (units)",
                value=f"{peak_units:,}"
            )
            
        with store2:
            st.metric(
                label="Space Required (sqm)",
                value=f"{space_required:,.0f}"
            )
        
        # Update the asset calculations in session state
        if 'asset_calculations' not in st.session_state:
            st.session_state.asset_calculations = {}
        
        st.session_state.asset_calculations['peak_storage_units'] = peak_units
        st.session_state.asset_calculations['space_required_sqm'] = space_required
        st.session_state.asset_calculations['throughput_per_day'] = results['throughput_per_day']
        st.session_state.asset_calculations['annual_throughput'] = annual_throughput
    else:
        st.info("Peak storage data not available from the simulation.")
    
    # Capacity analysis
    st.subheader("Capacity Analysis")
    
    # Compare simulated throughput with expected throughput
    expected_annual = st.session_state.freight_data["commercial_scenario"]["expected_annual_throughput"]
    simulated_annual = annual_throughput
    
    capacity_percentage = (simulated_annual / expected_annual) * 100 if expected_annual > 0 else 0
    
    capacity_status = "✅ Sufficient" if capacity_percentage >= 100 else "❌ Insufficient"
    
    st.markdown(f"""
    ### Throughput Capacity: {capacity_status}
    
    - **Expected Annual Throughput**: {expected_annual:,} units
    - **Simulated Annual Throughput**: {simulated_annual:,.0f} units
    - **Capacity Percentage**: {capacity_percentage:.1f}%
    """)
    
    # Create a gauge chart for capacity
    fig, ax = plt.subplots(figsize=(8, 4), subplot_kw=dict(polar=True))
    
    # Set the gauge properties
    gauge_min = 0
    gauge_max = 150
    gauge_value = min(capacity_percentage, gauge_max)
    
    # Determine the color based on capacity
    if capacity_percentage < 70:
        color = 'red'
    elif capacity_percentage < 100:
        color = 'orange'
    else:
        color = 'green'
    
    # Plot the gauge
    theta = np.linspace(np.pi/2, -np.pi/2, 100)
    r = np.ones_like(theta)
    ax.plot(theta, r, color='lightgray', lw=2)
    
    value_theta = np.pi/2 - (gauge_value / gauge_max) * np.pi
    ax.plot([np.pi/2, value_theta], [0, 0.9], color=color, lw=3)
    
    # Add gauge labels
    ax.text(np.pi/2, 0.5, '0%', ha='center', va='center', fontsize=12)
    ax.text(0, 0.5, '75%', ha='center', va='center', fontsize=12)
    ax.text(-np.pi/2, 0.5, '150%', ha='center', va='center', fontsize=12)
    
    # Add the value in the center
    ax.text(0, -0.2, f"{capacity_percentage:.1f}%", ha='center', va='center', fontsize=16, fontweight='bold')
    ax.text(0, -0.4, "Capacity", ha='center', va='center', fontsize=12)
    
    # Configure the chart
    ax.set_ylim(0, 1)
    ax.set_axis_off()
    
    st.pyplot(fig)
    
    # Provide recommendations based on simulation results
    st.subheader("Recommendations")
    
    recommendations = []
    
    # Capacity recommendations
    if capacity_percentage < 70:
        recommendations.append("❗ **Critical Capacity Issue**: The current configuration can't meet the expected throughput. Consider increasing discharge rate or adding more resources.")
    elif capacity_percentage < 100:
        recommendations.append("⚠️ **Capacity Warning**: The system is operating below expected throughput requirements. Review bottlenecks and consider process improvements.")
    else:
        recommendations.append("✅ **Sufficient Capacity**: The simulated system can handle the expected throughput volumes.")
    
    # Bottleneck recommendations
    if results['bottlenecks']:
        top_bottleneck = results['bottlenecks'][0]
        recommendations.append(f"🔍 **Key Bottleneck**: '{top_bottleneck['node_name']}' is causing significant delays. Consider adding capacity to this process.")
    
    # Storage recommendations
    if 'peak_storage_units' in results:
        available_space = st.session_state.freight_data["site_constraints"]["land_available_sqm"]
        # Make sure space_required is defined before using it
        space_req = 0
        if st.session_state.freight_data["freight_type"] == "Container":
            unit_space = process_flow["parameters"]["unit_size_sqm"] * process_flow["parameters"]["spacing_factor"] / process_flow["parameters"]["stacking_height"]
            space_req = peak_units * unit_space
        elif st.session_state.freight_data["freight_type"] == "Bulk":
            # For bulk, convert to tonnage
            space_req = peak_units / process_flow["parameters"]["unit_density_tonnes_per_sqm"]
        else:
            unit_space = process_flow["parameters"]["unit_size_sqm"] * process_flow["parameters"]["spacing_factor"]
            space_req = peak_units * unit_space
            
        if space_req > available_space:
            recommendations.append(f"⚠️ **Storage Constraint**: Peak storage requires {space_req:,.0f} sqm but only {available_space:,} sqm is available. Consider reducing dwell time or expanding storage area.")
    
    # Utilization recommendations
    high_utilization = [u for u in results['utilization'] if u['utilization_percentage'] > 85]
    if high_utilization:
        high_util_names = ", ".join([f"'{u['node_name']}'" for u in high_utilization])
        recommendations.append(f"⚙️ **High Utilization**: {high_util_names} {'is' if len(high_utilization) == 1 else 'are'} operating at high utilization. Consider adding redundancy to avoid operational risks.")
    
    for rec in recommendations:
        st.markdown(rec)
    
    # Next steps
    st.markdown("---")
    st.markdown("👉 **Next Step**: Proceed to the Asset Calculator to generate detailed space requirements and CapEx estimates based on simulation results.")
else:
    st.info("Run a simulation to see results here.")

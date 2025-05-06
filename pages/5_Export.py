import streamlit as st
import pandas as pd
import io
import base64
from datetime import datetime
from utils.export_utils import generate_pdf_report, generate_excel_report
from utils.visualization import (
    create_process_flow_diagram,
    create_bottleneck_chart,
    create_utilization_chart,
    create_capex_breakdown_pie,
    image_to_base64
)

st.set_page_config(
    page_title="Export Results - DFEDT",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Export Results")
st.markdown("Download your analysis results as PDF or Excel reports.")

# Check if necessary data is available
if 'freight_data' not in st.session_state or not st.session_state.freight_data["freight_type"]:
    st.warning("Please complete the Input Form first.")
    st.stop()

if 'process_flow' not in st.session_state or not st.session_state.process_flow:
    st.warning("Please generate a process flow first.")
    st.stop()

if 'simulation_results' not in st.session_state or not st.session_state.simulation_results:
    st.warning("Please run a simulation first to generate outputs for export.")
    st.stop()

if 'asset_calculations' not in st.session_state or not st.session_state.asset_calculations:
    st.warning("Please complete the asset calculations before exporting.")
    st.stop()

# Overview section
st.subheader("Export Options")
st.markdown("""
Choose the export format that best suits your needs:

- **PDF Report**: A comprehensive report with visualizations, data tables, and recommendations.
- **Excel Workbook**: Detailed data tables with all calculations for further analysis.

Both formats include all the analysis results from your input data.
""")

# Create columns for export options
col1, col2 = st.columns(2)

with col1:
    st.markdown("### PDF Report")
    st.markdown("""
    The PDF report includes:
    - Project summary and input parameters
    - Process flow diagram
    - Simulation results with bottleneck analysis
    - Asset requirement calculations
    - CapEx breakdown and recommendations
    """)
    
    # PDF export button
    if st.button("Generate PDF Report", type="primary"):
        with st.spinner("Generating PDF report..."):
            # Generate PDF report
            pdf_data = generate_pdf_report(
                st.session_state.freight_data,
                st.session_state.process_flow,
                st.session_state.simulation_results,
                st.session_state.asset_calculations
            )
            
            # Create download link
            b64_pdf = base64.b64encode(pdf_data).decode()
            current_date = datetime.now().strftime("%Y%m%d")
            filename = f"DFEDT_Report_{st.session_state.freight_data['freight_type']}_{current_date}.pdf"
            href = f'<a href="data:application/octet-stream;base64,{b64_pdf}" download="{filename}">Download PDF Report</a>'
            
            st.success("PDF Report generated successfully!")
            st.markdown(href, unsafe_allow_html=True)

with col2:
    st.markdown("### Excel Workbook")
    st.markdown("""
    The Excel workbook includes:
    - Summary sheet with key parameters
    - Process flow details
    - Detailed simulation results data
    - Yard requirement calculations
    - Equipment list with quantities and costs
    - CapEx breakdown with detailed cost items
    """)
    
    # Excel export button
    if st.button("Generate Excel Workbook", type="primary"):
        with st.spinner("Generating Excel workbook..."):
            # Generate Excel report
            excel_data = generate_excel_report(
                st.session_state.freight_data,
                st.session_state.process_flow,
                st.session_state.simulation_results,
                st.session_state.asset_calculations
            )
            
            # Create download link
            b64_excel = base64.b64encode(excel_data).decode()
            current_date = datetime.now().strftime("%Y%m%d")
            filename = f"DFEDT_Data_{st.session_state.freight_data['freight_type']}_{current_date}.xlsx"
            href = f'<a href="data:application/octet-stream;base64,{b64_excel}" download="{filename}">Download Excel Workbook</a>'
            
            st.success("Excel Workbook generated successfully!")
            st.markdown(href, unsafe_allow_html=True)

# Preview section
st.subheader("Report Preview")

# Generate preview visualizations
with st.spinner("Generating preview..."):
    # Process flow diagram
    process_diagram = create_process_flow_diagram(st.session_state.process_flow)
    process_diagram_b64 = image_to_base64(process_diagram)
    
    # Bottleneck chart
    bottleneck_chart = create_bottleneck_chart(st.session_state.simulation_results.get('bottlenecks', []))
    bottleneck_chart_b64 = image_to_base64(bottleneck_chart)
    
    # CapEx breakdown chart - safely get it if available
    capex_chart_b64 = None
    if 'asset_calculations' in st.session_state and isinstance(st.session_state.asset_calculations, dict) and 'capex_estimates' in st.session_state.asset_calculations:
        try:
            capex_chart = create_capex_breakdown_pie(st.session_state.asset_calculations['capex_estimates'])
            capex_chart_b64 = image_to_base64(capex_chart)
        except Exception as e:
            st.warning(f"Could not generate CapEx chart: {str(e)}")

# Create tabs for different sections of the report
tab1, tab2, tab3, tab4 = st.tabs(["Process Flow", "Simulation Results", "Asset Requirements", "Report Summary"])

with tab1:
    st.markdown("### Process Flow Diagram")
    st.markdown(f'<img src="data:image/png;base64,{process_diagram_b64}" width="100%">', unsafe_allow_html=True)
    
    # Process step details
    st.markdown("### Process Step Details")
    
    # Create a table of process steps
    process_data = []
    for node in st.session_state.process_flow["nodes"]:
        # Initialize default values
        time_display = "N/A"
        
        # Only process time if the key exists
        if "time" in node:
            # Calculate time if it's an expression
            if isinstance(node["time"], str):
                try:
                    time_value = eval(node["time"], {}, st.session_state.process_flow["parameters"])
                except:
                    time_value = node["time"]  # Keep as string if can't evaluate
            else:
                time_value = node["time"]
            
            # Format time for display
            if time_value and time_value != 0:
                time_display = f"{time_value:.2f} hours"
        
        # Add node details to the table
        process_data.append({
            "Step": node.get("name", "Unknown"),
            "Type": node.get("type", "process").capitalize(),
            "Processing Time": time_display
        })
    
    st.table(pd.DataFrame(process_data))

with tab2:
    st.markdown("### Simulation Results")
    
    # Summary metrics
    sim_results = st.session_state.simulation_results
    annual_throughput = sim_results.get('throughput_per_day', 0) * 365
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Daily Throughput", f"{sim_results.get('throughput_per_day', 0):.1f} units")
    with col2:
        st.metric("Average Cycle Time", f"{sim_results.get('avg_cycle_time_hours', 0):.1f} hours")
    with col3:
        st.metric("Annual Throughput", f"{annual_throughput:,.0f} units")
    
    # Bottleneck analysis
    st.markdown("### Bottleneck Analysis")
    st.markdown(f'<img src="data:image/png;base64,{bottleneck_chart_b64}" width="100%">', unsafe_allow_html=True)
    
    # Utilization data
    st.markdown("### Resource Utilization")
    
    if sim_results.get('utilization', []):
        utilization_data = []
        for u in sim_results['utilization']:
            utilization_data.append({
                "Process": u["node_name"],
                "Utilization": f"{u['utilization_percentage']:.1f}%"
            })
        
        st.table(pd.DataFrame(utilization_data))
    else:
        st.info("No utilization data available.")

with tab3:
    st.markdown("### Asset Requirements Summary")
    
    asset_calc = st.session_state.asset_calculations
    
    # Yard requirements - check if they exist first
    col1, col2 = st.columns(2)
    
    # Check for yard requirements data availability
    has_yard_data = 'yard_requirements' in asset_calc and 'total_space_required_with_margin_sqm' in asset_calc.get('yard_requirements', {})
    has_peak_storage = 'peak_storage_units' in asset_calc
    
    with col1:
        if has_yard_data:
            st.metric("Total Area Required", f"{asset_calc['yard_requirements']['total_space_required_with_margin_sqm']:,.0f} sqm")
        else:
            st.warning("Total area data not available")
    
    with col2:
        if has_peak_storage:
            st.metric("Peak Storage", f"{asset_calc['peak_storage_units']:,} units")
        else:
            st.warning("Peak storage data not available")
    
    # CapEx chart - only display if available
    st.markdown("### CapEx Breakdown")
    if capex_chart_b64:
        st.markdown(f'<img src="data:image/png;base64,{capex_chart_b64}" width="80%">', unsafe_allow_html=True)
    else:
        st.warning("CapEx breakdown chart is not available. Please complete the Asset Calculator step first.")
    
    # Equipment summary
    st.markdown("### Key Equipment Requirements")
    
    # Check if equipment requirements exist
    has_equipment = 'equipment_requirements' in asset_calc and isinstance(asset_calc.get('equipment_requirements', {}), dict)
    
    if has_equipment:
        equipment_data = []
        try:
            for category in ["handling_equipment", "inspection_equipment"]:
                if category in asset_calc['equipment_requirements']:
                    for item in asset_calc['equipment_requirements'][category]:
                        equipment_data.append({
                            "Equipment": item.get("equipment_type", "Unknown"),
                            "Quantity": item.get("quantity", 0),
                            "Total Cost": f"${item.get('total_cost', 0):,}"
                        })
            
            if equipment_data:
                st.table(pd.DataFrame(equipment_data))
            else:
                st.warning("No equipment data available")
        except Exception as e:
            st.error(f"Error processing equipment data: {str(e)}")
    else:
        st.warning("Equipment requirements data not available. Please complete the Asset Calculator step first.")

with tab4:
    st.markdown("### Report Summary")
    
    # Project overview - safely display information that might be missing
    # First let's prepare the markdown with common elements
    terminal_analysis = f"""
    #### {st.session_state.freight_data['freight_type']} Terminal Analysis
    
    This analysis has evaluated the operational, spatial, and financial requirements for a 
    {st.session_state.freight_data['freight_type']} terminal with the following characteristics:
    
    - **Annual Throughput Target**: {st.session_state.freight_data['commercial_scenario']['expected_annual_throughput']:,} units
    - **Simulated Annual Throughput**: {annual_throughput:,.0f} units
    - **Vessel Profile**: {st.session_state.freight_data['vessel_profile']['vessel_size']} units, {st.session_state.freight_data['vessel_profile']['visits_per_week']} visits/week
    - **Dwell Time**: {st.session_state.freight_data['operational_assumptions']['dwell_time_days']} days
    
    #### Key Findings:
    """
    
    # Add land requirement if available
    if 'yard_requirements' in asset_calc and 'total_space_required_with_margin_sqm' in asset_calc.get('yard_requirements', {}):
        terminal_analysis += f"""
    - **Land Requirement**: {asset_calc['yard_requirements']['total_space_required_with_margin_sqm']:,.0f} sqm
    """
    
    # Check if capex estimates are available
    has_capex = 'capex_estimates' in asset_calc and 'total_capex' in asset_calc['capex_estimates']
    
    if has_capex:
        # Add CapEx information if available
        terminal_analysis += f"""
    - **Total CapEx Estimate**: ${asset_calc['capex_estimates']['total_capex']:,.0f}
    - **CapEx per Annual Unit**: ${asset_calc['capex_estimates']['total_capex'] / annual_throughput:.2f}
        """
    
    # Display the analysis
    st.markdown(terminal_analysis)
    
    # Recommendations
    st.markdown("#### Key Recommendations:")
    
    # Generate recommendations based on analysis
    recommendations = []
    
    # Capacity recommendations
    expected_throughput = st.session_state.freight_data['commercial_scenario']['expected_annual_throughput']
    capacity_percentage = (annual_throughput / expected_throughput) * 100 if expected_throughput > 0 else 0
    
    if capacity_percentage < 70:
        recommendations.append("⚠️ **Critical Capacity Issue**: The current configuration can't meet the expected throughput.")
    elif capacity_percentage < 100:
        recommendations.append("⚠️ **Capacity Warning**: The system is operating below expected throughput requirements.")
    else:
        recommendations.append("✅ **Sufficient Capacity**: The simulated system can handle the expected throughput volumes.")
    
    # Bottleneck recommendations
    if sim_results.get('bottlenecks', []):
        top_bottleneck = sim_results['bottlenecks'][0]
        recommendations.append(f"🔍 **Key Bottleneck**: '{top_bottleneck['node_name']}' is causing significant delays.")
    
    # Land recommendations - only add if we have the yard requirements
    if 'yard_requirements' in asset_calc and 'total_space_required_with_margin_sqm' in asset_calc.get('yard_requirements', {}):
        available_land = st.session_state.freight_data["site_constraints"]["land_available_sqm"]
        required_land = asset_calc['yard_requirements']['total_space_required_with_margin_sqm']
        
        if required_land > available_land:
            recommendations.append(f"⚠️ **Land Constraint**: Required space ({required_land:,.0f} sqm) exceeds available land ({available_land:,} sqm).")
    
    # Display recommendations
    for rec in recommendations:
        st.markdown(f"- {rec}")
    
    # Download reminder
    st.info("Use the buttons above to download the complete reports with detailed analysis and recommendations.")

# Help section
with st.expander("Need Help?"):
    st.markdown("""
    ### How to Use the Export Page
    
    1. **Generate Reports**: Click on either the "Generate PDF Report" or "Generate Excel Workbook" button to create your reports.
    
    2. **Download Files**: After generation, a download link will appear. Click it to download the file to your computer.
    
    3. **Report Preview**: The tabs above provide a preview of what's included in your reports. This helps you verify the content before downloading.
    
    ### Sharing Reports
    
    - The PDF report is best for presentations and sharing with stakeholders who need a complete overview.
    - The Excel workbook is ideal for technical teams who want to work with the raw data or make additional calculations.
    
    ### Troubleshooting
    
    - If the download links don't work, try using a different browser.
    - For very large datasets, the report generation might take a bit longer.
    """)

# Footer
st.markdown("---")
st.markdown("Digital Front-End Decision Tool (DFEDT) for Freight Logistics Planning")

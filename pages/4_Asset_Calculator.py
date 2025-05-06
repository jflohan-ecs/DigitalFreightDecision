import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
from utils.asset_calculator import generate_asset_calculations

st.set_page_config(
    page_title="Asset Calculator - DFEDT",
    page_icon="💰",
    layout="wide"
)

st.title("💰 Asset Calculator")
st.markdown("Generate spatial requirements, equipment needs, and CapEx estimates based on simulation results.")

# Check if necessary data is available
if 'freight_data' not in st.session_state or not st.session_state.freight_data["freight_type"]:
    st.warning("Please complete the Input Form first.")
    st.stop()

if 'simulation_results' not in st.session_state or not st.session_state.simulation_results:
    st.warning("Please run a simulation first to generate asset calculations.")
    st.stop()

# Run asset calculations if not already done
if 'asset_calculations' not in st.session_state or not st.session_state.asset_calculations:
    with st.spinner("Generating asset calculations..."):
        # Merge freight data with process flow
        freight_data_for_calc = st.session_state.freight_data.copy()
        freight_data_for_calc["process_flow"] = st.session_state.process_flow
        
        # Generate calculations
        st.session_state.asset_calculations = generate_asset_calculations(
            freight_data_for_calc,
            st.session_state.simulation_results
        )
        
        st.success("Asset calculations completed successfully!")

# Display asset calculations
calculations = st.session_state.asset_calculations

# Overview KPIs
st.subheader("Asset Requirements Overview")

kpi1, kpi2, kpi3 = st.columns(3)

with kpi1:
    # Safely access yard requirements data with fallbacks
    if 'yard_requirements' in calculations and 'total_space_required_with_margin_sqm' in calculations['yard_requirements']:
        total_area = calculations['yard_requirements']['total_space_required_with_margin_sqm']
    else:
        # Fallback calculation if yard requirements aren't properly calculated
        space_required = calculations.get('space_required_sqm', 0)
        total_area = space_required * 1.2  # Apply 20% margin
    
    st.metric(
        label="Total Area Required (sqm)",
        value=f"{total_area:,.0f}"
    )
    
with kpi2:
    # Safely access CapEx data with fallbacks
    if 'capex_estimates' in calculations and 'total_capex' in calculations['capex_estimates']:
        total_capex = calculations['capex_estimates']['total_capex']
    else:
        # Fallback calculation if capex estimates aren't properly calculated
        # Rough estimate of $500 per sqm
        total_capex = total_area * 500 if 'total_area' in locals() else 0
    
    st.metric(
        label="Total CapEx Estimate",
        value=f"${total_capex:,.0f}"
    )
    
with kpi3:
    # Safely access equipment data with fallbacks
    if 'equipment_requirements' in calculations and 'total_equipment_count' in calculations['equipment_requirements']:
        equip_count = calculations['equipment_requirements']['total_equipment_count']
    else:
        # Fallback if equipment count isn't properly calculated
        equip_count = 0
    
    st.metric(
        label="Equipment Count",
        value=f"{equip_count}"
    )

# Detailed sections with tabs
tab1, tab2, tab3 = st.tabs(["Yard Requirements", "Equipment Requirements", "CapEx Breakdown"])

with tab1:
    st.subheader("Yard Space Requirements")
    
    # Check if yard requirements are available
    if 'yard_requirements' in calculations and isinstance(calculations['yard_requirements'], dict):
        # Create detailed yard requirement table
        yard_df = pd.DataFrame({
            "Area Type": [
                "Effective Storage Area",
                "Circulation Area",
                "Operational Area",
                "Total (without margin)",
                "Total (with margin)"
            ],
            "Area (sqm)": [
                f"{calculations['yard_requirements'].get('effective_storage_area_sqm', 0):,.0f}",
                f"{calculations['yard_requirements'].get('circulation_area_sqm', 0):,.0f}",
                f"{calculations['yard_requirements'].get('operational_area_sqm', 0):,.0f}",
                f"{calculations['yard_requirements'].get('total_space_required_sqm', 0):,.0f}",
                f"{calculations['yard_requirements'].get('total_space_required_with_margin_sqm', 0):,.0f}"
            ],
            "Percentage": [
                f"{calculations['yard_requirements'].get('effective_storage_area_sqm', 0) / max(1, calculations['yard_requirements'].get('total_space_required_sqm', 1)) * 100:.1f}%",
                f"{calculations['yard_requirements'].get('circulation_area_sqm', 0) / max(1, calculations['yard_requirements'].get('total_space_required_sqm', 1)) * 100:.1f}%",
                f"{calculations['yard_requirements'].get('operational_area_sqm', 0) / max(1, calculations['yard_requirements'].get('total_space_required_sqm', 1)) * 100:.1f}%",
                "100%",
                f"{calculations['yard_requirements'].get('total_space_required_with_margin_sqm', 0) / max(1, calculations['yard_requirements'].get('total_space_required_sqm', 1)) * 100:.1f}%"
            ]
        })
    else:
        # If yard requirements data is missing, create a simple placeholder table
        st.warning("Yard requirements details are not available. Only showing summary data.")
        yard_df = pd.DataFrame({
            "Area Type": ["Total Estimated Area"],
            "Area (sqm)": [f"{total_area:,.0f}"],
            "Percentage": ["100%"]
        })
    
    st.table(yard_df)
    
    # Create pie chart for yard breakdown if yard requirements are available
    if 'yard_requirements' in calculations and isinstance(calculations['yard_requirements'], dict):
        area_labels = ["Storage", "Circulation", "Operational"]
        area_values = [
            calculations['yard_requirements'].get('effective_storage_area_sqm', 0),
            calculations['yard_requirements'].get('circulation_area_sqm', 0),
            calculations['yard_requirements'].get('operational_area_sqm', 0)
        ]
        
        # Only show pie chart if there are non-zero values
        if sum(area_values) > 0:
            fig = go.Figure(data=[go.Pie(
                labels=area_labels,
                values=area_values,
                hole=.4,
                marker_colors=['#2E86C1', '#3498DB', '#85C1E9']
            )])
            
            fig.update_layout(
                title_text="Yard Area Breakdown",
                annotations=[dict(text=f"{sum(area_values):,.0f} sqm", x=0.5, y=0.5, font_size=15, showarrow=False)]
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Yard area breakdown is not available.")
    else:
        st.info("Yard area breakdown is not available.")
    
    # Compare with available land if yard requirements are available
    if 'yard_requirements' in calculations and isinstance(calculations['yard_requirements'], dict):
        available_land = st.session_state.freight_data["site_constraints"]["land_available_sqm"]
        required_land = calculations['yard_requirements'].get('total_space_required_with_margin_sqm', 0)
        
        st.subheader("Land Availability Analysis")
        
        land_col1, land_col2 = st.columns(2)
        
        with land_col1:
            # Create a gauge chart for land usage
            land_usage_pct = min(100, required_land / available_land * 100) if available_land > 0 else 100
            
            fig = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = land_usage_pct,
                title = {'text': "Land Usage (%)"},
                gauge = {
                    'axis': {'range': [None, 100]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 60], 'color': "lightgreen"},
                        {'range': [60, 80], 'color': "yellow"},
                        {'range': [80, 100], 'color': "lightcoral"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 100
                    }
                }
            ))
            
            st.plotly_chart(fig, use_container_width=True)
        
        with land_col2:
            st.markdown("### Land Requirements vs. Availability")
            
            land_comparison = pd.DataFrame({
                "Item": ["Available Land", "Required Land", "Surplus/Deficit"],
                "Area (sqm)": [
                    f"{available_land:,.0f}",
                    f"{required_land:,.0f}",
                    f"{available_land - required_land:,.0f}"
                ]
            })
            
            st.table(land_comparison)
            
            if required_land > available_land:
                st.warning(f"⚠️ Land shortage: You need {required_land - available_land:,.0f} sqm more land than available.")
            else:
                st.success(f"✅ Sufficient land: You have a surplus of {available_land - required_land:,.0f} sqm.")
    else:
        st.info("Land availability analysis requires yard requirements data which is currently unavailable.")
    
    # Specific yard details based on freight type
    if 'yard_requirements' in calculations and isinstance(calculations['yard_requirements'], dict) and 'details' in calculations['yard_requirements']:
        st.subheader(f"Detailed {st.session_state.freight_data['freight_type']} Yard Specifications")
        
        # Format details based on freight type
        freight_type = st.session_state.freight_data['freight_type']
        details = calculations['yard_requirements']['details']
        
        if freight_type == "Container":
            st.markdown(f"""
            - **TEU Capacity**: {details.get('teu_capacity', 0):,} TEU
            - **Ground Slots**: {details.get('ground_slots', 0):,}
            - **Stacking Height**: {details.get('stacking_height', 0)} high
            - **Storage Density**: {details.get('teu_per_sqm', 0):.2f} TEU per sqm
            """)
        elif freight_type == "Bulk":
            st.markdown(f"""
            - **Storage Capacity**: {details.get('tonnage_capacity', 0):,} tonnes
            - **Stockpile Height**: {details.get('stockpile_height_m', 0)} meters
            - **Storage Density**: {details.get('tonnes_per_sqm', 0):.2f} tonnes per sqm
            """)
        else:
            st.markdown(f"""
            - **Unit Capacity**: {details.get('unit_capacity', 0):,} units
            - **Space per Unit**: {details.get('space_per_unit_sqm', 0):.2f} sqm per unit
            """)
    else:
        st.info("Detailed yard specifications are not available.")

with tab2:
    st.subheader("Equipment Requirements")
    
    # Check if equipment requirements exist
    if 'equipment_requirements' in calculations and isinstance(calculations['equipment_requirements'], dict):
        # Create equipment tables
        equipment_cats = ["handling_equipment", "inspection_equipment", "terminal_infrastructure"]
        
        for i, category in enumerate(equipment_cats):
            if category in calculations['equipment_requirements'] and calculations['equipment_requirements'][category]:
                st.markdown(f"#### {category.replace('_', ' ').title()}")
                
                # Create DataFrame for equipment
                equip_data = []
                for item in calculations['equipment_requirements'][category]:
                    equip_data.append({
                        "Equipment Type": item["equipment_type"],
                        "Quantity": item["quantity"],
                        "Unit Cost": f"${item['unit_cost']:,}",
                        "Total Cost": f"${item['total_cost']:,}"
                    })
                
                equip_df = pd.DataFrame(equip_data)
                st.table(equip_df)
        
        # Equipment cost breakdown chart if we have equipment data
        equipment_labels = []
        equipment_costs = []
        
        for category in equipment_cats:
            if category in calculations['equipment_requirements']:
                for item in calculations['equipment_requirements'][category]:
                    equipment_labels.append(item["equipment_type"])
                    equipment_costs.append(item["total_cost"])
        
        if equipment_labels and equipment_costs:
            st.subheader("Equipment Cost Breakdown")
            
            # Create horizontal bar chart
            fig = px.bar(
                x=equipment_costs,
                y=equipment_labels,
                orientation='h',
                labels={'x': 'Cost ($)', 'y': 'Equipment Type'},
                title='Equipment Cost Breakdown',
                color=equipment_costs,
                color_continuous_scale='Blues'
            )
            
            fig.update_layout(yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig, use_container_width=True)
        
        # Equipment recommendations
        st.subheader("Equipment Recommendations")
        
        # Format total equipment cost with safety checks
        total_equipment_cost = calculations['equipment_requirements'].get('total_equipment_cost', 0)
        annual_throughput = calculations.get('annual_throughput', 1)  # Avoid division by zero
        
        st.markdown(f"""
        - **Total Equipment Cost**: ${total_equipment_cost:,.0f}
        - **Equipment Cost per Annual Unit**: ${total_equipment_cost / annual_throughput:.2f} per unit/TEU/tonne
        """)
    else:
        st.info("Equipment requirements data is not available. Please run the simulation first.")
    
    # Specific recommendations based on freight type
    freight_type = st.session_state.freight_data.get('freight_type', 'General')
    
    if freight_type == "Container":
        st.markdown("""
        ### Container Terminal Equipment Recommendations:
        
        - **RTG vs. RMG**: Consider Rail Mounted Gantry cranes for higher stacking density if land is constrained
        - **Automation**: For annual throughput > 500,000 TEU, semi-automated handling can be cost-effective
        - **OCR Systems**: Consider Optical Character Recognition systems for gate operations to reduce processing time
        """)
    elif freight_type == "Automotive":
        st.markdown("""
        ### Automotive Terminal Equipment Recommendations:
        
        - **PDI Facilities**: Add Pre-Delivery Inspection facilities for higher value-added services
        - **Covered Storage**: Consider partial covered storage for premium vehicles
        - **Automated Key Management**: Implement electronic key management systems for larger operations
        """)
    elif freight_type == "Bulk":
        st.markdown("""
        ### Bulk Terminal Equipment Recommendations:
        
        - **Weather Protection**: Consider covered storage or dust suppression systems for sensitive materials
        - **Continuous Unloaders**: For higher throughput, continuous ship unloaders are more efficient than grab cranes
        - **Stackers/Reclaimers**: Automated stacker/reclaimers improve efficiency for large stockpiles
        """)
    else:
        st.markdown("""
        ### Equipment Upgrade Recommendations:
        
        - **Preventive Maintenance**: Implement a scheduled maintenance program to maximize equipment availability
        - **Fleet Management**: Consider equipment tracking systems for larger fleets
        - **Energy Efficiency**: Evaluate electric or hybrid equipment to reduce operational costs
        """)

with tab3:
    st.subheader("Capital Expenditure (CapEx) Breakdown")
    
    # Check if CapEx data exists
    if 'capex_estimates' in calculations and isinstance(calculations['capex_estimates'], dict) and 'total_capex' in calculations['capex_estimates']:
        # Display total CapEx with breakdown
        total_capex = calculations['capex_estimates']['total_capex']
        
        # Create CapEx summary table
        capex_categories = {
            "yard_development": "Yard Development",
            "equipment": "Equipment",
            "buildings": "Buildings",
            "other": "Other Costs"
        }
        
        capex_summary = []
        
        for cat_key, cat_name in capex_categories.items():
            if cat_key in calculations['capex_estimates'] and isinstance(calculations['capex_estimates'][cat_key], dict):
                category_total = sum(item["total_cost"] for item in calculations['capex_estimates'][cat_key].values())
                percentage = category_total / total_capex * 100 if total_capex > 0 else 0
                
                capex_summary.append({
                    "Category": cat_name,
                    "Cost": f"${category_total:,.0f}",
                    "Percentage": f"{percentage:.1f}%"
                })
        
        # Add total row if we have any categories
        if capex_summary:
            capex_summary.append({
                "Category": "Total CapEx",
                "Cost": f"${total_capex:,.0f}",
                "Percentage": "100%"
            })
            
            capex_df = pd.DataFrame(capex_summary)
            st.table(capex_df)
            
            # Create CapEx breakdown charts
            col1, col2 = st.columns(2)
            
            with col1:
                # Pie chart of CapEx breakdown
                if len(capex_summary) > 1:  # Only if we have actual categories
                    capex_labels = []
                    capex_values = []
                    
                    for cat_key, cat_name in capex_categories.items():
                        if cat_key in calculations['capex_estimates'] and isinstance(calculations['capex_estimates'][cat_key], dict):
                            capex_labels.append(cat_name)
                            capex_values.append(sum(item["total_cost"] for item in calculations['capex_estimates'][cat_key].values()))
                    
                    if capex_labels and capex_values:
                        fig = go.Figure(data=[go.Pie(
                            labels=capex_labels,
                            values=capex_values,
                            hole=.4,
                            marker_colors=['#3498DB', '#2ECC71', '#F1C40F', '#E74C3C']
                        )])
                        
                        fig.update_layout(
                            title_text="CapEx Breakdown by Category",
                            annotations=[dict(text=f"${total_capex:,.0f}", x=0.5, y=0.5, font_size=15, showarrow=False)]
                        )
                        
                        st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("CapEx details are not available.")
    else:
        st.info("Capital expenditure data is not available. Please run the simulation first.")
    
    # Create columns for CapEx breakdown only if we have data
    if 'capex_estimates' in calculations and isinstance(calculations['capex_estimates'], dict) and 'total_capex' in calculations['capex_estimates']:
        # Now create the columns within the condition where total_capex is defined
        col1, col2 = st.columns(2)
        
        with col2:
            # CapEx per sqm and per annual unit
            if 'yard_requirements' in calculations and isinstance(calculations['yard_requirements'], dict) and 'total_space_required_with_margin_sqm' in calculations['yard_requirements']:
                yard_area = calculations['yard_requirements'].get('total_space_required_with_margin_sqm', 1)
            else:
                # Use total_area if it was calculated in the KPI section
                yard_area = total_area if 'total_area' in locals() else 1
                
            annual_throughput = calculations.get('annual_throughput', 1)
            
            st.markdown("### CapEx Metrics")
            
            # Safely get metrics with fallbacks
            equipment_percentage = calculations['capex_estimates'].get('metrics', {}).get('equipment_percentage', 0)
            civil_works_percentage = calculations['capex_estimates'].get('metrics', {}).get('civil_works_percentage', 0)
            
            metrics_df = pd.DataFrame({
                "Metric": [
                    "CapEx per Square Meter",
                    "CapEx per Annual Unit",
                    "Equipment as % of Total",
                    "Civil Works as % of Total"
                ],
                "Value": [
                    f"${total_capex / yard_area:.2f} per sqm",
                    f"${total_capex / annual_throughput:.2f} per unit",
                    f"{equipment_percentage:.1f}%",
                    f"{civil_works_percentage:.1f}%"
                ]
            })
            
            st.table(metrics_df)
            
            # Industry benchmark comparison
            freight_type = st.session_state.freight_data.get('freight_type', 'General')
            if freight_type == "Container":
                benchmark = 250  # $/sqm
            elif freight_type == "Bulk":
                benchmark = 180  # $/sqm
            elif freight_type == "Automotive":
                benchmark = 120  # $/sqm
            else:
                benchmark = 150  # $/sqm
            
            actual = total_capex / yard_area
            benchmark_ratio = actual / benchmark if benchmark > 0 else 1
            
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                x=["Benchmark", "Current Project"],
                y=[benchmark, actual],
                text=[f"${benchmark:.0f}/sqm", f"${actual:.0f}/sqm"],
                textposition='auto',
                marker_color=['lightgray', 'blue' if benchmark_ratio <= 1.1 else 'orange' if benchmark_ratio <= 1.3 else 'red']
            ))
            
            fig.update_layout(
                title="CapEx per sqm vs. Industry Benchmark",
                yaxis_title="$/sqm",
                yaxis_range=[0, max(benchmark, actual) * 1.2]
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    # Detailed CapEx breakdown
    st.subheader("Detailed CapEx Breakdown")
    
    # Define CapEx categories first to avoid undefined variable error
    capex_categories = {
        "yard_development": "Yard Development",
        "equipment": "Equipment",
        "buildings": "Buildings",
        "other": "Other Costs"
    }
    
    # Check if we have CapEx data before proceeding
    if 'capex_estimates' in calculations and isinstance(calculations['capex_estimates'], dict) and 'total_capex' in calculations['capex_estimates']:
        # Create expandable sections for each category
        for cat_key, cat_name in capex_categories.items():
            # Check if this category exists in the data
            if cat_key in calculations['capex_estimates'] and isinstance(calculations['capex_estimates'][cat_key], dict):
                with st.expander(f"{cat_name} Breakdown"):
                    items = calculations['capex_estimates'][cat_key]
                    
                    items_data = []
                    for item_key, item in items.items():
                        # Create a row with appropriate data based on item structure
                        if "quantity_sqm" in item:
                            items_data.append({
                                "Item": item["description"],
                                "Quantity": f"{item['quantity_sqm']:,.0f} sqm",
                                "Unit Cost": f"${item['unit_cost_per_sqm']:.2f}/sqm",
                                "Total Cost": f"${item['total_cost']:,.0f}"
                            })
                        elif "quantity_m" in item:
                            items_data.append({
                                "Item": item["description"],
                                "Quantity": f"{item['quantity_m']:,.0f} m",
                                "Unit Cost": f"${item['unit_cost_per_m']:.2f}/m",
                                "Total Cost": f"${item['total_cost']:,.0f}"
                            })
                        elif "percentage" in item:
                            items_data.append({
                                "Item": item["description"],
                                "Quantity": f"{item['percentage']}%",
                                "Unit Cost": "N/A",
                                "Total Cost": f"${item['total_cost']:,.0f}"
                            })
                        else:
                            items_data.append({
                                "Item": item["description"],
                                "Quantity": f"{item.get('items', 'N/A')}",
                                "Unit Cost": "Various",
                                "Total Cost": f"${item['total_cost']:,.0f}"
                            })
                    
                    if items_data:
                        st.table(pd.DataFrame(items_data))
                    else:
                        st.info(f"No {cat_name.lower()} items defined.")
    else:
        st.info("CapEx breakdown data is not available. Please run the simulation first.")
    
    # CapEx sensitivity analysis
    if 'capex_estimates' in calculations and isinstance(calculations['capex_estimates'], dict) and 'total_capex' in calculations['capex_estimates']:
        st.subheader("CapEx Sensitivity Analysis")
        
        # Get total CapEx
        total_capex = calculations['capex_estimates']['total_capex']
        
        # Create a simple sensitivity analysis
        sensitivity_options = {
            "base": {"label": "Base Case", "multiplier": 1.0},
            "optimistic": {"label": "Optimistic (-10%)", "multiplier": 0.9},
            "pessimistic": {"label": "Pessimistic (+15%)", "multiplier": 1.15},
            "high_equipment": {"label": "High Equipment Costs (+20%)", "multiplier": 1.0},
            "high_civil": {"label": "High Civil Works Costs (+20%)", "multiplier": 1.0}
        }
        
        # Calculate values for each scenario
        scenarios = []
        
        for key, scenario in sensitivity_options.items():
            if key == "base":
                scenario_total = total_capex
            elif key == "optimistic":
                scenario_total = total_capex * scenario["multiplier"]
            elif key == "pessimistic":
                scenario_total = total_capex * scenario["multiplier"]
            elif key == "high_equipment" and "equipment" in calculations['capex_estimates'] and isinstance(calculations['capex_estimates']["equipment"], dict):
                # Increase equipment costs by 20%
                equipment_total = sum(item["total_cost"] for item in calculations['capex_estimates']["equipment"].values())
                other_total = total_capex - equipment_total
                scenario_total = other_total + (equipment_total * 1.2)
            elif key == "high_civil" and "yard_development" in calculations['capex_estimates'] and "buildings" in calculations['capex_estimates']:
                # Increase civil works costs by 20%
                yard_total = sum(item["total_cost"] for item in calculations['capex_estimates']["yard_development"].values()) if isinstance(calculations['capex_estimates']["yard_development"], dict) else 0
                buildings_total = sum(item["total_cost"] for item in calculations['capex_estimates']["buildings"].values()) if isinstance(calculations['capex_estimates']["buildings"], dict) else 0
                civil_total = yard_total + buildings_total
                other_total = total_capex - civil_total
                scenario_total = other_total + (civil_total * 1.2)
            else:
                # Fallback for any scenario that couldn't be calculated
                scenario_total = total_capex
            
            scenarios.append({
                "Scenario": scenario["label"],
                "Total CapEx": f"${scenario_total:,.0f}",
                "Variance": f"{((scenario_total / total_capex) - 1) * 100:+.1f}%"
            })
        
        # Display scenarios
        st.table(pd.DataFrame(scenarios))
        
        # Create a bar chart for sensitivity analysis
        scenario_labels = [s["Scenario"] for s in scenarios]
        scenario_values = [float(s["Total CapEx"].replace("$", "").replace(",", "")) for s in scenarios]
        
        fig = px.bar(
            x=scenario_labels,
            y=scenario_values,
            labels={'x': 'Scenario', 'y': 'Total CapEx ($)'},
            title='CapEx Sensitivity Analysis',
            color=scenario_values,
            color_continuous_scale='Blues'
        )
        
        # Add a line for the base case
        fig.add_shape(
            type="line",
            x0=-0.5,
            y0=total_capex,
            x1=len(scenario_labels)-0.5,
            y1=total_capex,
            line=dict(color="red", width=2, dash="dot")
        )
        
        # Add value labels
        fig.update_traces(texttemplate='$%{y:,.0f}', textposition='outside')
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("CapEx data is not available for sensitivity analysis. Please run the simulation first.")

# Recommendations and next steps
st.markdown("---")
st.subheader("Recommendations")

# Land availability recommendation
if 'yard_requirements' in calculations and isinstance(calculations['yard_requirements'], dict) and 'total_space_required_with_margin_sqm' in calculations['yard_requirements']:
    available_land = st.session_state.freight_data["site_constraints"]["land_available_sqm"]
    required_land = calculations['yard_requirements'].get('total_space_required_with_margin_sqm', 0)
    
    if required_land > available_land:
        dwell_time = st.session_state.freight_data["operational_assumptions"].get("dwell_time_days", 5)
        
        st.warning(f"""
        ### Land Constraint Issue
        
        The required terminal area ({required_land:,.0f} sqm) exceeds available land ({available_land:,.0f} sqm).
        
        **Options to consider:**
        - Reduce dwell time from {dwell_time} days to optimize storage
        - Explore higher density storage solutions (e.g., higher stacking, narrower aisles)
        - Consider phased development if throughput will ramp up over time
        - Seek additional adjacent land if possible
        """)

# CapEx recommendation
if 'capex_estimates' in calculations and isinstance(calculations['capex_estimates'], dict) and 'total_capex' in calculations['capex_estimates']:
    throughput = calculations.get('annual_throughput', 1)  # Default to 1 to avoid division by zero
    total_capex = calculations['capex_estimates']['total_capex']
    capex_per_unit = total_capex / throughput if throughput > 0 else 0

    if capex_per_unit > 50:  # Example threshold, would be different for different freight types
        st.warning(f"""
        ### High CapEx per Unit
        
        The CapEx per annual unit (${capex_per_unit:.2f}) is relatively high, which might impact the project's financial viability.
        
        **Options to consider:**
        - Explore used or refurbished equipment where appropriate
        - Consider leasing or rental options for peak-demand equipment
        - Optimize the yard layout to reduce paving costs
        - Phase capital investments to align with throughput growth
        """)

st.markdown("👉 **Next Step**: Proceed to the Export page to download your results in PDF or Excel format.")

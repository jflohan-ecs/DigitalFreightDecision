import streamlit as st
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from utils.process_templates import generate_process_flow
import json

st.set_page_config(
    page_title="Process Generator - DFEDT",
    page_icon="🔄",
    layout="wide"
)

st.title("🔄 Process Generator")
st.markdown("This page generates a value stream map based on your freight type and operational parameters.")

# Check if freight data is available
if 'freight_data' not in st.session_state or not st.session_state.freight_data["freight_type"]:
    st.warning("Please complete the Input Form first.")
    st.stop()

# Generate process flow if not already generated
if 'process_flow' not in st.session_state or st.session_state.process_flow == {}:
    st.session_state.process_flow = generate_process_flow(st.session_state.freight_data)
    
    # IMPORTANT: Also add the process flow to the freight_data object for other pages
    st.session_state.freight_data["process_flow"] = st.session_state.process_flow
    
    st.success("Process flow generated from your input data.")

# Display freight type and key parameters
st.subheader(f"Value Stream Map for {st.session_state.freight_data['freight_type']} Operations")

# Create two columns
col1, col2 = st.columns([2, 1])

with col1:
    # Generate the process flow diagram
    G = nx.DiGraph()
    
    # Add nodes with their attributes
    for node in st.session_state.process_flow["nodes"]:
        node_attrs = {
            "name": node["name"],
            "node_type": node["type"]
        }
        # Check if time attribute exists
        if "time" in node:
            node_attrs["time"] = node["time"]
        
        G.add_node(node["id"], **node_attrs)
    
    # Add edges
    for edge in st.session_state.process_flow["edges"]:
        G.add_edge(edge["from"], edge["to"])
    
    # Create a plot
    plt.figure(figsize=(12, 6))
    
    # Use a hierarchical layout
    try:
        # Try to use graphviz_layout with pydot
        pos = nx.nx_pydot.graphviz_layout(G, prog="dot", root="vessel_arrival")
    except (ImportError, Exception) as e:
        # Fallback to a different layout if graphviz isn't available
        st.warning(f"Graphviz layout not available: {str(e)}. Using spring layout instead.")
        pos = nx.spring_layout(G)
    
    # Draw nodes with different colors based on type
    node_colors = []
    for node in G.nodes():
        node_type = G.nodes[node]['node_type']
        if node_type == 'start':
            node_colors.append('green')
        elif node_type == 'end':
            node_colors.append('red')
        elif node_type == 'decision':
            node_colors.append('orange')
        else:
            node_colors.append('skyblue')
    
    nx.draw(G, pos, with_labels=False, node_color=node_colors, node_size=700, arrows=True, arrowsize=20)
    
    # Add labels with node names
    node_labels = {node: G.nodes[node]['name'] for node in G.nodes()}
    nx.draw_networkx_labels(G, pos, labels=node_labels, font_size=10)
    
    # Save the image to a temporary file
    plt.title(f"Process Flow for {st.session_state.freight_data['freight_type']}")
    plt.tight_layout()
    plt.savefig("process_flow.png", format="png", dpi=100, bbox_inches="tight")
    plt.close()
    
    # Display the image
    st.image("process_flow.png")

with col2:
    # Display parameters and process details
    st.subheader("Process Parameters")
    
    params_df = pd.DataFrame({
        "Parameter": [
            "Discharge Rate (units/hour)",
            "Dwell Time (days)",
            "QA Inspection (%)",
            "Land Available (sqm)"
        ],
        "Value": [
            st.session_state.freight_data["vessel_profile"]["discharge_units_per_hour"],
            st.session_state.freight_data["operational_assumptions"]["dwell_time_days"],
            st.session_state.freight_data["operational_assumptions"]["qa_percentage"],
            st.session_state.freight_data["site_constraints"]["land_available_sqm"]
        ]
    })
    
    st.table(params_df)
    
    # Display calculated metrics
    st.subheader("Calculated Metrics")
    
    # Different metrics based on freight type
    if st.session_state.freight_data["freight_type"] == "Container":
        metrics_df = pd.DataFrame({
            "Metric": [
                "Effective Yard Capacity (TEU)",
                "Stacking Height",
                "Space per TEU (sqm)"
            ],
            "Value": [
                f"{int(st.session_state.process_flow['parameters']['effective_yard_capacity']):,}",
                st.session_state.process_flow["parameters"]["stacking_height"],
                f"{st.session_state.process_flow['parameters']['unit_size_sqm'] * st.session_state.process_flow['parameters']['spacing_factor']:.1f}"
            ]
        })
    elif st.session_state.freight_data["freight_type"] == "Bulk":
        metrics_df = pd.DataFrame({
            "Metric": [
                "Stockpile Capacity (tonnes)",
                "Average Stockpile Height (m)",
                "Density (tonnes/sqm)"
            ],
            "Value": [
                f"{int(st.session_state.process_flow['parameters']['effective_yard_capacity_tonnes']):,}",
                st.session_state.process_flow["parameters"]["stockpile_height_m"],
                st.session_state.process_flow["parameters"]["unit_density_tonnes_per_sqm"]
            ]
        })
    else:
        metrics_df = pd.DataFrame({
            "Metric": [
                "Effective Yard Capacity (units)",
                "Space per Unit (sqm)",
                "Yard Utilization Target"
            ],
            "Value": [
                f"{int(st.session_state.process_flow['parameters']['effective_yard_capacity']):,}",
                f"{st.session_state.process_flow['parameters']['unit_size_sqm'] * st.session_state.process_flow['parameters']['spacing_factor']:.1f}",
                f"{st.session_state.process_flow['parameters']['default_yard_utilization'] * 100:.0f}%"
            ]
        })
    
    st.table(metrics_df)

# Display process steps in detail
st.subheader("Process Steps in Detail")

steps_data = []
for node in st.session_state.process_flow["nodes"]:
    step_info = {
        "Step": node["name"],
        "Type": node["type"].capitalize()
    }
    
    # Handle time attribute safely
    if "time" in node:
        time_value = node["time"]
        if time_value == 0:
            step_info["Processing Time"] = "N/A"
        elif isinstance(time_value, str):
            try:
                evaluated_time = eval(time_value, {"__builtins__": {}}, st.session_state.process_flow["parameters"])
                step_info["Processing Time"] = f"{evaluated_time:.2f} hours"
            except:
                step_info["Processing Time"] = time_value  # Just use the string as-is if evaluation fails
        else:
            step_info["Processing Time"] = f"{time_value:.2f} hours"
    else:
        step_info["Processing Time"] = "N/A"
    
    steps_data.append(step_info)

steps_df = pd.DataFrame(steps_data)

st.table(steps_df)

# Add a button to manually regenerate the process flow
if st.button("Regenerate Process Flow"):
    st.session_state.process_flow = generate_process_flow(st.session_state.freight_data)
    
    # IMPORTANT: Also update the process flow in the freight_data object
    st.session_state.freight_data["process_flow"] = st.session_state.process_flow
    
    st.success("Process flow regenerated successfully!")
    st.rerun()

# Provide a next step guidance
st.markdown("---")
st.markdown("👉 **Next Step**: Proceed to the Simulation page to run a discrete event simulation of this process flow.")

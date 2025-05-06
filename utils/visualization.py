"""
Visualization Utilities for DFEDT Application

This module contains helper functions for generating visualizations
of process flows, simulation results, and asset calculations.
"""

import matplotlib.pyplot as plt
import networkx as nx
import plotly.graph_objects as go
import plotly.express as px
import io
import base64
from PIL import Image
import numpy as np

def create_process_flow_diagram(process_flow):
    """
    Create a process flow diagram based on the process flow data
    
    Args:
        process_flow (dict): Process flow definition with nodes and edges
        
    Returns:
        bytes: PNG image bytes of the diagram
    """
    # Create a directed graph
    G = nx.DiGraph()
    
    # Add nodes with their attributes
    for node in process_flow["nodes"]:
        # Create node attributes safely with default values as needed
        # IMPORTANT: Don't use 'name' as an attribute key since it conflicts with pydot
        node_attrs = {
            "node_name": node.get("name", "Unknown"),  # Use node_name instead of name
            "node_type": node.get("type", "process")
        }
        
        # Only add time attribute if it exists
        if "time" in node:
            node_attrs["process_time"] = node["time"]  # Use process_time instead of time
            
        G.add_node(node["id"], **node_attrs)
    
    # Add edges
    for edge in process_flow["edges"]:
        G.add_edge(edge["from"], edge["to"])
    
    # Create a plot
    plt.figure(figsize=(10, 6))
    
    # Use a hierarchical layout
    pos = nx.nx_pydot.graphviz_layout(G, prog="dot", root="vessel_arrival")
    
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
    node_labels = {node: G.nodes[node]['node_name'] for node in G.nodes()}
    nx.draw_networkx_labels(G, pos, labels=node_labels, font_size=10)
    
    # Save the image to a bytes buffer
    buf = io.BytesIO()
    freight_type = process_flow.get('freight_type', 'Freight Terminal')
    plt.title(f"Process Flow for {freight_type}")
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    
    # Return the image bytes
    buf.seek(0)
    return buf.getvalue()

def create_bottleneck_chart(bottlenecks):
    """
    Create a bar chart of bottlenecks based on simulation results
    
    Args:
        bottlenecks (list): List of bottleneck dictionaries
        
    Returns:
        bytes: PNG image bytes of the chart
    """
    if not bottlenecks:
        # Create a simple chart showing no bottlenecks
        plt.figure(figsize=(8, 4))
        plt.text(0.5, 0.5, "No significant bottlenecks identified", 
                 horizontalalignment='center', verticalalignment='center',
                 transform=plt.gca().transAxes, fontsize=14)
        plt.title("Bottleneck Analysis")
        plt.axis('off')
    else:
        # Create a horizontal bar chart
        process_names = [b["node_name"] for b in bottlenecks]
        wait_times = [b["avg_wait_time"] for b in bottlenecks]
        
        plt.figure(figsize=(8, 4))
        y_pos = range(len(process_names))
        plt.barh(y_pos, wait_times, color='orange')
        plt.yticks(y_pos, process_names)
        plt.xlabel('Average Wait Time (hours)')
        plt.title('Bottleneck Analysis by Process Step')
    
    # Save the image to a bytes buffer
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    
    # Return the image bytes
    buf.seek(0)
    return buf.getvalue()

def create_utilization_chart(utilization_data):
    """
    Create a bar chart of resource utilization
    
    Args:
        utilization_data (list): List of utilization dictionaries
        
    Returns:
        bytes: PNG image bytes of the chart
    """
    # Create a horizontal bar chart
    process_names = [u["node_name"] for u in utilization_data]
    utilization_values = [u["utilization_percentage"] for u in utilization_data]
    
    plt.figure(figsize=(8, 4))
    y_pos = range(len(process_names))
    plt.barh(y_pos, utilization_values, color='blue')
    plt.yticks(y_pos, process_names)
    plt.xlabel('Utilization (%)')
    plt.title('Resource Utilization by Process Step')
    plt.xlim(0, 100)
    
    # Save the image to a bytes buffer
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    
    # Return the image bytes
    buf.seek(0)
    return buf.getvalue()

def create_capex_breakdown_pie(capex_data):
    """
    Create a pie chart of CapEx breakdown
    
    Args:
        capex_data (dict): CapEx data
        
    Returns:
        bytes: PNG image bytes of the chart
    """
    # Define categories and colors
    categories = ["Yard Development", "Equipment", "Buildings", "Other Costs"]
    category_keys = ["yard_development", "equipment", "buildings", "other"]
    colors = ['#3498DB', '#2ECC71', '#F1C40F', '#E74C3C']
    
    # Calculate values
    values = []
    for key in category_keys:
        category_total = sum(item["total_cost"] for item in capex_data[key].values())
        values.append(category_total)
    
    # Create pie chart
    plt.figure(figsize=(8, 5))
    plt.pie(values, labels=categories, colors=colors, autopct='%1.1f%%', startangle=90)
    plt.axis('equal')
    plt.title('CapEx Breakdown by Category')
    
    # Add total in the center
    total_capex = capex_data['total_capex']
    plt.annotate(f'${total_capex:,.0f}', xy=(0, 0), xytext=(0, 0), 
                 ha='center', va='center', fontsize=12)
    
    # Save the image to a bytes buffer
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    
    # Return the image bytes
    buf.seek(0)
    return buf.getvalue()

def create_yard_area_breakdown(yard_requirements):
    """
    Create a pie chart of yard area breakdown
    
    Args:
        yard_requirements (dict): Yard requirements data
        
    Returns:
        bytes: PNG image bytes of the chart
    """
    # Define categories and values
    categories = ["Storage Area", "Circulation Area", "Operational Area"]
    values = [
        yard_requirements['effective_storage_area_sqm'],
        yard_requirements['circulation_area_sqm'],
        yard_requirements['operational_area_sqm']
    ]
    colors = ['#2E86C1', '#3498DB', '#85C1E9']
    
    # Create pie chart
    plt.figure(figsize=(8, 5))
    plt.pie(values, labels=categories, colors=colors, autopct='%1.1f%%', startangle=90)
    plt.axis('equal')
    plt.title('Yard Area Breakdown')
    
    # Add total in the center
    total_area = sum(values)
    plt.annotate(f'{total_area:,.0f} sqm', xy=(0, 0), xytext=(0, 0), 
                 ha='center', va='center', fontsize=12)
    
    # Save the image to a bytes buffer
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    
    # Return the image bytes
    buf.seek(0)
    return buf.getvalue()

def create_capacity_gauge_chart(expected_throughput, simulated_throughput):
    """
    Create a gauge chart for capacity analysis
    
    Args:
        expected_throughput (float): Expected annual throughput
        simulated_throughput (float): Simulated annual throughput
        
    Returns:
        bytes: PNG image bytes of the chart
    """
    # Calculate capacity percentage
    capacity_percentage = (simulated_throughput / expected_throughput) * 100 if expected_throughput > 0 else 0
    
    # Create polar plot for gauge
    plt.figure(figsize=(8, 4), subplot_kw=dict(polar=True))
    
    # Set the gauge properties
    gauge_min = 0
    gauge_max = 150
    gauge_value = min(capacity_percentage, gauge_max)
    
    # Determine color based on capacity
    if capacity_percentage < 70:
        color = 'red'
    elif capacity_percentage < 100:
        color = 'orange'
    else:
        color = 'green'
    
    # Plot the gauge
    ax = plt.gca()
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
    plt.title("Throughput Capacity Analysis")
    
    # Save the image to a bytes buffer
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    
    # Return the image bytes
    buf.seek(0)
    return buf.getvalue()

def create_layout_visualization(yard_requirements, equipment_requirements, freight_type):
    """
    Create a simple visual representation of the terminal layout
    
    Args:
        yard_requirements (dict): Yard space requirements
        equipment_requirements (dict): Equipment requirements
        freight_type (str): Type of freight
        
    Returns:
        bytes: PNG image bytes of the layout visualization
    """
    # Create figure
    plt.figure(figsize=(10, 8))
    
    # Calculate areas
    storage_area = yard_requirements['effective_storage_area_sqm']
    circulation_area = yard_requirements['circulation_area_sqm']
    operational_area = yard_requirements['operational_area_sqm']
    total_area = storage_area + circulation_area + operational_area
    
    # Calculate layout dimensions (assume square-ish layout)
    width = (total_area ** 0.5) * 1.2
    height = total_area / width
    
    # Draw overall terminal boundary
    terminal_rect = plt.Rectangle((0, 0), width, height, linewidth=2, edgecolor='black', facecolor='none')
    plt.gca().add_patch(terminal_rect)
    
    # Draw berth area at the bottom
    berth_height = height * 0.1
    berth_rect = plt.Rectangle((0, -berth_height), width, berth_height, facecolor='#AED6F1')
    plt.gca().add_patch(berth_rect)
    plt.text(width/2, -berth_height/2, 'BERTH', ha='center', va='center', fontsize=10)
    
    # Draw storage area
    storage_width = width * 0.7
    storage_height = storage_area / storage_width
    storage_rect = plt.Rectangle((width*0.15, height*0.25), storage_width, storage_height, facecolor='#2E86C1')
    plt.gca().add_patch(storage_rect)
    
    # Storage label depends on freight type
    if freight_type == "Container":
        storage_label = "CONTAINER YARD"
    elif freight_type == "Bulk":
        storage_label = "BULK STORAGE"
    elif freight_type == "Automotive":
        storage_label = "VEHICLE YARD"
    else:
        storage_label = "CARGO STORAGE"
    
    plt.text(width/2, height*0.25 + storage_height/2, storage_label, ha='center', va='center', fontsize=12, color='white')
    
    # Draw operational area (inspection, offices, etc.)
    ops_width = width * 0.3
    ops_height = operational_area / ops_width
    ops_rect = plt.Rectangle((width*0.1, height*0.7), ops_width, ops_height, facecolor='#F1C40F')
    plt.gca().add_patch(ops_rect)
    plt.text(width*0.1 + ops_width/2, height*0.7 + ops_height/2, 'OPERATIONS', ha='center', va='center', fontsize=10)
    
    # Draw gate area
    gate_width = width * 0.2
    gate_height = height * 0.1
    gate_rect = plt.Rectangle((width*0.4, height*0.85), gate_width, gate_height, facecolor='#E74C3C')
    plt.gca().add_patch(gate_rect)
    plt.text(width*0.4 + gate_width/2, height*0.85 + gate_height/2, 'GATE', ha='center', va='center', fontsize=10)
    
    # Add circulation paths
    plt.plot([0, width], [height*0.15, height*0.15], 'k--', linewidth=1)
    plt.plot([width*0.3, width*0.3], [height*0.15, height*0.85], 'k--', linewidth=1)
    plt.plot([width*0.7, width*0.7], [height*0.15, height*0.85], 'k--', linewidth=1)
    plt.plot([width*0.3, width*0.7], [height*0.85, height*0.85], 'k--', linewidth=1)
    
    # Add key equipment icons (simplified)
    if freight_type == "Container":
        # RTG crane icon
        crane_x = width * 0.5
        crane_y = height * 0.4
        plt.plot([crane_x-20, crane_x+20], [crane_y, crane_y], 'k-', linewidth=3)
        plt.plot([crane_x-15, crane_x-15], [crane_y, crane_y-15], 'k-', linewidth=3)
        plt.plot([crane_x+15, crane_x+15], [crane_y, crane_y-15], 'k-', linewidth=3)
        plt.text(crane_x, crane_y+10, 'RTG CRANE', ha='center', va='center', fontsize=8)
    elif freight_type == "Bulk":
        # Conveyor icon
        plt.plot([width*0.2, width*0.5], [height*0.05, height*0.3], 'k-', linewidth=3)
        plt.text(width*0.35, height*0.15, 'CONVEYOR', ha='center', va='center', fontsize=8)
    elif freight_type == "Automotive" or freight_type == "RoRo (Roll-on/Roll-off)":
        # Ramp icon
        plt.plot([width*0.3, width*0.4], [0, height*0.1], 'k-', linewidth=4)
        plt.text(width*0.35, height*0.05, 'RAMP', ha='center', va='center', fontsize=8)
    
    # Set axis limits with some padding
    plt.xlim(-width*0.1, width*1.1)
    plt.ylim(-berth_height*1.5, height*1.1)
    
    # Remove axis ticks
    plt.xticks([])
    plt.yticks([])
    
    # Add title and labels
    plt.title(f"Conceptual Layout for {freight_type} Terminal")
    plt.text(width/2, -berth_height*1.2, 'WATER', ha='center', va='center', fontsize=10)
    plt.text(width*1.05, height/2, 'LAND', ha='center', va='center', rotation=-90, fontsize=10)
    
    # Add scale and area information
    plt.text(width*0.05, height*0.05, 
             f"Total Area: {total_area:,.0f} sqm\nStorage: {storage_area:,.0f} sqm ({storage_area/total_area*100:.0f}%)\nCirculation: {circulation_area:,.0f} sqm ({circulation_area/total_area*100:.0f}%)\nOperational: {operational_area:,.0f} sqm ({operational_area/total_area*100:.0f}%)", 
             fontsize=8, va='bottom')
    
    # Save the image to a bytes buffer
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    plt.close()
    
    # Return the image bytes
    buf.seek(0)
    return buf.getvalue()

def image_to_base64(image_bytes):
    """
    Convert image bytes to a base64 encoded string for HTML embedding
    
    Args:
        image_bytes (bytes): PNG image bytes
        
    Returns:
        str: Base64 encoded image string
    """
    return base64.b64encode(image_bytes).decode('utf-8')

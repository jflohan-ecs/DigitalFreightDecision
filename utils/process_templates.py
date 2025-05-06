"""
Process Templates Module for DFEDT Application

This module contains predefined process flow templates for different freight types.
Each template defines the process steps, connections between steps, and default parameters.
"""

# Define templates for different freight types
PROCESS_TEMPLATES = {
    "Automotive": {
        "nodes": [
            {"id": "vessel_arrival", "name": "Vessel Arrival", "type": "start", "time": 0},
            {"id": "discharge", "name": "Vehicle Discharge", "type": "process", "time": "discharge_time_per_unit"},
            {"id": "yard_transfer", "name": "Transfer to Yard", "type": "process", "time": 0.08},  # 5 minutes in hours
            {"id": "yard_storage", "name": "Yard Storage", "type": "process", "time": "dwell_time_days*24"},
            {"id": "qa_inspection", "name": "QA Inspection", "type": "decision", "probability": "qa_percentage/100"},
            {"id": "qa_process", "name": "Quality Check", "type": "process", "time": 0.5},  # 30 minutes in hours
            {"id": "dispatch_prep", "name": "Dispatch Preparation", "type": "process", "time": 0.25},  # 15 minutes
            {"id": "dispatch", "name": "Dispatch", "type": "end", "time": 0}
        ],
        "edges": [
            {"from": "vessel_arrival", "to": "discharge"},
            {"from": "discharge", "to": "yard_transfer"},
            {"from": "yard_transfer", "to": "yard_storage"},
            {"from": "yard_storage", "to": "qa_inspection"},
            {"from": "qa_inspection", "to": "qa_process", "condition": "yes"},
            {"from": "qa_inspection", "to": "dispatch_prep", "condition": "no"},
            {"from": "qa_process", "to": "dispatch_prep"},
            {"from": "dispatch_prep", "to": "dispatch"}
        ],
        "default_params": {
            "unit_size_sqm": 10,  # Average parking space per vehicle
            "spacing_factor": 1.5,  # Space between vehicles
            "qa_cycle_time_hours": 0.5,  # Time to inspect one vehicle
            "handling_cost_per_unit": 15,  # Cost to handle one vehicle
            "inspection_equipment_cost": 50000,  # Cost for vehicle inspection equipment
            "default_yard_utilization": 0.7  # Target yard utilization
        }
    },
    
    "Wind Components": {
        "nodes": [
            {"id": "vessel_arrival", "name": "Vessel Arrival", "type": "start", "time": 0},
            {"id": "discharge", "name": "Component Discharge", "type": "process", "time": "discharge_time_per_unit"},
            {"id": "initial_inspection", "name": "Initial Inspection", "type": "process", "time": 1},  # 1 hour
            {"id": "yard_transfer", "name": "Transfer to Storage Area", "type": "process", "time": 0.5},  # 30 minutes
            {"id": "yard_storage", "name": "Component Storage", "type": "process", "time": "dwell_time_days*24"},
            {"id": "qa_inspection", "name": "Technical Inspection", "type": "decision", "probability": "qa_percentage/100"},
            {"id": "qa_process", "name": "Detailed QA", "type": "process", "time": 4},  # 4 hours
            {"id": "dispatch_prep", "name": "Load Preparation", "type": "process", "time": 2},  # 2 hours
            {"id": "dispatch", "name": "Dispatch", "type": "end", "time": 0}
        ],
        "edges": [
            {"from": "vessel_arrival", "to": "discharge"},
            {"from": "discharge", "to": "initial_inspection"},
            {"from": "initial_inspection", "to": "yard_transfer"},
            {"from": "yard_transfer", "to": "yard_storage"},
            {"from": "yard_storage", "to": "qa_inspection"},
            {"from": "qa_inspection", "to": "qa_process", "condition": "yes"},
            {"from": "qa_inspection", "to": "dispatch_prep", "condition": "no"},
            {"from": "qa_process", "to": "dispatch_prep"},
            {"from": "dispatch_prep", "to": "dispatch"}
        ],
        "default_params": {
            "unit_size_sqm": 200,  # Average space per wind component
            "spacing_factor": 2.0,  # Space between components
            "qa_cycle_time_hours": 4,  # Time to inspect one component
            "handling_cost_per_unit": 500,  # Cost to handle one component
            "inspection_equipment_cost": 200000,  # Cost for specialized inspection equipment
            "default_yard_utilization": 0.5  # Target yard utilization (lower due to size)
        }
    },
    
    "RoRo (Roll-on/Roll-off)": {
        "nodes": [
            {"id": "vessel_arrival", "name": "Vessel Arrival", "type": "start", "time": 0},
            {"id": "discharge", "name": "Ro-Ro Discharge", "type": "process", "time": "discharge_time_per_unit"},
            {"id": "sorting", "name": "Cargo Sorting", "type": "process", "time": 0.1},  # 6 minutes
            {"id": "yard_transfer", "name": "Transfer to Yard", "type": "process", "time": 0.08},  # 5 minutes
            {"id": "yard_storage", "name": "Yard Storage", "type": "process", "time": "dwell_time_days*24"},
            {"id": "qa_inspection", "name": "Inspection Decision", "type": "decision", "probability": "qa_percentage/100"},
            {"id": "qa_process", "name": "Inspection Process", "type": "process", "time": 0.4},  # 24 minutes
            {"id": "customs_clearance", "name": "Customs Clearance", "type": "process", "time": 2},  # 2 hours
            {"id": "dispatch_prep", "name": "Dispatch Preparation", "type": "process", "time": 0.25},  # 15 minutes
            {"id": "dispatch", "name": "Dispatch", "type": "end", "time": 0}
        ],
        "edges": [
            {"from": "vessel_arrival", "to": "discharge"},
            {"from": "discharge", "to": "sorting"},
            {"from": "sorting", "to": "yard_transfer"},
            {"from": "yard_transfer", "to": "yard_storage"},
            {"from": "yard_storage", "to": "qa_inspection"},
            {"from": "qa_inspection", "to": "qa_process", "condition": "yes"},
            {"from": "qa_inspection", "to": "customs_clearance", "condition": "no"},
            {"from": "qa_process", "to": "customs_clearance"},
            {"from": "customs_clearance", "to": "dispatch_prep"},
            {"from": "dispatch_prep", "to": "dispatch"}
        ],
        "default_params": {
            "unit_size_sqm": 15,  # Average space per RoRo unit
            "spacing_factor": 1.3,  # Space between units
            "qa_cycle_time_hours": 0.4,  # Time to inspect one unit
            "handling_cost_per_unit": 25,  # Cost to handle one unit
            "inspection_equipment_cost": 75000,  # Cost for inspection equipment
            "default_yard_utilization": 0.65  # Target yard utilization
        }
    },
    
    "Container": {
        "nodes": [
            {"id": "vessel_arrival", "name": "Vessel Arrival", "type": "start", "time": 0},
            {"id": "discharge", "name": "Container Discharge", "type": "process", "time": "discharge_time_per_unit"},
            {"id": "yard_transfer", "name": "Transfer to Stack", "type": "process", "time": 0.08},  # 5 minutes
            {"id": "yard_storage", "name": "Stack Storage", "type": "process", "time": "dwell_time_days*24"},
            {"id": "customs_scanning", "name": "Customs Scanning", "type": "decision", "probability": "qa_percentage/100"},
            {"id": "scanning_process", "name": "Container Scanning", "type": "process", "time": 0.25},  # 15 minutes
            {"id": "retrieval", "name": "Stack Retrieval", "type": "process", "time": 0.1},  # 6 minutes
            {"id": "loading", "name": "Truck Loading", "type": "process", "time": 0.08},  # 5 minutes
            {"id": "dispatch", "name": "Dispatch", "type": "end", "time": 0}
        ],
        "edges": [
            {"from": "vessel_arrival", "to": "discharge"},
            {"from": "discharge", "to": "yard_transfer"},
            {"from": "yard_transfer", "to": "yard_storage"},
            {"from": "yard_storage", "to": "customs_scanning"},
            {"from": "customs_scanning", "to": "scanning_process", "condition": "yes"},
            {"from": "customs_scanning", "to": "retrieval", "condition": "no"},
            {"from": "scanning_process", "to": "retrieval"},
            {"from": "retrieval", "to": "loading"},
            {"from": "loading", "to": "dispatch"}
        ],
        "default_params": {
            "unit_size_sqm": 15,  # TEU ground footprint
            "stacking_height": 4,  # Default stacking height
            "spacing_factor": 1.2,  # Space for aisles and operations
            "qa_cycle_time_hours": 0.25,  # Time to scan one container
            "handling_cost_per_unit": 30,  # Cost to handle one container
            "scanning_equipment_cost": 500000,  # Cost for container scanning equipment
            "default_yard_utilization": 0.75  # Target yard utilization
        }
    },
    
    "Bulk": {
        "nodes": [
            {"id": "vessel_arrival", "name": "Vessel Arrival", "type": "start", "time": 0},
            {"id": "discharge", "name": "Bulk Discharge", "type": "process", "time": "discharge_time_per_unit"},
            {"id": "conveyor_transfer", "name": "Conveyor Transfer", "type": "process", "time": 0.05},  # 3 minutes
            {"id": "stockpile", "name": "Stockpile Storage", "type": "process", "time": "dwell_time_days*24"},
            {"id": "quality_testing", "name": "Quality Testing", "type": "decision", "probability": "qa_percentage/100"},
            {"id": "testing_process", "name": "Material Testing", "type": "process", "time": 4},  # 4 hours for lab results
            {"id": "reclaim", "name": "Reclaim Process", "type": "process", "time": 0.1},  # 6 minutes per unit
            {"id": "loading", "name": "Truck/Rail Loading", "type": "process", "time": 0.05},  # 3 minutes per unit
            {"id": "dispatch", "name": "Dispatch", "type": "end", "time": 0}
        ],
        "edges": [
            {"from": "vessel_arrival", "to": "discharge"},
            {"from": "discharge", "to": "conveyor_transfer"},
            {"from": "conveyor_transfer", "to": "stockpile"},
            {"from": "stockpile", "to": "quality_testing"},
            {"from": "quality_testing", "to": "testing_process", "condition": "yes"},
            {"from": "quality_testing", "to": "reclaim", "condition": "no"},
            {"from": "testing_process", "to": "reclaim"},
            {"from": "reclaim", "to": "loading"},
            {"from": "loading", "to": "dispatch"}
        ],
        "default_params": {
            "unit_density_tonnes_per_sqm": 2.5,  # Tonnes per square meter
            "stockpile_height_m": 6,  # Average stockpile height
            "angle_of_repose_degrees": 38,  # Typical angle for bulk materials
            "qa_cycle_time_hours": 4,  # Time to test one batch
            "handling_cost_per_tonne": 3,  # Cost to handle one tonne
            "testing_equipment_cost": 150000,  # Cost for testing lab equipment
            "default_yard_utilization": 0.8  # Target yard utilization
        }
    },
    
    "Break Bulk": {
        "nodes": [
            {"id": "vessel_arrival", "name": "Vessel Arrival", "type": "start", "time": 0},
            {"id": "discharge", "name": "Break Bulk Discharge", "type": "process", "time": "discharge_time_per_unit"},
            {"id": "initial_sorting", "name": "Initial Sorting", "type": "process", "time": 0.15},  # 9 minutes
            {"id": "yard_transfer", "name": "Transfer to Storage", "type": "process", "time": 0.1},  # 6 minutes
            {"id": "yard_storage", "name": "Warehouse/Yard Storage", "type": "process", "time": "dwell_time_days*24"},
            {"id": "inspection", "name": "Cargo Inspection", "type": "decision", "probability": "qa_percentage/100"},
            {"id": "inspection_process", "name": "Detailed Inspection", "type": "process", "time": 0.6},  # 36 minutes
            {"id": "customs_clearance", "name": "Customs Processing", "type": "process", "time": 2},  # 2 hours
            {"id": "cargo_prep", "name": "Cargo Preparation", "type": "process", "time": 0.4},  # 24 minutes
            {"id": "loading", "name": "Loading for Transport", "type": "process", "time": 0.25},  # 15 minutes
            {"id": "dispatch", "name": "Dispatch", "type": "end", "time": 0}
        ],
        "edges": [
            {"from": "vessel_arrival", "to": "discharge"},
            {"from": "discharge", "to": "initial_sorting"},
            {"from": "initial_sorting", "to": "yard_transfer"},
            {"from": "yard_transfer", "to": "yard_storage"},
            {"from": "yard_storage", "to": "inspection"},
            {"from": "inspection", "to": "inspection_process", "condition": "yes"},
            {"from": "inspection", "to": "customs_clearance", "condition": "no"},
            {"from": "inspection_process", "to": "customs_clearance"},
            {"from": "customs_clearance", "to": "cargo_prep"},
            {"from": "cargo_prep", "to": "loading"},
            {"from": "loading", "to": "dispatch"}
        ],
        "default_params": {
            "unit_size_sqm": 25,  # Average space per break bulk unit
            "spacing_factor": 1.4,  # Space between units
            "qa_cycle_time_hours": 0.6,  # Time to inspect one unit
            "handling_cost_per_unit": 45,  # Cost to handle one unit
            "inspection_equipment_cost": 100000,  # Cost for inspection equipment
            "default_yard_utilization": 0.6  # Target yard utilization
        }
    }
}

def get_process_template(freight_type):
    """
    Retrieve the process template for a specific freight type.
    
    Args:
        freight_type (str): The type of freight (e.g., "Automotive", "Container")
        
    Returns:
        dict: A process template including nodes, edges, and default parameters
    """
    if freight_type in PROCESS_TEMPLATES:
        return PROCESS_TEMPLATES[freight_type]
    else:
        # Return a basic template if the freight type is not found
        return {
            "nodes": [
                {"id": "vessel_arrival", "name": "Vessel Arrival", "type": "start", "time": 0},
                {"id": "discharge", "name": "Cargo Discharge", "type": "process", "time": "discharge_time_per_unit"},
                {"id": "yard_storage", "name": "Storage", "type": "process", "time": "dwell_time_days*24"},
                {"id": "dispatch", "name": "Dispatch", "type": "end", "time": 0}
            ],
            "edges": [
                {"from": "vessel_arrival", "to": "discharge"},
                {"from": "discharge", "to": "yard_storage"},
                {"from": "yard_storage", "to": "dispatch"}
            ],
            "default_params": {
                "unit_size_sqm": 20,
                "spacing_factor": 1.5,
                "qa_cycle_time_hours": 0.5,
                "handling_cost_per_unit": 30,
                "default_yard_utilization": 0.7
            }
        }

def generate_process_flow(freight_data):
    """
    Generate a process flow based on user input data.
    
    Args:
        freight_data (dict): User input data containing freight type and operational parameters
        
    Returns:
        dict: A complete process flow with calculated parameters
    """
    freight_type = freight_data["freight_type"]
    template = get_process_template(freight_type)
    
    # Calculate discharge time per unit from input data
    discharge_time_per_unit = 1 / freight_data["vessel_profile"]["discharge_units_per_hour"]
    
    # Clone the template to avoid modifying the original
    process_flow = {
        "freight_type": freight_type,
        "nodes": template["nodes"].copy(),
        "edges": template["edges"].copy(),
        "parameters": {
            **template["default_params"],
            "discharge_time_per_unit": discharge_time_per_unit,
            "dwell_time_days": freight_data["operational_assumptions"]["dwell_time_days"],
            "qa_percentage": freight_data["operational_assumptions"]["qa_percentage"],
            "handling_units_per_hour": freight_data["operational_assumptions"]["handling_units_per_hour"],
            "land_available_sqm": freight_data["site_constraints"]["land_available_sqm"]
        }
    }
    
    # Add custom calculations based on freight type
    if freight_type == "Container":
        process_flow["parameters"]["effective_yard_capacity"] = (
            process_flow["parameters"]["land_available_sqm"] * 
            process_flow["parameters"]["default_yard_utilization"] / 
            (process_flow["parameters"]["unit_size_sqm"] * 
             process_flow["parameters"]["spacing_factor"] / 
             process_flow["parameters"]["stacking_height"])
        )
    elif freight_type == "Bulk":
        process_flow["parameters"]["effective_yard_capacity_tonnes"] = (
            process_flow["parameters"]["land_available_sqm"] * 
            process_flow["parameters"]["default_yard_utilization"] * 
            process_flow["parameters"]["unit_density_tonnes_per_sqm"] * 
            process_flow["parameters"]["stockpile_height_m"] / 3  # Approximation for conical stockpiles
        )
    else:
        process_flow["parameters"]["effective_yard_capacity"] = (
            process_flow["parameters"]["land_available_sqm"] * 
            process_flow["parameters"]["default_yard_utilization"] / 
            (process_flow["parameters"]["unit_size_sqm"] * 
             process_flow["parameters"]["spacing_factor"])
        )
    
    return process_flow

"""
Asset Calculator Module for DFEDT Application

This module calculates space requirements, equipment needs,
and Capital Expenditure (CapEx) estimates based on simulation results.
"""

def calculate_yard_requirements(freight_type, peak_storage_units, params):
    """
    Calculate yard space requirements based on freight type and storage needs
    
    Args:
        freight_type (str): Type of freight
        peak_storage_units (int): Maximum number of units in storage
        params (dict): Parameters from the process flow
        
    Returns:
        dict: Space requirements and specifications
    """
    # Default return structure
    yard_req = {
        "total_space_required_sqm": 0,
        "effective_storage_area_sqm": 0,
        "circulation_area_sqm": 0,
        "operational_area_sqm": 0,
        "unit_space_sqm": 0,
        "margin_percentage": 20,  # Default margin for flexibility
        "details": {}
    }
    
    # Calculate based on freight type
    if freight_type == "Container":
        # Container yard calculations
        unit_space = params["unit_size_sqm"]
        spacing_factor = params["spacing_factor"]
        stacking_height = params["stacking_height"]
        
        # Effective storage area
        storage_area = (peak_storage_units * unit_space * spacing_factor) / stacking_height
        
        # Circulation and operational areas
        circulation_area = storage_area * 0.4  # Typically 40% for container yards
        operational_area = storage_area * 0.15  # Equipment, offices, etc.
        
        yard_req["unit_space_sqm"] = unit_space * spacing_factor / stacking_height
        yard_req["effective_storage_area_sqm"] = storage_area
        yard_req["circulation_area_sqm"] = circulation_area
        yard_req["operational_area_sqm"] = operational_area
        yard_req["total_space_required_sqm"] = storage_area + circulation_area + operational_area
        
        yard_req["details"] = {
            "teu_capacity": peak_storage_units,
            "ground_slots": peak_storage_units / stacking_height,
            "stacking_height": stacking_height,
            "teu_per_sqm": peak_storage_units / storage_area if storage_area > 0 else 0
        }
        
    elif freight_type == "Bulk":
        # Bulk storage calculations
        unit_density = params["unit_density_tonnes_per_sqm"]
        stockpile_height = params["stockpile_height_m"]
        
        # Effective storage area with angle of repose considered
        effective_density = unit_density * stockpile_height / 3  # Approximation for conical stockpiles
        storage_area = peak_storage_units / effective_density
        
        # Circulation and operational areas
        circulation_area = storage_area * 0.3  # Typically 30% for bulk
        operational_area = storage_area * 0.1  # Equipment, offices, etc.
        
        yard_req["unit_space_sqm"] = 1 / effective_density
        yard_req["effective_storage_area_sqm"] = storage_area
        yard_req["circulation_area_sqm"] = circulation_area
        yard_req["operational_area_sqm"] = operational_area
        yard_req["total_space_required_sqm"] = storage_area + circulation_area + operational_area
        
        yard_req["details"] = {
            "tonnage_capacity": peak_storage_units,
            "stockpile_height_m": stockpile_height,
            "tonnes_per_sqm": effective_density
        }
        
    else:
        # Generic calculation for other freight types
        unit_space = params["unit_size_sqm"]
        spacing_factor = params["spacing_factor"]
        
        # Effective storage area
        storage_area = peak_storage_units * unit_space * spacing_factor
        
        # Circulation and operational areas
        circulation_area = storage_area * 0.35  # Typically 35% for general cargo
        operational_area = storage_area * 0.1  # Equipment, offices, etc.
        
        yard_req["unit_space_sqm"] = unit_space * spacing_factor
        yard_req["effective_storage_area_sqm"] = storage_area
        yard_req["circulation_area_sqm"] = circulation_area
        yard_req["operational_area_sqm"] = operational_area
        yard_req["total_space_required_sqm"] = storage_area + circulation_area + operational_area
        
        yard_req["details"] = {
            "unit_capacity": peak_storage_units,
            "space_per_unit_sqm": unit_space * spacing_factor
        }
    
    # Add margin for future growth and flexibility
    margin = yard_req["total_space_required_sqm"] * (yard_req["margin_percentage"] / 100)
    yard_req["total_space_required_with_margin_sqm"] = yard_req["total_space_required_sqm"] + margin
    
    return yard_req

def calculate_equipment_requirements(freight_type, annual_throughput, peak_storage, vessel_profile, operational_assumptions):
    """
    Calculate equipment requirements based on freight type and throughput
    
    Args:
        freight_type (str): Type of freight
        annual_throughput (float): Annual throughput in units
        peak_storage (int): Maximum number of units in storage
        vessel_profile (dict): Vessel profile data
        operational_assumptions (dict): Operational assumptions
        
    Returns:
        dict: Equipment requirements and specifications
    """
    equipment_req = {
        "handling_equipment": [],
        "inspection_equipment": [],
        "terminal_infrastructure": [],
        "total_equipment_count": 0
    }
    
    # Calculate daily throughput for equipment sizing
    daily_throughput = annual_throughput / 365
    
    # Handler productivity in units per hour per equipment
    handler_productivity = {
        "Automotive": 15,
        "Wind Components": 1,
        "RoRo (Roll-on/Roll-off)": 10,
        "Container": 15,
        "Bulk": 50,  # tonnes per hour
        "Break Bulk": 8
    }.get(freight_type, 10)
    
    # Working hours per day
    working_hours = 16  # Assume 2 shifts
    
    # Calculate primary handling equipment
    if freight_type == "Container":
        # Calculate equipment requirements
        daily_moves = daily_throughput * 2.5  # Each container typically requires 2.5 moves (discharge, yard, delivery)
        hourly_requirement = daily_moves / working_hours
        
        # RTG cranes (assuming each handles 15 containers per hour)
        rtg_count = max(1, round(hourly_requirement / 15))
        equipment_req["handling_equipment"].append({
            "equipment_type": "Rubber Tyred Gantry (RTG) Crane",
            "quantity": rtg_count,
            "unit_cost": 1200000,
            "total_cost": rtg_count * 1200000
        })
        
        # Reach stackers (backup and flexibility)
        reach_stacker_count = max(1, round(rtg_count * 0.5))
        equipment_req["handling_equipment"].append({
            "equipment_type": "Reach Stacker",
            "quantity": reach_stacker_count,
            "unit_cost": 450000,
            "total_cost": reach_stacker_count * 450000
        })
        
        # Terminal tractors
        terminal_tractor_count = max(2, round(hourly_requirement / 8))
        equipment_req["handling_equipment"].append({
            "equipment_type": "Terminal Tractor",
            "quantity": terminal_tractor_count,
            "unit_cost": 120000,
            "total_cost": terminal_tractor_count * 120000
        })
        
        # Container scanner (based on inspection percentage)
        if operational_assumptions["qa_percentage"] > 0:
            equipment_req["inspection_equipment"].append({
                "equipment_type": "Container Scanner",
                "quantity": 1,
                "unit_cost": 500000,
                "total_cost": 500000
            })
    
    elif freight_type == "Automotive":
        # For automotive terminals
        daily_moves = daily_throughput
        hourly_requirement = daily_moves / working_hours
        
        # Car transporters
        transporter_count = max(2, round(hourly_requirement / 8))
        equipment_req["handling_equipment"].append({
            "equipment_type": "Car Transporter",
            "quantity": transporter_count,
            "unit_cost": 150000,
            "total_cost": transporter_count * 150000
        })
        
        # Inspection bays
        inspection_percentage = operational_assumptions["qa_percentage"]
        daily_inspections = daily_throughput * (inspection_percentage / 100)
        inspection_bays = max(1, round(daily_inspections / 30))  # Assume each bay can handle 30 vehicles per day
        
        equipment_req["inspection_equipment"].append({
            "equipment_type": "Vehicle Inspection Bay",
            "quantity": inspection_bays,
            "unit_cost": 50000,
            "total_cost": inspection_bays * 50000
        })
    
    elif freight_type == "Bulk":
        # For bulk terminals
        daily_tonnes = daily_throughput
        hourly_requirement = daily_tonnes / working_hours
        
        # Conveyors
        conveyor_length_m = 300  # Assume 300m conveyor system
        equipment_req["handling_equipment"].append({
            "equipment_type": "Conveyor System",
            "quantity": 1,
            "unit_cost": conveyor_length_m * 5000,  # $5000 per meter
            "total_cost": conveyor_length_m * 5000
        })
        
        # Hoppers/loaders
        hopper_count = max(1, round(hourly_requirement / 150))
        equipment_req["handling_equipment"].append({
            "equipment_type": "Hopper/Loader",
            "quantity": hopper_count,
            "unit_cost": 200000,
            "total_cost": hopper_count * 200000
        })
        
        # Front-end loaders
        loader_count = max(2, round(peak_storage / 10000))
        equipment_req["handling_equipment"].append({
            "equipment_type": "Front-end Loader",
            "quantity": loader_count,
            "unit_cost": 180000,
            "total_cost": loader_count * 180000
        })
        
        # Testing lab
        if operational_assumptions["qa_percentage"] > 0:
            equipment_req["inspection_equipment"].append({
                "equipment_type": "Material Testing Lab",
                "quantity": 1,
                "unit_cost": 150000,
                "total_cost": 150000
            })
    
    elif freight_type == "Wind Components":
        # For wind component handling
        daily_units = daily_throughput
        
        # Specialized cranes
        crane_count = max(1, round(daily_units / 4))
        equipment_req["handling_equipment"].append({
            "equipment_type": "Heavy Lift Crane",
            "quantity": crane_count,
            "unit_cost": 2500000,
            "total_cost": crane_count * 2500000
        })
        
        # SPMTs (Self-Propelled Modular Transporters)
        spmt_count = max(2, round(daily_units / 2))
        equipment_req["handling_equipment"].append({
            "equipment_type": "SPMT",
            "quantity": spmt_count,
            "unit_cost": 800000,
            "total_cost": spmt_count * 800000
        })
        
        # Inspection equipment
        equipment_req["inspection_equipment"].append({
            "equipment_type": "Component Inspection Equipment",
            "quantity": 1,
            "unit_cost": 200000,
            "total_cost": 200000
        })
    
    elif freight_type == "RoRo (Roll-on/Roll-off)" or freight_type == "Break Bulk":
        # For RoRo and Break Bulk
        daily_units = daily_throughput
        hourly_requirement = daily_units / working_hours
        
        # Forklifts
        forklift_count = max(2, round(hourly_requirement / 5))
        equipment_req["handling_equipment"].append({
            "equipment_type": "Forklift (Various Capacities)",
            "quantity": forklift_count,
            "unit_cost": 80000,
            "total_cost": forklift_count * 80000
        })
        
        # Terminal tractors
        tractor_count = max(2, round(hourly_requirement / 6))
        equipment_req["handling_equipment"].append({
            "equipment_type": "Terminal Tractor",
            "quantity": tractor_count,
            "unit_cost": 120000,
            "total_cost": tractor_count * 120000
        })
        
        # Mobile cranes
        crane_count = max(1, round(hourly_requirement / 8))
        equipment_req["handling_equipment"].append({
            "equipment_type": "Mobile Crane",
            "quantity": crane_count,
            "unit_cost": 350000,
            "total_cost": crane_count * 350000
        })
        
        # Inspection area
        if operational_assumptions["qa_percentage"] > 0:
            equipment_req["inspection_equipment"].append({
                "equipment_type": "Cargo Inspection Area",
                "quantity": 1,
                "unit_cost": 75000,
                "total_cost": 75000
            })
    
    # Common terminal infrastructure for all types
    # Linkspan/ramp based on discharge method
    if vessel_profile["discharge_method"] in ["Direct Ramp", "RoRo"]:
        equipment_req["terminal_infrastructure"].append({
            "equipment_type": "Linkspan/Ramp",
            "quantity": 1,
            "unit_cost": 1500000,
            "total_cost": 1500000
        })
    
    # Gates and security systems
    equipment_req["terminal_infrastructure"].append({
        "equipment_type": "Terminal Gate System",
        "quantity": 1,
        "unit_cost": 350000,
        "total_cost": 350000
    })
    
    # Terminal operating system
    equipment_req["terminal_infrastructure"].append({
        "equipment_type": "Terminal Operating System",
        "quantity": 1,
        "unit_cost": 500000,
        "total_cost": 500000
    })
    
    # Calculate total equipment count and cost
    total_count = 0
    total_cost = 0
    
    for category in ["handling_equipment", "inspection_equipment", "terminal_infrastructure"]:
        for item in equipment_req[category]:
            total_count += item["quantity"]
            total_cost += item["total_cost"]
    
    equipment_req["total_equipment_count"] = total_count
    equipment_req["total_equipment_cost"] = total_cost
    
    return equipment_req

def calculate_capex_estimates(yard_requirements, equipment_requirements, site_constraints):
    """
    Calculate Capital Expenditure (CapEx) estimates based on yard and equipment requirements
    
    Args:
        yard_requirements (dict): Yard space requirements
        equipment_requirements (dict): Equipment requirements
        site_constraints (dict): Site constraints from user input
        
    Returns:
        dict: CapEx estimates and breakdown
    """
    capex = {
        "yard_development": {},
        "equipment": {},
        "buildings": {},
        "other": {},
        "total_capex": 0
    }
    
    # Yard development costs
    yard_area = yard_requirements["total_space_required_with_margin_sqm"]
    paving_cost_per_sqm = 120  # Average cost for heavy-duty industrial paving
    
    capex["yard_development"]["paving"] = {
        "description": "Heavy-Duty Terminal Paving",
        "quantity_sqm": yard_area,
        "unit_cost_per_sqm": paving_cost_per_sqm,
        "total_cost": yard_area * paving_cost_per_sqm
    }
    
    # Drainage and utilities
    drainage_cost_per_sqm = 30
    capex["yard_development"]["drainage"] = {
        "description": "Drainage and Utilities",
        "quantity_sqm": yard_area,
        "unit_cost_per_sqm": drainage_cost_per_sqm,
        "total_cost": yard_area * drainage_cost_per_sqm
    }
    
    # Yard lighting
    lighting_cost_per_sqm = 15
    capex["yard_development"]["lighting"] = {
        "description": "Yard Lighting System",
        "quantity_sqm": yard_area,
        "unit_cost_per_sqm": lighting_cost_per_sqm,
        "total_cost": yard_area * lighting_cost_per_sqm
    }
    
    # Fencing and security
    perimeter = 4 * (yard_area ** 0.5)  # Approximate perimeter (assuming square)
    fencing_cost_per_m = 250
    capex["yard_development"]["fencing"] = {
        "description": "Perimeter Fencing and Security",
        "quantity_m": perimeter,
        "unit_cost_per_m": fencing_cost_per_m,
        "total_cost": perimeter * fencing_cost_per_m
    }
    
    # Equipment costs (from equipment requirements)
    capex["equipment"]["handling_equipment"] = {
        "description": "Cargo Handling Equipment",
        "items": len(equipment_requirements["handling_equipment"]),
        "total_cost": sum(item["total_cost"] for item in equipment_requirements["handling_equipment"])
    }
    
    capex["equipment"]["inspection_equipment"] = {
        "description": "Cargo Inspection Equipment",
        "items": len(equipment_requirements["inspection_equipment"]),
        "total_cost": sum(item["total_cost"] for item in equipment_requirements["inspection_equipment"])
    }
    
    capex["equipment"]["terminal_infrastructure"] = {
        "description": "Terminal Infrastructure",
        "items": len(equipment_requirements["terminal_infrastructure"]),
        "total_cost": sum(item["total_cost"] for item in equipment_requirements["terminal_infrastructure"])
    }
    
    # Buildings
    # Office and staff facilities (based on yard size)
    office_size_sqm = min(1000, max(200, yard_area * 0.01))  # 1% of yard area, min 200sqm, max 1000sqm
    office_cost_per_sqm = 2000
    capex["buildings"]["office"] = {
        "description": "Office and Staff Facilities",
        "quantity_sqm": office_size_sqm,
        "unit_cost_per_sqm": office_cost_per_sqm,
        "total_cost": office_size_sqm * office_cost_per_sqm
    }
    
    # Maintenance workshop
    workshop_size_sqm = min(500, max(100, yard_area * 0.005))  # 0.5% of yard area
    workshop_cost_per_sqm = 1800
    capex["buildings"]["workshop"] = {
        "description": "Maintenance Workshop",
        "quantity_sqm": workshop_size_sqm,
        "unit_cost_per_sqm": workshop_cost_per_sqm,
        "total_cost": workshop_size_sqm * workshop_cost_per_sqm
    }
    
    # Other costs
    # Design and engineering (5% of total)
    subtotal = (
        sum(item["total_cost"] for item in capex["yard_development"].values()) +
        sum(item["total_cost"] for item in capex["equipment"].values()) +
        sum(item["total_cost"] for item in capex["buildings"].values())
    )
    
    design_percentage = 5
    design_cost = subtotal * (design_percentage / 100)
    capex["other"]["design"] = {
        "description": "Design and Engineering",
        "percentage": design_percentage,
        "total_cost": design_cost
    }
    
    # Contingency (15% of total)
    contingency_percentage = 15
    contingency_cost = subtotal * (contingency_percentage / 100)
    capex["other"]["contingency"] = {
        "description": "Contingency",
        "percentage": contingency_percentage,
        "total_cost": contingency_cost
    }
    
    # Calculate total CapEx
    total_capex = (
        subtotal +
        design_cost +
        contingency_cost
    )
    
    capex["total_capex"] = total_capex
    
    # Calculate key metrics
    capex["metrics"] = {
        "capex_per_sqm": total_capex / yard_area if yard_area > 0 else 0,
        "equipment_percentage": sum(item["total_cost"] for item in capex["equipment"].values()) / total_capex * 100 if total_capex > 0 else 0,
        "civil_works_percentage": (sum(item["total_cost"] for item in capex["yard_development"].values()) + 
                                 sum(item["total_cost"] for item in capex["buildings"].values())) / total_capex * 100 if total_capex > 0 else 0,
        "other_costs_percentage": (design_cost + contingency_cost) / total_capex * 100 if total_capex > 0 else 0
    }
    
    return capex

def generate_asset_calculations(freight_data, simulation_results):
    """
    Generate comprehensive asset calculations based on freight data and simulation results
    
    Args:
        freight_data (dict): User input data
        simulation_results (dict): Results from the simulation
        
    Returns:
        dict: Complete asset calculations
    """
    # Extract required data
    freight_type = freight_data["freight_type"]
    peak_storage_units = simulation_results.get("peak_storage_units", 1000)  # Default if not available
    
    # Calculate annual throughput from simulation results or use vessel profile data
    if "annual_throughput" in simulation_results:
        # Use pre-calculated annual throughput if available
        annual_throughput = simulation_results["annual_throughput"]
    else:
        # Calculate from daily throughput, with fallback to vessel-based calculation
        daily_throughput = simulation_results.get("throughput_per_day", 0)
        
        if daily_throughput > 0:
            annual_throughput = daily_throughput * 365
        else:
            # Calculate from vessel size and frequency as a fallback
            vessel_size = freight_data["vessel_profile"].get("vessel_size", 1000)
            visits_per_week = freight_data["vessel_profile"].get("visits_per_week", 1)
            annual_throughput = vessel_size * visits_per_week * 52
    
    # Print debug information
    print(f"DEBUG - Asset calculator throughput calculation:")
    print(f"DEBUG - Peak storage units: {peak_storage_units}")
    print(f"DEBUG - Annual throughput: {annual_throughput}")
    
    # Get process parameters from simulation
    process_params = {}
    if "process_flow" in freight_data:
        if isinstance(freight_data["process_flow"], dict):
            process_params = freight_data["process_flow"].get("parameters", {})
            if not process_params and "parameters" not in freight_data["process_flow"]:
                # The process_flow itself might be the parameters
                process_params = freight_data["process_flow"]
    
    # Calculate yard requirements
    yard_requirements = calculate_yard_requirements(
        freight_type,
        peak_storage_units,
        process_params
    )
    
    # Calculate equipment requirements
    equipment_requirements = calculate_equipment_requirements(
        freight_type,
        annual_throughput,
        peak_storage_units,
        freight_data["vessel_profile"],
        freight_data["operational_assumptions"]
    )
    
    # Calculate CapEx estimates
    capex_estimates = calculate_capex_estimates(
        yard_requirements,
        equipment_requirements,
        freight_data["site_constraints"]
    )
    
    # Compile results
    asset_calculations = {
        "freight_type": freight_type,
        "annual_throughput": annual_throughput,
        "peak_storage_units": peak_storage_units,
        "yard_requirements": yard_requirements,
        "equipment_requirements": equipment_requirements,
        "capex_estimates": capex_estimates
    }
    
    return asset_calculations

"""
Export Utilities for DFEDT Application

This module contains functions for exporting simulation results and reports
to PDF and Excel formats.
"""

import pandas as pd
import io
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.pdfgen import canvas
import base64
from datetime import datetime
from utils.visualization import (
    create_process_flow_diagram, 
    create_bottleneck_chart, 
    create_utilization_chart,
    create_capex_breakdown_pie,
    create_yard_area_breakdown,
    create_capacity_gauge_chart,
    create_layout_visualization
)

def generate_pdf_report(freight_data, process_flow, simulation_results, asset_calculations):
    """
    Generate a comprehensive PDF report of the DFEDT analysis
    
    Args:
        freight_data (dict): User input data
        process_flow (dict): Process flow data
        simulation_results (dict): Simulation results
        asset_calculations (dict): Asset calculation results
        
    Returns:
        bytes: PDF file as bytes
    """
    # Create buffer for PDF
    buffer = io.BytesIO()
    
    # Create the PDF document
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=1.5*cm,
        rightMargin=1.5*cm,
        topMargin=1.5*cm,
        bottomMargin=1.5*cm,
        title="Digital Front-End Decision Tool Report"
    )
    
    # Get styles
    styles = getSampleStyleSheet()
    
    # Create custom styles
    styles.add(ParagraphStyle(
        name='Title',
        parent=styles['Heading1'],
        fontSize=16,
        alignment=1,  # Center
        spaceAfter=12
    ))
    styles.add(ParagraphStyle(
        name='SectionTitle',
        parent=styles['Heading2'],
        fontSize=14,
        spaceBefore=12,
        spaceAfter=6
    ))
    styles.add(ParagraphStyle(
        name='SubsectionTitle',
        parent=styles['Heading3'],
        fontSize=12,
        spaceBefore=8,
        spaceAfter=4
    ))
    styles.add(ParagraphStyle(
        name='Body',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6
    ))
    styles.add(ParagraphStyle(
        name='TableHeader',
        parent=styles['Normal'],
        fontSize=10,
        alignment=1,  # Center
        textColor=colors.white,
        backColor=colors.darkblue
    ))
    
    # Start building the document content
    content = []
    
    # Title and date
    content.append(Paragraph("Digital Front-End Decision Tool Report", styles['Title']))
    content.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y at %H:%M')}", styles['Normal']))
    content.append(Spacer(1, 0.5*cm))
    
    # Summary section
    content.append(Paragraph("Project Summary", styles['SectionTitle']))
    
    # Summary table data
    summary_data = [
        ["Freight Type:", freight_data["freight_type"]],
        ["Vessel Size:", f"{freight_data['vessel_profile']['vessel_size']:,} units"],
        ["Visits per Week:", f"{freight_data['vessel_profile']['visits_per_week']} visits"],
        ["Discharge Method:", freight_data["vessel_profile"]["discharge_method"]],
        ["Dwell Time:", f"{freight_data['operational_assumptions']['dwell_time_days']} days"],
        ["Land Available:", f"{freight_data['site_constraints']['land_available_sqm']:,} sqm"],
        ["Expected Annual Throughput:", f"{freight_data['commercial_scenario']['expected_annual_throughput']:,} units"],
        ["Simulated Annual Throughput:", f"{simulation_results.get('throughput_per_day', 0) * 365:,.0f} units"],
        ["Required Yard Area:", f"{asset_calculations['yard_requirements']['total_space_required_with_margin_sqm']:,.0f} sqm"],
        ["Total CapEx Estimate:", f"${asset_calculations['capex_estimates']['total_capex']:,.0f}"]
    ]
    
    # Create summary table
    summary_table = Table(summary_data, colWidths=[4*cm, 7*cm])
    summary_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
    ]))
    
    content.append(summary_table)
    content.append(Spacer(1, 0.5*cm))
    
    # Create process flow diagram
    content.append(Paragraph("1. Process Flow Analysis", styles['SectionTitle']))
    content.append(Paragraph("Value Stream Map for Freight Operations", styles['SubsectionTitle']))
    
    # Generate the process flow diagram
    process_diagram = create_process_flow_diagram(process_flow)
    process_img = Image(io.BytesIO(process_diagram), width=16*cm, height=8*cm)
    content.append(process_img)
    content.append(Spacer(1, 0.5*cm))
    
    # Process details table
    content.append(Paragraph("Process Step Details", styles['SubsectionTitle']))
    
    process_headers = ["Step", "Type", "Processing Time"]
    process_data = [process_headers]
    
    for node in process_flow["nodes"]:
        # Calculate time if it's an expression
        if isinstance(node["time"], str):
            try:
                time_value = eval(node["time"], {}, process_flow["parameters"])
            except:
                time_value = node["time"]  # Keep as string if can't evaluate
        else:
            time_value = node["time"]
        
        # Format time for display
        if time_value == 0:
            time_display = "N/A"
        else:
            time_display = f"{time_value:.2f} hours"
            
        process_data.append([
            node["name"],
            node["type"].capitalize(),
            time_display
        ])
    
    process_table = Table(process_data, colWidths=[7*cm, 4*cm, 4*cm])
    process_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    
    content.append(process_table)
    content.append(PageBreak())
    
    # Simulation results section
    content.append(Paragraph("2. Simulation Results", styles['SectionTitle']))
    
    # Simulation KPIs
    sim_kpi_data = [
        ["Simulation Period:", f"{simulation_results.get('simulation_duration_days', 30):.1f} days"],
        ["Daily Throughput:", f"{simulation_results.get('throughput_per_day', 0):.1f} units/day"],
        ["Annual Throughput Capacity:", f"{simulation_results.get('throughput_per_day', 0) * 365:,.0f} units/year"],
        ["Average Cycle Time:", f"{simulation_results.get('avg_cycle_time_hours', 0):.2f} hours"],
        ["Peak Storage Required:", f"{simulation_results.get('peak_storage_units', 0):,} units"],
        ["Completion Rate:", f"{simulation_results.get('completion_rate', 0) * 100:.1f}%"]
    ]
    
    sim_kpi_table = Table(sim_kpi_data, colWidths=[6*cm, 5*cm])
    sim_kpi_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
    ]))
    
    content.append(sim_kpi_table)
    content.append(Spacer(1, 0.5*cm))
    
    # Bottleneck analysis
    content.append(Paragraph("Bottleneck Analysis", styles['SubsectionTitle']))
    
    # Generate bottleneck chart
    bottleneck_chart = create_bottleneck_chart(simulation_results.get('bottlenecks', []))
    bottleneck_img = Image(io.BytesIO(bottleneck_chart), width=14*cm, height=7*cm)
    content.append(bottleneck_img)
    
    # Resource utilization
    content.append(Paragraph("Resource Utilization", styles['SubsectionTitle']))
    
    # Generate utilization chart
    utilization_chart = create_utilization_chart(simulation_results.get('utilization', []))
    utilization_img = Image(io.BytesIO(utilization_chart), width=14*cm, height=7*cm)
    content.append(utilization_img)
    content.append(PageBreak())
    
    # Asset requirements section
    content.append(Paragraph("3. Asset Requirements", styles['SectionTitle']))
    
    # Yard requirements
    content.append(Paragraph("Yard Space Requirements", styles['SubsectionTitle']))
    
    # Generate yard area breakdown chart
    yard_chart = create_yard_area_breakdown(asset_calculations['yard_requirements'])
    yard_img = Image(io.BytesIO(yard_chart), width=10*cm, height=8*cm)
    
    # Add simple layout visualization
    layout_chart = create_layout_visualization(
        asset_calculations['yard_requirements'],
        asset_calculations['equipment_requirements'],
        freight_data["freight_type"]
    )
    layout_img = Image(io.BytesIO(layout_chart), width=12*cm, height=8*cm)
    
    # Create a table to hold the two charts side by side
    charts_table = Table([[yard_img, layout_img]])
    charts_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    
    content.append(charts_table)
    content.append(Spacer(1, 0.25*cm))
    
    # Equipment requirements
    content.append(Paragraph("Equipment Requirements", styles['SubsectionTitle']))
    
    # Combine all equipment into a single table
    equipment_headers = ["Equipment Type", "Quantity", "Unit Cost", "Total Cost"]
    equipment_data = [equipment_headers]
    
    for category in ["handling_equipment", "inspection_equipment", "terminal_infrastructure"]:
        for item in asset_calculations['equipment_requirements'][category]:
            equipment_data.append([
                item["equipment_type"],
                item["quantity"],
                f"${item['unit_cost']:,}",
                f"${item['total_cost']:,}"
            ])
    
    # Add a total row
    equipment_data.append([
        "TOTAL",
        asset_calculations['equipment_requirements']['total_equipment_count'],
        "",
        f"${asset_calculations['equipment_requirements']['total_equipment_cost']:,}"
    ])
    
    equipment_table = Table(equipment_data, colWidths=[8*cm, 2*cm, 4*cm, 4*cm])
    equipment_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        # Format the total row
        ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
    ]))
    
    content.append(equipment_table)
    content.append(PageBreak())
    
    # CapEx section
    content.append(Paragraph("4. Capital Expenditure (CapEx) Analysis", styles['SectionTitle']))
    
    # Generate CapEx breakdown chart
    capex_chart = create_capex_breakdown_pie(asset_calculations['capex_estimates'])
    capex_img = Image(io.BytesIO(capex_chart), width=10*cm, height=8*cm)
    
    # Generate capacity gauge chart
    capacity_chart = create_capacity_gauge_chart(
        freight_data['commercial_scenario']['expected_annual_throughput'],
        simulation_results.get('throughput_per_day', 0) * 365
    )
    capacity_img = Image(io.BytesIO(capacity_chart), width=10*cm, height=8*cm)
    
    # Create a table to hold the two charts side by side
    charts_table = Table([[capex_img, capacity_img]])
    charts_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    
    content.append(charts_table)
    content.append(Spacer(1, 0.25*cm))
    
    # CapEx breakdown table (simplified)
    content.append(Paragraph("CapEx Breakdown", styles['SubsectionTitle']))
    
    capex_categories = {
        "yard_development": "Yard Development",
        "equipment": "Equipment",
        "buildings": "Buildings",
        "other": "Other Costs"
    }
    
    capex_headers = ["Category", "Cost", "Percentage"]
    capex_data = [capex_headers]
    
    total_capex = asset_calculations['capex_estimates']['total_capex']
    
    for cat_key, cat_name in capex_categories.items():
        category_total = sum(item["total_cost"] for item in asset_calculations['capex_estimates'][cat_key].values())
        percentage = category_total / total_capex * 100 if total_capex > 0 else 0
        
        capex_data.append([
            cat_name,
            f"${category_total:,.0f}",
            f"{percentage:.1f}%"
        ])
    
    # Add a total row
    capex_data.append([
        "TOTAL",
        f"${total_capex:,.0f}",
        "100%"
    ])
    
    capex_table = Table(capex_data, colWidths=[6*cm, 6*cm, 3*cm])
    capex_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        # Format the total row
        ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
    ]))
    
    content.append(capex_table)
    content.append(Spacer(1, 0.5*cm))
    
    # Key metrics
    content.append(Paragraph("CapEx Metrics", styles['SubsectionTitle']))
    
    metrics_data = [
        ["Metric", "Value"],
        ["CapEx per Square Meter", f"${total_capex / asset_calculations['yard_requirements']['total_space_required_with_margin_sqm']:.2f}/sqm"],
        ["CapEx per Annual Unit", f"${total_capex / (simulation_results.get('throughput_per_day', 1) * 365):.2f}/unit"],
        ["Equipment as % of Total", f"{asset_calculations['capex_estimates']['metrics']['equipment_percentage']:.1f}%"],
        ["Civil Works as % of Total", f"{asset_calculations['capex_estimates']['metrics']['civil_works_percentage']:.1f}%"]
    ]
    
    metrics_table = Table(metrics_data, colWidths=[7*cm, 6*cm])
    metrics_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    
    content.append(metrics_table)
    content.append(PageBreak())
    
    # Recommendations section
    content.append(Paragraph("5. Recommendations and Conclusions", styles['SectionTitle']))
    
    # Generate recommendations based on analysis
    recommendations = []
    
    # Capacity recommendations
    expected_throughput = freight_data['commercial_scenario']['expected_annual_throughput']
    simulated_throughput = simulation_results.get('throughput_per_day', 0) * 365
    capacity_percentage = (simulated_throughput / expected_throughput) * 100 if expected_throughput > 0 else 0
    
    if capacity_percentage < 70:
        recommendations.append("Critical Capacity Issue: The current configuration can't meet the expected throughput. Consider increasing discharge rate or adding more resources.")
    elif capacity_percentage < 100:
        recommendations.append("Capacity Warning: The system is operating below expected throughput requirements. Review bottlenecks and consider process improvements.")
    else:
        recommendations.append("Sufficient Capacity: The simulated system can handle the expected throughput volumes.")
    
    # Bottleneck recommendations
    if simulation_results.get('bottlenecks', []):
        top_bottleneck = simulation_results['bottlenecks'][0]
        recommendations.append(f"Key Bottleneck: '{top_bottleneck['node_name']}' is causing significant delays. Consider adding capacity to this process.")
    
    # Land recommendations
    available_land = freight_data["site_constraints"]["land_available_sqm"]
    required_land = asset_calculations['yard_requirements']['total_space_required_with_margin_sqm']
    
    if required_land > available_land:
        recommendations.append(f"Land Constraint: Required space ({required_land:,.0f} sqm) exceeds available land ({available_land:,} sqm). Consider reducing dwell time or optimizing storage.")
    
    # Add freight-specific recommendations
    if freight_data["freight_type"] == "Container":
        recommendations.append("Consider using RTGs or RMGs for higher stacking and density to maximize land use.")
    elif freight_data["freight_type"] == "Bulk":
        recommendations.append("Design stockpiles with optimal angles of repose to maximize storage density.")
    elif freight_data["freight_type"] == "Automotive":
        recommendations.append("Implement block spacing that allows for efficient retrieval without excessive shifting.")
    
    # Create a bullet point list of recommendations
    content.append(Paragraph("Based on the analysis, we recommend:", styles['Body']))
    
    for rec in recommendations:
        content.append(Paragraph(f"• {rec}", styles['Body']))
    
    content.append(Spacer(1, 0.5*cm))
    
    # Conclusion
    content.append(Paragraph("Conclusion", styles['SubsectionTitle']))
    
    # Generate a conclusion based on all the analysis
    conclusion_text = f"""
    This analysis for a {freight_data["freight_type"]} terminal has identified the key operational parameters, 
    spatial requirements, and capital costs to handle an annual throughput of {expected_throughput:,} units. 
    The simulation indicates that with the current configuration, the terminal can achieve {simulated_throughput:,.0f} units 
    per year ({capacity_percentage:.1f}% of the target).
    
    The capital investment required is estimated at ${total_capex:,.0f}, with a required land area of {required_land:,.0f} 
    square meters. The key to operational success will be managing the dwell time of {freight_data["operational_assumptions"]["dwell_time_days"]} days 
    and ensuring efficient handling through the identified bottlenecks.
    
    This report provides a foundation for detailed design and financial planning for the terminal development.
    """
    
    content.append(Paragraph(conclusion_text, styles['Body']))
    
    # Generate the PDF document
    doc.build(content)
    
    # Get the PDF data
    pdf_data = buffer.getvalue()
    buffer.close()
    
    return pdf_data

def generate_excel_report(freight_data, process_flow, simulation_results, asset_calculations):
    """
    Generate a comprehensive Excel report of the DFEDT analysis
    
    Args:
        freight_data (dict): User input data
        process_flow (dict): Process flow data
        simulation_results (dict): Simulation results
        asset_calculations (dict): Asset calculation results
        
    Returns:
        bytes: Excel file as bytes
    """
    # Create an Excel writer
    buffer = io.BytesIO()
    writer = pd.ExcelWriter(buffer, engine='xlsxwriter')
    
    # Create worksheets
    workbook = writer.book
    
    # Create formats
    header_format = workbook.add_format({
        'bold': True,
        'bg_color': '#0078D7',
        'font_color': 'white',
        'align': 'center',
        'valign': 'vcenter',
        'border': 1
    })
    
    subheader_format = workbook.add_format({
        'bold': True,
        'bg_color': '#DAEEFC',
        'align': 'left',
        'valign': 'vcenter',
        'border': 1
    })
    
    cell_format = workbook.add_format({
        'align': 'left',
        'valign': 'vcenter',
        'border': 1
    })
    
    number_format = workbook.add_format({
        'align': 'right',
        'valign': 'vcenter',
        'border': 1,
        'num_format': '#,##0'
    })
    
    currency_format = workbook.add_format({
        'align': 'right',
        'valign': 'vcenter',
        'border': 1,
        'num_format': '$#,##0'
    })
    
    percent_format = workbook.add_format({
        'align': 'right',
        'valign': 'vcenter',
        'border': 1,
        'num_format': '0.0%'
    })
    
    # 1. Summary Sheet
    summary_df = pd.DataFrame({
        'Parameter': [
            'Freight Type',
            'Vessel Size',
            'Visits per Week',
            'Discharge Method',
            'Discharge Rate (units/hour)',
            'Dwell Time (days)',
            'QA Inspection Percentage',
            'Land Available (sqm)',
            'Expected Annual Throughput',
            'Simulated Annual Throughput',
            'Peak Storage Required (units)',
            'Total Space Required (sqm)',
            'Total CapEx Estimate',
            'CapEx per Annual Unit'
        ],
        'Value': [
            freight_data["freight_type"],
            freight_data["vessel_profile"]["vessel_size"],
            freight_data["vessel_profile"]["visits_per_week"],
            freight_data["vessel_profile"]["discharge_method"],
            freight_data["vessel_profile"]["discharge_units_per_hour"],
            freight_data["operational_assumptions"]["dwell_time_days"],
            freight_data["operational_assumptions"]["qa_percentage"],
            freight_data["site_constraints"]["land_available_sqm"],
            freight_data["commercial_scenario"]["expected_annual_throughput"],
            simulation_results.get('throughput_per_day', 0) * 365,
            simulation_results.get('peak_storage_units', 0),
            asset_calculations['yard_requirements']['total_space_required_with_margin_sqm'],
            asset_calculations['capex_estimates']['total_capex'],
            asset_calculations['capex_estimates']['total_capex'] / (simulation_results.get('throughput_per_day', 1) * 365)
        ]
    })
    
    summary_df.to_excel(writer, sheet_name='Summary', index=False)
    summary_sheet = writer.sheets['Summary']
    summary_sheet.set_column('A:A', 30)
    summary_sheet.set_column('B:B', 20)
    
    # Apply formats
    for i in range(len(summary_df)):
        if i in [1, 2, 4, 5, 6, 7, 8, 9, 10, 11]:  # numeric values
            summary_sheet.write(i+1, 1, summary_df.iloc[i, 1], number_format)
        elif i in [12, 13]:  # currency values
            summary_sheet.write(i+1, 1, summary_df.iloc[i, 1], currency_format)
        else:
            summary_sheet.write(i+1, 1, summary_df.iloc[i, 1], cell_format)
    
    # Apply header format
    summary_sheet.write('A1', 'Parameter', header_format)
    summary_sheet.write('B1', 'Value', header_format)
    
    # 2. Process Flow Sheet
    process_df = pd.DataFrame({
        'Node ID': [node['id'] for node in process_flow['nodes']],
        'Name': [node['name'] for node in process_flow['nodes']],
        'Type': [node['type'] for node in process_flow['nodes']],
        'Processing Time': [node['time'] for node in process_flow['nodes']]
    })
    
    process_df.to_excel(writer, sheet_name='Process Flow', index=False)
    process_sheet = writer.sheets['Process Flow']
    process_sheet.set_column('A:A', 15)
    process_sheet.set_column('B:B', 25)
    process_sheet.set_column('C:C', 12)
    process_sheet.set_column('D:D', 20)
    
    # Apply formats
    for row in range(len(process_df)):
        for col in range(process_df.shape[1]):
            if col == 0:  # ID column
                process_sheet.write(row+1, col, process_df.iloc[row, col], cell_format)
            else:
                process_sheet.write(row+1, col, process_df.iloc[row, col], cell_format)
    
    # Apply header format
    for col in range(process_df.shape[1]):
        process_sheet.write(0, col, process_df.columns[col], header_format)
    
    # Add edges as a separate section
    process_sheet.write(len(process_df) + 2, 0, 'Process Connections', subheader_format)
    process_sheet.write(len(process_df) + 3, 0, 'From', header_format)
    process_sheet.write(len(process_df) + 3, 1, 'To', header_format)
    process_sheet.write(len(process_df) + 3, 2, 'Condition', header_format)
    
    for i, edge in enumerate(process_flow['edges']):
        row = len(process_df) + 4 + i
        process_sheet.write(row, 0, edge['from'], cell_format)
        process_sheet.write(row, 1, edge['to'], cell_format)
        process_sheet.write(row, 2, edge.get('condition', 'N/A'), cell_format)
    
    # 3. Simulation Results Sheet
    # Create the bottlenecks dataframe
    bottlenecks_df = pd.DataFrame({
        'Process': [b['node_name'] for b in simulation_results.get('bottlenecks', [])],
        'Average Wait Time (hours)': [b['avg_wait_time'] for b in simulation_results.get('bottlenecks', [])]
    }) if simulation_results.get('bottlenecks', []) else pd.DataFrame(columns=['Process', 'Average Wait Time (hours)'])
    
    # Create the utilization dataframe
    utilization_df = pd.DataFrame({
        'Process': [u['node_name'] for u in simulation_results.get('utilization', [])],
        'Utilization (%)': [u['utilization_percentage'] / 100 for u in simulation_results.get('utilization', [])]
    }) if simulation_results.get('utilization', []) else pd.DataFrame(columns=['Process', 'Utilization (%)'])
    
    # Create the queue lengths dataframe
    queue_df = pd.DataFrame({
        'Process': [q['node_name'] for q in simulation_results.get('max_queue_lengths', [])],
        'Max Queue Length': [q['max_queue'] for q in simulation_results.get('max_queue_lengths', [])]
    }) if simulation_results.get('max_queue_lengths', []) else pd.DataFrame(columns=['Process', 'Max Queue Length'])
    
    # Write summary of simulation results
    sim_summary = pd.DataFrame({
        'Metric': [
            'Simulation Duration (days)',
            'Total Entities',
            'Completed Entities',
            'Completion Rate',
            'Daily Throughput (units)',
            'Annual Throughput (units)',
            'Average Cycle Time (hours)',
            'Maximum Cycle Time (hours)',
            'Peak Storage Units'
        ],
        'Value': [
            simulation_results.get('simulation_duration_days', 30),
            simulation_results.get('total_entities', 0),
            simulation_results.get('completed_entities', 0),
            simulation_results.get('completion_rate', 0),
            simulation_results.get('throughput_per_day', 0),
            simulation_results.get('throughput_per_day', 0) * 365,
            simulation_results.get('avg_cycle_time_hours', 0),
            simulation_results.get('max_cycle_time_hours', 0),
            simulation_results.get('peak_storage_units', 0)
        ]
    })
    
    sim_summary.to_excel(writer, sheet_name='Simulation Results', index=False)
    sim_sheet = writer.sheets['Simulation Results']
    sim_sheet.set_column('A:A', 30)
    sim_sheet.set_column('B:B', 20)
    
    # Apply formats to summary
    for i in range(len(sim_summary)):
        if i == 3:  # completion rate is percentage
            sim_sheet.write(i+1, 1, sim_summary.iloc[i, 1], percent_format)
        else:
            sim_sheet.write(i+1, 1, sim_summary.iloc[i, 1], number_format)
    
    # Apply header format
    sim_sheet.write('A1', 'Metric', header_format)
    sim_sheet.write('B1', 'Value', header_format)
    
    # Write bottlenecks section
    sim_sheet.write(len(sim_summary) + 2, 0, 'Bottleneck Analysis', subheader_format)
    
    if not bottlenecks_df.empty:
        for i, col in enumerate(bottlenecks_df.columns):
            sim_sheet.write(len(sim_summary) + 3, i, col, header_format)
        
        for row in range(len(bottlenecks_df)):
            row_idx = len(sim_summary) + 4 + row
            sim_sheet.write(row_idx, 0, bottlenecks_df.iloc[row, 0], cell_format)
            sim_sheet.write(row_idx, 1, bottlenecks_df.iloc[row, 1], number_format)
    else:
        sim_sheet.write(len(sim_summary) + 3, 0, 'No significant bottlenecks detected', cell_format)
    
    # Write utilization section
    utilization_start_row = len(sim_summary) + 5 + len(bottlenecks_df)
    sim_sheet.write(utilization_start_row, 0, 'Resource Utilization', subheader_format)
    
    if not utilization_df.empty:
        for i, col in enumerate(utilization_df.columns):
            sim_sheet.write(utilization_start_row + 1, i, col, header_format)
        
        for row in range(len(utilization_df)):
            row_idx = utilization_start_row + 2 + row
            sim_sheet.write(row_idx, 0, utilization_df.iloc[row, 0], cell_format)
            sim_sheet.write(row_idx, 1, utilization_df.iloc[row, 1], percent_format)
    else:
        sim_sheet.write(utilization_start_row + 1, 0, 'No utilization data available', cell_format)
    
    # Write queue lengths section
    queue_start_row = utilization_start_row + 3 + len(utilization_df)
    sim_sheet.write(queue_start_row, 0, 'Maximum Queue Lengths', subheader_format)
    
    if not queue_df.empty:
        for i, col in enumerate(queue_df.columns):
            sim_sheet.write(queue_start_row + 1, i, col, header_format)
        
        for row in range(len(queue_df)):
            row_idx = queue_start_row + 2 + row
            sim_sheet.write(row_idx, 0, queue_df.iloc[row, 0], cell_format)
            sim_sheet.write(row_idx, 1, queue_df.iloc[row, 1], number_format)
    else:
        sim_sheet.write(queue_start_row + 1, 0, 'No queue length data available', cell_format)
    
    # 4. Yard Requirements Sheet
    yard_summary = pd.DataFrame({
        'Area Type': [
            'Effective Storage Area',
            'Circulation Area',
            'Operational Area',
            'Total Area (without margin)',
            'Margin (20%)',
            'Total Area (with margin)'
        ],
        'Area (sqm)': [
            asset_calculations['yard_requirements']['effective_storage_area_sqm'],
            asset_calculations['yard_requirements']['circulation_area_sqm'],
            asset_calculations['yard_requirements']['operational_area_sqm'],
            asset_calculations['yard_requirements']['total_space_required_sqm'],
            asset_calculations['yard_requirements']['total_space_required_with_margin_sqm'] - asset_calculations['yard_requirements']['total_space_required_sqm'],
            asset_calculations['yard_requirements']['total_space_required_with_margin_sqm']
        ],
        'Percentage': [
            asset_calculations['yard_requirements']['effective_storage_area_sqm'] / asset_calculations['yard_requirements']['total_space_required_sqm'],
            asset_calculations['yard_requirements']['circulation_area_sqm'] / asset_calculations['yard_requirements']['total_space_required_sqm'],
            asset_calculations['yard_requirements']['operational_area_sqm'] / asset_calculations['yard_requirements']['total_space_required_sqm'],
            1.0,
            (asset_calculations['yard_requirements']['total_space_required_with_margin_sqm'] - asset_calculations['yard_requirements']['total_space_required_sqm']) / asset_calculations['yard_requirements']['total_space_required_sqm'],
            asset_calculations['yard_requirements']['total_space_required_with_margin_sqm'] / asset_calculations['yard_requirements']['total_space_required_sqm']
        ]
    })
    
    yard_summary.to_excel(writer, sheet_name='Yard Requirements', index=False)
    yard_sheet = writer.sheets['Yard Requirements']
    yard_sheet.set_column('A:A', 30)
    yard_sheet.set_column('B:B', 20)
    yard_sheet.set_column('C:C', 15)
    
    # Apply formats
    for i in range(len(yard_summary)):
        yard_sheet.write(i+1, 0, yard_summary.iloc[i, 0], cell_format)
        yard_sheet.write(i+1, 1, yard_summary.iloc[i, 1], number_format)
        yard_sheet.write(i+1, 2, yard_summary.iloc[i, 2], percent_format)
    
    # Apply header format
    for i, col in enumerate(yard_summary.columns):
        yard_sheet.write(0, i, col, header_format)
    
    # Add land availability comparison
    yard_sheet.write(len(yard_summary) + 2, 0, 'Land Availability Analysis', subheader_format)
    yard_sheet.write(len(yard_summary) + 3, 0, 'Available Land (sqm)', header_format)
    yard_sheet.write(len(yard_summary) + 3, 1, 'Required Land (sqm)', header_format)
    yard_sheet.write(len(yard_summary) + 3, 2, 'Surplus/Deficit (sqm)', header_format)
    
    available_land = freight_data["site_constraints"]["land_available_sqm"]
    required_land = asset_calculations['yard_requirements']['total_space_required_with_margin_sqm']
    
    yard_sheet.write(len(yard_summary) + 4, 0, available_land, number_format)
    yard_sheet.write(len(yard_summary) + 4, 1, required_land, number_format)
    yard_sheet.write(len(yard_summary) + 4, 2, available_land - required_land, number_format)
    
    # Add freight type specific details
    yard_sheet.write(len(yard_summary) + 6, 0, f'{freight_data["freight_type"]} Specific Parameters', subheader_format)
    
    freight_specific = []
    if freight_data["freight_type"] == "Container":
        freight_specific = [
            ['TEU Capacity', asset_calculations['yard_requirements']['details'].get('teu_capacity', 0)],
            ['Ground Slots', asset_calculations['yard_requirements']['details'].get('ground_slots', 0)],
            ['Stacking Height', asset_calculations['yard_requirements']['details'].get('stacking_height', 0)],
            ['TEU per sqm', asset_calculations['yard_requirements']['details'].get('teu_per_sqm', 0)]
        ]
    elif freight_data["freight_type"] == "Bulk":
        freight_specific = [
            ['Tonnage Capacity', asset_calculations['yard_requirements']['details'].get('tonnage_capacity', 0)],
            ['Stockpile Height (m)', asset_calculations['yard_requirements']['details'].get('stockpile_height_m', 0)],
            ['Tonnes per sqm', asset_calculations['yard_requirements']['details'].get('tonnes_per_sqm', 0)]
        ]
    else:
        freight_specific = [
            ['Unit Capacity', asset_calculations['yard_requirements']['details'].get('unit_capacity', 0)],
            ['Space per Unit (sqm)', asset_calculations['yard_requirements']['details'].get('space_per_unit_sqm', 0)]
        ]
    
    for i, (param, value) in enumerate(freight_specific):
        yard_sheet.write(len(yard_summary) + 7 + i, 0, param, cell_format)
        if isinstance(value, (int, float)) and "per" not in param:
            yard_sheet.write(len(yard_summary) + 7 + i, 1, value, number_format)
        else:
            yard_sheet.write(len(yard_summary) + 7 + i, 1, value, cell_format)
    
    # 5. Equipment Sheet
    # Combine all equipment into a single dataframe
    equipment_data = []
    
    for category in ["handling_equipment", "inspection_equipment", "terminal_infrastructure"]:
        for item in asset_calculations['equipment_requirements'][category]:
            equipment_data.append([
                category.replace('_', ' ').title(),
                item["equipment_type"],
                item["quantity"],
                item["unit_cost"],
                item["total_cost"]
            ])
    
    equipment_df = pd.DataFrame(equipment_data, columns=[
        'Category', 'Equipment Type', 'Quantity', 'Unit Cost', 'Total Cost'
    ])
    
    equipment_df.to_excel(writer, sheet_name='Equipment', index=False)
    equip_sheet = writer.sheets['Equipment']
    equip_sheet.set_column('A:A', 20)
    equip_sheet.set_column('B:B', 30)
    equip_sheet.set_column('C:C', 10)
    equip_sheet.set_column('D:D', 15)
    equip_sheet.set_column('E:E', 15)
    
    # Apply formats
    for row in range(len(equipment_df)):
        equip_sheet.write(row+1, 0, equipment_df.iloc[row, 0], cell_format)
        equip_sheet.write(row+1, 1, equipment_df.iloc[row, 1], cell_format)
        equip_sheet.write(row+1, 2, equipment_df.iloc[row, 2], number_format)
        equip_sheet.write(row+1, 3, equipment_df.iloc[row, 3], currency_format)
        equip_sheet.write(row+1, 4, equipment_df.iloc[row, 4], currency_format)
    
    # Apply header format
    for i, col in enumerate(equipment_df.columns):
        equip_sheet.write(0, i, col, header_format)
    
    # Add totals
    equip_sheet.write(len(equipment_df) + 1, 0, 'TOTAL', subheader_format)
    equip_sheet.write(len(equipment_df) + 1, 2, asset_calculations['equipment_requirements']['total_equipment_count'], number_format)
    equip_sheet.write(len(equipment_df) + 1, 4, asset_calculations['equipment_requirements']['total_equipment_cost'], currency_format)
    
    # 6. CapEx Sheet
    # Create CapEx breakdown dataframe
    capex_data = []
    
    capex_categories = {
        "yard_development": "Yard Development",
        "equipment": "Equipment",
        "buildings": "Buildings",
        "other": "Other Costs"
    }
    
    total_capex = asset_calculations['capex_estimates']['total_capex']
    
    # Add category summaries
    for cat_key, cat_name in capex_categories.items():
        category_total = sum(item["total_cost"] for item in asset_calculations['capex_estimates'][cat_key].values())
        percentage = category_total / total_capex
        
        capex_data.append([cat_name, '', '', category_total, percentage])
    
    # Add total row
    capex_data.append(['TOTAL', '', '', total_capex, 1.0])
    
    capex_summary_df = pd.DataFrame(capex_data, columns=[
        'Category', 'Description', 'Quantity', 'Cost', 'Percentage'
    ])
    
    capex_summary_df.to_excel(writer, sheet_name='CapEx', index=False)
    capex_sheet = writer.sheets['CapEx']
    capex_sheet.set_column('A:A', 20)
    capex_sheet.set_column('B:B', 30)
    capex_sheet.set_column('C:C', 15)
    capex_sheet.set_column('D:D', 15)
    capex_sheet.set_column('E:E', 12)
    
    # Apply formats to summary
    for row in range(len(capex_summary_df)):
        capex_sheet.write(row+1, 0, capex_summary_df.iloc[row, 0], subheader_format if row == len(capex_summary_df)-1 else cell_format)
        capex_sheet.write(row+1, 1, capex_summary_df.iloc[row, 1], cell_format)
        capex_sheet.write(row+1, 2, capex_summary_df.iloc[row, 2], cell_format)
        capex_sheet.write(row+1, 3, capex_summary_df.iloc[row, 3], currency_format)
        capex_sheet.write(row+1, 4, capex_summary_df.iloc[row, 4], percent_format)
    
    # Apply header format
    for i, col in enumerate(capex_summary_df.columns):
        capex_sheet.write(0, i, col, header_format)
    
    # Add detailed breakdown
    row_offset = len(capex_summary_df) + 2
    capex_sheet.write(row_offset, 0, 'Detailed CapEx Breakdown', subheader_format)
    
    detail_headers = ['Category', 'Item', 'Quantity/Units', 'Unit Cost', 'Total Cost']
    for i, header in enumerate(detail_headers):
        capex_sheet.write(row_offset + 1, i, header, header_format)
    
    current_row = row_offset + 2
    
    # Add detailed items for each category
    for cat_key, cat_name in capex_categories.items():
        items = asset_calculations['capex_estimates'][cat_key]
        
        for item_key, item in items.items():
            quantity = ""
            unit_cost = ""
            
            if "quantity_sqm" in item:
                quantity = f"{item['quantity_sqm']:,} sqm"
                unit_cost = f"${item['unit_cost_per_sqm']}/sqm"
            elif "quantity_m" in item:
                quantity = f"{item['quantity_m']:,} m"
                unit_cost = f"${item['unit_cost_per_m']}/m"
            elif "percentage" in item:
                quantity = f"{item['percentage']}%"
                unit_cost = "N/A"
            elif "items" in item:
                quantity = f"{item['items']} items"
                unit_cost = "Various"
            
            capex_sheet.write(current_row, 0, cat_name, cell_format)
            capex_sheet.write(current_row, 1, item["description"], cell_format)
            capex_sheet.write(current_row, 2, quantity, cell_format)
            capex_sheet.write(current_row, 3, unit_cost, cell_format)
            capex_sheet.write(current_row, 4, item["total_cost"], currency_format)
            
            current_row += 1
    
    # Add CapEx metrics
    metrics_row = current_row + 2
    capex_sheet.write(metrics_row, 0, 'CapEx Metrics', subheader_format)
    
    metrics_headers = ['Metric', 'Value']
    for i, header in enumerate(metrics_headers):
        capex_sheet.write(metrics_row + 1, i, header, header_format)
    
    metrics = [
        ['CapEx per Square Meter', total_capex / asset_calculations['yard_requirements']['total_space_required_with_margin_sqm']],
        ['CapEx per Annual Unit', total_capex / (simulation_results.get('throughput_per_day', 1) * 365)],
        ['Equipment as % of Total', asset_calculations['capex_estimates']['metrics']['equipment_percentage'] / 100],
        ['Civil Works as % of Total', asset_calculations['capex_estimates']['metrics']['civil_works_percentage'] / 100],
        ['Other Costs as % of Total', asset_calculations['capex_estimates']['metrics']['other_costs_percentage'] / 100]
    ]
    
    for i, (metric, value) in enumerate(metrics):
        capex_sheet.write(metrics_row + 2 + i, 0, metric, cell_format)
        if "%" in metric:
            capex_sheet.write(metrics_row + 2 + i, 1, value, percent_format)
        else:
            capex_sheet.write(metrics_row + 2 + i, 1, value, currency_format)
    
    # Save the workbook
    writer.close()
    
    # Return the Excel data
    excel_data = buffer.getvalue()
    buffer.close()
    
    return excel_data

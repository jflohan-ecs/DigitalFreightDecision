"""
Simulation Module for DFEDT Application

This module contains the SimPy-based discrete event simulation engine
that processes the freight operations based on the process flow.
"""

import simpy
import random
import numpy as np
import pandas as pd
from collections import defaultdict

class FreightEntity:
    """Class representing a single freight entity (vehicle, container, etc.)"""
    def __init__(self, id, arrival_time):
        self.id = id
        self.arrival_time = arrival_time
        self.current_step = None
        self.history = []
        self.qa_required = False
        self.exit_time = None
    
    def add_history(self, step, start_time, end_time):
        """Add a step to the entity's processing history"""
        self.history.append({
            'step': step,
            'start_time': start_time,
            'end_time': end_time,
            'duration': end_time - start_time
        })
        self.current_step = step

class FreightSimulation:
    """Simulation class for freight terminal operations"""
    def __init__(self, process_flow, sim_duration=30*24, random_seed=42):
        """
        Initialize the simulation with process flow and parameters
        
        Args:
            process_flow (dict): Process flow definition with nodes, edges, and parameters
            sim_duration (float): Simulation duration in hours (default: 30 days)
            random_seed (int): Random seed for reproducibility
        """
        self.process_flow = process_flow
        self.sim_duration = sim_duration
        self.random_seed = random_seed
        
        # Initialize tracking variables
        self.entities = []
        self.resource_usage = defaultdict(list)
        self.queue_lengths = defaultdict(list)
        self.results = {}
        
        # Create node lookup
        self.nodes = {node['id']: node for node in process_flow['nodes']}
        
        # Set up parallel processing parameters if not already defined
        if 'parameters' not in self.process_flow:
            self.process_flow['parameters'] = {}
            
        params = self.process_flow['parameters']
        
        # Set reasonable defaults for parallel processing resources 
        # This is critical for handling high-volume operations
        if 'discharge_lanes' not in params:
            params['discharge_lanes'] = 3  # Default to 3 discharge lanes/ramps
            
        if 'qa_stations' not in params:
            params['qa_stations'] = 2  # Default to 2 QA stations
            
        if 'transfer_vehicles' not in params:
            params['transfer_vehicles'] = 5  # Default to 5 yard transfer vehicles
            
        if 'loading_bays' not in params:
            params['loading_bays'] = 3  # Default to 3 loading bays
            
        if 'storage_capacity' not in params:
            params['storage_capacity'] = 10000  # Default to large storage capacity
        
        print(f"DEBUG - Simulation initialized with parallel processing resources:")
        print(f"DEBUG - Discharge Lanes: {params.get('discharge_lanes', 1)}")
        print(f"DEBUG - QA Stations: {params.get('qa_stations', 1)}")
        print(f"DEBUG - Transfer Vehicles: {params.get('transfer_vehicles', 1)}")
        print(f"DEBUG - Loading Bays: {params.get('loading_bays', 1)}")
        
        # Create adjacency list for the process graph
        self.adjacency = defaultdict(list)
        for edge in process_flow['edges']:
            self.adjacency[edge['from']].append({
                'to': edge['to'],
                'condition': edge.get('condition', None)
            })
    
    def calculate_processing_time(self, node):
        """Calculate processing time for a node, evaluating string expressions if needed"""
        # Check if time attribute exists
        if 'time' not in node:
            return 0  # Default to zero processing time if not specified
            
        time_value = node['time']
        processing_time = 0
        
        if isinstance(time_value, str):
            # Evaluate expressions like "dwell_time_days*24"
            params = self.process_flow['parameters']
            try:
                processing_time = eval(time_value, {"__builtins__": {}}, params)
            except Exception as e:
                # If there's an error in evaluation, return a small default value
                print(f"Error evaluating time expression '{time_value}': {str(e)}")
                processing_time = 0.1
        else:
            processing_time = time_value
        
        # Apply reasonable limits based on node type to prevent excessive processing times
        # This is critical for realistic simulation results
        node_id = node.get('id', '')
        node_type = node.get('type', '')
        
        if node_type == 'process':
            if 'discharge' in node_id:
                # Discharge processes should be relatively quick per unit
                max_time = 0.5  # Maximum 30 minutes per unit for discharge
                if processing_time > max_time:
                    print(f"WARNING - Capping excessive discharge time for {node_id}: {processing_time:.2f} -> {max_time:.2f} hours")
                    processing_time = max_time
            elif 'qa' in node_id:
                # QA processes should be quick
                max_time = 0.25  # Maximum 15 minutes per unit for QA
                if processing_time > max_time:
                    print(f"WARNING - Capping excessive QA time for {node_id}: {processing_time:.2f} -> {max_time:.2f} hours")
                    processing_time = max_time
            elif 'transfer' in node_id:
                # Transfer processes should be quick
                max_time = 0.3  # Maximum 18 minutes per unit for transfers
                if processing_time > max_time:
                    print(f"WARNING - Capping excessive transfer time for {node_id}: {processing_time:.2f} -> {max_time:.2f} hours")
                    processing_time = max_time
            else:
                # General cap for any other process
                max_time = 1.0  # Maximum 1 hour per unit for general processes
                if processing_time > max_time:
                    print(f"WARNING - Capping excessive process time for {node_id}: {processing_time:.2f} -> {max_time:.2f} hours")
                    processing_time = max_time
        elif node_type == 'delay':
            # Delay nodes (including storage/dwell) should have reasonable maximums
            max_time = 24.0  # Maximum 24 hours delay
            if processing_time > max_time:
                print(f"WARNING - Capping excessive delay time for {node_id}: {processing_time:.2f} -> {max_time:.2f} hours")
                processing_time = max_time
        elif node_type == 'decision':
            # Decision nodes should be very quick
            max_time = 0.1  # Maximum 6 minutes for decisions
            if processing_time > max_time:
                print(f"WARNING - Capping excessive decision time for {node_id}: {processing_time:.2f} -> {max_time:.2f} hours")
                processing_time = max_time
        
        return processing_time
    
    def get_next_node(self, current_node_id, entity):
        """Determine the next node in the process flow"""
        possible_next = self.adjacency[current_node_id]
        
        if not possible_next:
            return None
        
        # For decision nodes, use probability or entity state
        current_node = self.nodes[current_node_id]
        if current_node['type'] == 'decision':
            for edge in possible_next:
                if edge['condition'] == 'yes' and entity.qa_required:
                    return edge['to']
                elif edge['condition'] == 'no' and not entity.qa_required:
                    return edge['to']
            
            # If no matching condition, use the first edge
            return possible_next[0]['to']
        else:
            # For regular nodes, just return the first (and usually only) next node
            return possible_next[0]['to']
    
    def process_entity(self, env, entity, resources):
        """Process an entity through the entire flow"""
        current_node_id = next((n['id'] for n in self.process_flow['nodes'] if n['type'] == 'start'), None)
        
        if not current_node_id:
            return
        
        # Record arrival
        entity.add_history(current_node_id, entity.arrival_time, entity.arrival_time)
        
        while True:
            # Get the next node
            next_node_id = self.get_next_node(current_node_id, entity)
            
            if not next_node_id:
                # End of process
                entity.exit_time = env.now
                break
            
            # Get the node information
            next_node = self.nodes[next_node_id]
            
            # If this is a decision node, determine if QA is required
            if next_node['type'] == 'decision':
                # Check if probability attribute exists
                if 'probability' in next_node:
                    try:
                        # Use the probability from the node
                        prob_value = next_node['probability']
                        if isinstance(prob_value, str):
                            prob = eval(prob_value, {"__builtins__": {}}, self.process_flow['parameters'])
                        else:
                            prob = float(prob_value)
                        entity.qa_required = random.random() < prob
                    except Exception as e:
                        # Default fallback if probability evaluation fails
                        print(f"Error evaluating probability: {str(e)}")
                        entity.qa_required = random.random() < 0.2  # Default 20% if error
                else:
                    # Default probability if not specified
                    entity.qa_required = random.random() < 0.2  # Default 20%
            
            # Calculate processing time
            process_time = self.calculate_processing_time(next_node)
            
            # Get the resource for this step (if applicable)
            resource = resources.get(next_node_id)
            
            # Record queue start time
            queue_start = env.now
            
            # Request the resource if available
            if resource:
                with resource.request() as req:
                    # Wait until the resource becomes available
                    yield req
                    
                    # Record queue information
                    queue_time = env.now - queue_start
                    self.queue_lengths[next_node_id].append({
                        'time': env.now, 
                        'queue_length': len(resource.queue),
                        'wait_time': queue_time
                    })
                    
                    # Record resource usage
                    self.resource_usage[next_node_id].append({
                        'start_time': env.now,
                        'entity_id': entity.id
                    })
                    
                    # Process for the specified time
                    start_time = env.now
                    yield env.timeout(process_time)
                    end_time = env.now
                    
                    # Update resource usage
                    self.resource_usage[next_node_id][-1]['end_time'] = end_time
                    self.resource_usage[next_node_id][-1]['duration'] = end_time - start_time
            else:
                # No resource constraint, just process
                start_time = env.now
                yield env.timeout(process_time)
                end_time = env.now
            
            # Record the processing in entity history
            entity.add_history(next_node_id, start_time, end_time)
            
            # Move to the next node
            current_node_id = next_node_id
    
    def generate_arrivals(self, env, resources):
        """Generate entity arrivals based on vessel profile"""
        total_entities = 0
        vessel_size = self.process_flow['parameters'].get('vessel_size', 
                                                          self.process_flow['parameters'].get('vessel_size', 1000))
        
        # Convert visits_per_week to inter-arrival time in hours
        visits_per_week = self.process_flow['parameters'].get('visits_per_week', 1)
        hours_between_vessels = (7 * 24) / visits_per_week
        
        # Generate vessel arrivals
        next_arrival = 0
        while next_arrival < self.sim_duration:
            # Create entities for this vessel
            for i in range(vessel_size):
                entity_id = f"{total_entities + i + 1}"
                entity = FreightEntity(entity_id, next_arrival)
                self.entities.append(entity)
                env.process(self.process_entity(env, entity, resources))
            
            total_entities += vessel_size
            
            # Schedule next vessel arrival
            next_arrival += hours_between_vessels
            yield env.timeout(hours_between_vessels)
    
    def run_simulation(self):
        """Run the simulation and collect results"""
        # Set random seed for reproducibility
        random.seed(self.random_seed)
        np.random.seed(self.random_seed)
        
        # Create SimPy environment
        env = simpy.Environment()
        
        # Create resources for each process node with appropriate capacity for parallel processing
        resources = {}
        for node in self.process_flow['nodes']:
            if node['type'] == 'process':
                # Determine appropriate capacity based on node type
                capacity = 1  # Default capacity
                
                node_id = node['id']
                params = self.process_flow['parameters']
                
                # Set capacity based on node type for parallel processing
                if 'discharge' in node_id:
                    capacity = params.get('discharge_lanes', 3)
                elif 'qa' in node_id:
                    capacity = params.get('qa_stations', 2)
                elif 'transfer' in node_id:
                    capacity = params.get('transfer_vehicles', 5)
                elif 'storage' in node_id:
                    capacity = params.get('storage_capacity', 10000)
                elif 'loading' in node_id or 'dispatch' in node_id:
                    capacity = params.get('loading_bays', 3)
                
                # Allow override from specific node capacity parameter
                specific_capacity_param = f"{node_id}_capacity"
                if specific_capacity_param in params:
                    capacity = params[specific_capacity_param]
                
                # Node-specific capacity override
                if 'resource_count' in node:
                    capacity = node['resource_count']
                
                # Ensure minimum capacity of 1
                capacity = max(capacity, 1)
                
                print(f"DEBUG - Creating resource for node '{node_id}' with capacity {capacity}")
                resources[node_id] = simpy.Resource(env, capacity=capacity)
        
        # Start entity generation process
        env.process(self.generate_arrivals(env, resources))
        
        # Run the simulation
        env.run(until=self.sim_duration)
        
        # Process results
        self._process_results()
        
        return self.results
    
    def _process_results(self):
        """Process simulation results for reporting"""
        # Calculate system-level metrics
        completed_entities = [e for e in self.entities if e.exit_time is not None]
        total_entities = len(self.entities)
        completion_rate = len(completed_entities) / total_entities if total_entities > 0 else 0
        
        # Calculate throughput
        # Adjust the calculation to reflect real-world daily throughput from simulation
        # If we're simulating 30 days, this should give us actual daily throughput
        # But we need to scale it appropriately to account for simulation length
        sim_days = self.sim_duration / 24
        throughput_per_day = len(completed_entities) / sim_days if sim_days > 0 else 0
        
        # Log throughput information for debugging
        print(f"DEBUG - Simulation length: {sim_days} days")
        print(f"DEBUG - Completed entities: {len(completed_entities)}")
        print(f"DEBUG - Throughput per day: {throughput_per_day}")
        
        # Calculate cycle times
        cycle_times = []
        for entity in completed_entities:
            cycle_time = entity.exit_time - entity.arrival_time
            cycle_times.append(cycle_time)
        
        avg_cycle_time = np.mean(cycle_times) if cycle_times else 0
        max_cycle_time = np.max(cycle_times) if cycle_times else 0
        
        # Calculate bottlenecks and utilization
        bottlenecks = {}
        utilization = {}
        avg_queue_times = {}
        max_queue_length = {}
        
        for node_id, queue_data in self.queue_lengths.items():
            if queue_data:
                wait_times = [entry['wait_time'] for entry in queue_data]
                avg_queue_times[node_id] = np.mean(wait_times)
                queue_lengths = [entry['queue_length'] for entry in queue_data]
                max_queue_length[node_id] = np.max(queue_lengths)
            else:
                avg_queue_times[node_id] = 0
                max_queue_length[node_id] = 0
        
        for node_id, usage_data in self.resource_usage.items():
            if usage_data:
                # Calculate total time with safer handling of missing 'duration' field
                total_time = 0
                for entry in usage_data:
                    if 'end_time' in entry and 'start_time' in entry:
                        # Calculate duration directly if it doesn't exist
                        duration = entry.get('duration', entry['end_time'] - entry['start_time'])
                        total_time += duration
                
                utilization[node_id] = total_time / self.sim_duration
            else:
                utilization[node_id] = 0
        
        # Identify top bottlenecks
        bottlenecks = sorted(avg_queue_times.items(), key=lambda x: x[1], reverse=True)
        
        # Store results
        self.results = {
            "simulation_duration_hours": self.sim_duration,
            "simulation_duration_days": self.sim_duration / 24,
            "total_entities": total_entities,
            "completed_entities": len(completed_entities),
            "completion_rate": completion_rate,
            "throughput_per_day": throughput_per_day,
            "avg_cycle_time_hours": avg_cycle_time,
            "max_cycle_time_hours": max_cycle_time,
            "bottlenecks": [{
                "node_id": node_id, 
                "node_name": self.nodes[node_id]["name"], 
                "avg_wait_time": wait_time
            } for node_id, wait_time in bottlenecks[:3] if wait_time > 0],
            "utilization": [{
                "node_id": node_id, 
                "node_name": self.nodes[node_id]["name"], 
                "utilization_percentage": util * 100
            } for node_id, util in sorted(utilization.items(), key=lambda x: x[1], reverse=True)],
            "max_queue_lengths": [{
                "node_id": node_id, 
                "node_name": self.nodes[node_id]["name"], 
                "max_queue": max_queue_length.get(node_id, 0)
            } for node_id in self.nodes if self.nodes[node_id]["type"] == "process"],
        }
        
        # Calculate peak storage requirements
        storage_node_id = next((n['id'] for n in self.process_flow['nodes'] if 'storage' in n['id']), None)
        if storage_node_id:
            # Count maximum concurrent entities in storage
            timeline = []
            for entity in completed_entities:
                for step in entity.history:
                    if step['step'] == storage_node_id:
                        timeline.append(('enter', step['start_time']))
                        timeline.append(('exit', step['end_time']))
            
            timeline.sort(key=lambda x: x[1])
            
            current_count = 0
            max_count = 0
            for action, _ in timeline:
                if action == 'enter':
                    current_count += 1
                    max_count = max(max_count, current_count)
                else:
                    current_count -= 1
            
            self.results["peak_storage_units"] = max_count
        
        return self.results


def run_freight_simulation(process_flow, sim_days=30, random_seed=42):
    """
    Run a freight simulation based on the provided process flow
    
    Args:
        process_flow (dict): Process flow definition
        sim_days (int): Number of days to simulate
        random_seed (int): Random seed for reproducibility
        
    Returns:
        dict: Simulation results
    """
    # Add vessel size and visits per week to parameters with more realistic defaults
    vessel_profile = process_flow.get('vessel_profile', {})
    
    if 'vessel_size' not in process_flow['parameters']:
        # Use the vessel size from freight data if available, or default to 1000
        process_flow['parameters']['vessel_size'] = vessel_profile.get('vessel_size', 1000)
    
    if 'visits_per_week' not in process_flow['parameters']:
        # Use the visits per week from freight data if available, or default to 1
        process_flow['parameters']['visits_per_week'] = vessel_profile.get('visits_per_week', 1)
    
    # Print debug information
    print(f"DEBUG - Simulation parameters:")
    print(f"DEBUG - Vessel Size: {process_flow['parameters']['vessel_size']}")
    print(f"DEBUG - Visits per Week: {process_flow['parameters']['visits_per_week']}")
    print(f"DEBUG - Simulation Days: {sim_days}")
    
    # Create and run the simulation
    sim = FreightSimulation(
        process_flow,
        sim_duration=sim_days * 24,  # Convert days to hours
        random_seed=random_seed
    )
    
    results = sim.run_simulation()
    return results

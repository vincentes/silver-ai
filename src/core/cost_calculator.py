"""
Cost calculation engine for budget automation
Applies configurable rules to calculate costs for openings/doors
"""

import re
from typing import Dict, List, Optional, Any
from loguru import logger
import yaml
from config.settings import Settings


class CostCalculator:
    """Calculates costs based on extracted specifications and pricing rules"""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.cost_rules = settings.load_cost_rules()
        
    async def calculate_item_cost(self, opening_data: Dict) -> Dict:
        """Calculate cost for a single opening/door item"""
        try:
            logger.info(f"Calculating cost for opening: {opening_data.get('id', 'unknown')}")
            
            # Initialize cost breakdown
            cost_breakdown = {
                'opening_id': opening_data.get('id', 'unknown'),
                'material_costs': {},
                'hardware_costs': {},
                'labor_costs': 0,
                'subtotal': 0,
                'profit_margin': 0,
                'total_cost': 0,
                'area_m2': 0,
                'quantity': opening_data.get('quantity', {}).get('total_units', 1)
            }
            
            # Calculate material costs
            material_cost = await self._calculate_material_costs(
                opening_data.get('dimensions', {}),
                opening_data.get('materials', []),
                opening_data.get('type', 'unknown')
            )
            cost_breakdown['material_costs'] = material_cost
            
            # Calculate hardware costs  
            hardware_cost = await self._calculate_hardware_costs(
                opening_data.get('hardware', [])
            )
            cost_breakdown['hardware_costs'] = hardware_cost
            
            # Calculate labor costs
            labor_cost = await self._calculate_labor_costs(
                opening_data.get('type', 'unknown'),
                material_cost.get('total', 0)
            )
            cost_breakdown['labor_costs'] = labor_cost
            
            # Calculate subtotal
            subtotal = (
                material_cost.get('total', 0) +
                hardware_cost.get('total', 0) +
                labor_cost
            )
            cost_breakdown['subtotal'] = subtotal
            
            # Apply profit margin
            profit = subtotal * self.settings.costs.profit_margin
            cost_breakdown['profit_margin'] = profit
            
            # Calculate total per unit
            total_per_unit = subtotal + profit
            
            # Multiply by quantity
            quantity = cost_breakdown['quantity']
            cost_breakdown['total_cost'] = total_per_unit * quantity
            cost_breakdown['cost_per_unit'] = total_per_unit
            
            # Store area calculation
            dims = opening_data.get('dimensions', {})
            if 'area_m2' in dims:
                cost_breakdown['area_m2'] = dims['area_m2']
            elif 'width' in dims and 'height' in dims:
                # Convert cm to m² if needed
                width_m = dims['width'] / 100 if dims.get('width_unit') == 'cm' else dims['width']
                height_m = dims['height'] / 100 if dims.get('height_unit') == 'cm' else dims['height']
                cost_breakdown['area_m2'] = round(width_m * height_m, 2)
            
            logger.info(f"Calculated total cost: ${cost_breakdown['total_cost']:.2f} for {quantity} units")
            return cost_breakdown
            
        except Exception as e:
            logger.error(f"Error calculating cost for opening: {e}")
            return {
                'error': str(e),
                'opening_id': opening_data.get('id', 'unknown'),
                'total_cost': 0
            }
    
    async def _calculate_material_costs(self, dimensions: Dict, materials: List, 
                                      opening_type: str) -> Dict:
        """Calculate costs for materials"""
        material_costs = {'items': [], 'total': 0}
        
        # Calculate area if dimensions available
        area_m2 = 0
        if 'area_m2' in dimensions:
            area_m2 = dimensions['area_m2']
        elif 'width' in dimensions and 'height' in dimensions:
            width_m = dimensions['width'] / 100 if dimensions.get('width_unit') == 'cm' else dimensions['width']
            height_m = dimensions['height'] / 100 if dimensions.get('height_unit') == 'cm' else dimensions['height']
            area_m2 = width_m * height_m
        
        # Process each material
        for material in materials:
            material_cost = self._calculate_single_material_cost(material, area_m2)
            if material_cost:
                material_costs['items'].append(material_cost)
                material_costs['total'] += material_cost.get('cost', 0)
        
        # If no materials found, use defaults based on opening type
        if not material_costs['items'] and area_m2 > 0:
            default_material = self._get_default_material(opening_type)
            if default_material:
                default_cost = self._calculate_single_material_cost(default_material, area_m2)
                if default_cost:
                    material_costs['items'].append(default_cost)
                    material_costs['total'] = default_cost.get('cost', 0)
        
        return material_costs
    
    def _calculate_single_material_cost(self, material: str, area_m2: float) -> Optional[Dict]:
        """Calculate cost for a single material"""
        try:
            material_lower = material.lower()
            
            # Find matching material rule
            for rule_name, rule_data in self.cost_rules['materials'].items():
                if rule_name.lower() in material_lower:
                    price_per_m2 = rule_data['price_per_m2']
                    
                    # Special handling for glass (often partial area)
                    if rule_data['type'] == 'glass':
                        # Assume glass covers 50% of opening area for doors
                        area_m2 = area_m2 * 0.5
                    
                    cost = price_per_m2 * area_m2
                    
                    return {
                        'material': material,
                        'type': rule_data['type'],
                        'area_m2': area_m2,
                        'price_per_m2': price_per_m2,
                        'cost': round(cost, 2)
                    }
            
            # Fallback to aluminum pricing
            default_price = self.settings.costs.aluminum_price_per_m2
            cost = default_price * area_m2
            
            return {
                'material': material,
                'type': 'unknown',
                'area_m2': area_m2,
                'price_per_m2': default_price,
                'cost': round(cost, 2)
            }
            
        except Exception as e:
            logger.warning(f"Error calculating material cost for {material}: {e}")
            return None
    
    def _get_default_material(self, opening_type: str) -> str:
        """Get default material based on opening type"""
        type_materials = {
            'puerta': 'Serie Gala 66',
            'puerta_batiente': 'Serie Gala 66', 
            'puerta_antipanico': 'Serie Gala 66',
            'cerramiento': 'MDF 18mm',
            'ventana': 'Aluminio'
        }
        
        return type_materials.get(opening_type, 'Aluminio')
    
    async def _calculate_hardware_costs(self, hardware_list: List) -> Dict:
        """Calculate costs for hardware"""
        hardware_costs = {'items': [], 'total': 0}
        
        for hardware in hardware_list:
            hardware_cost = self._calculate_single_hardware_cost(hardware)
            if hardware_cost:
                hardware_costs['items'].append(hardware_cost)
                hardware_costs['total'] += hardware_cost.get('cost', 0)
        
        return hardware_costs
    
    def _calculate_single_hardware_cost(self, hardware: str) -> Optional[Dict]:
        """Calculate cost for a single hardware item"""
        try:
            if isinstance(hardware, dict):
                hw_type = hardware.get('type', '')
                hw_description = hardware.get('description', '')
                hw_quantity = hardware.get('quantity', 1)
            else:
                hw_description = str(hardware)
                hw_quantity = 1
                hw_type = self._classify_hardware_type(hw_description)
            
            # Find matching hardware rule
            unit_cost = 0
            for rule_name, rule_cost in self.cost_rules['hardware'].items():
                if rule_name in hw_type or rule_name in hw_description.lower():
                    unit_cost = rule_cost
                    break
            
            # Default hardware cost if no specific rule found
            if unit_cost == 0:
                unit_cost = self.settings.costs.hardware_base_cost
            
            total_cost = unit_cost * hw_quantity
            
            return {
                'hardware': hw_description,
                'type': hw_type,
                'quantity': hw_quantity,
                'unit_cost': unit_cost,
                'cost': round(total_cost, 2)
            }
            
        except Exception as e:
            logger.warning(f"Error calculating hardware cost for {hardware}: {e}")
            return None
    
    def _classify_hardware_type(self, hardware_desc: str) -> str:
        """Classify hardware type from description"""
        desc_lower = hardware_desc.lower()
        
        if 'brazo' in desc_lower and 'hidraulico' in desc_lower:
            return 'brazo_hidraulico'
        elif 'barra' in desc_lower and 'antipanico' in desc_lower:
            return 'barra_antipanico'
        elif 'bisagra' in desc_lower:
            return 'bisagras'
        elif 'cierre' in desc_lower:
            return 'cierre_interior'
        elif 'pasador' in desc_lower:
            return 'pasador_metalico'
        else:
            return 'other'
    
    async def _calculate_labor_costs(self, opening_type: str, material_cost: float) -> float:
        """Calculate labor costs based on opening type and material cost"""
        try:
            # Get labor factor for opening type
            labor_factor = self.cost_rules['labor_factors'].get(
                opening_type, 
                self.cost_rules['labor_factors'].get('door', 1.5)  # Default to door
            )
            
            # Base labor calculation
            base_labor = material_cost * 0.3  # 30% of material cost as base
            labor_cost = base_labor * labor_factor
            
            return round(labor_cost, 2)
            
        except Exception as e:
            logger.warning(f"Error calculating labor costs: {e}")
            return material_cost * 0.4  # Fallback 40%
    
    async def calculate_project_total(self, openings: List[Dict]) -> Dict:
        """Calculate total project cost"""
        project_total = {
            'total_openings': len(openings),
            'total_area_m2': 0,
            'total_material_cost': 0,
            'total_hardware_cost': 0,
            'total_labor_cost': 0,
            'subtotal': 0,
            'total_profit': 0,
            'grand_total': 0,
            'cost_per_m2': 0
        }
        
        for opening in openings:
            project_total['total_area_m2'] += opening.get('area_m2', 0)
            project_total['total_material_cost'] += opening.get('material_costs', {}).get('total', 0)
            project_total['total_hardware_cost'] += opening.get('hardware_costs', {}).get('total', 0)
            project_total['total_labor_cost'] += opening.get('labor_costs', 0)
            project_total['grand_total'] += opening.get('total_cost', 0)
            project_total['total_profit'] += opening.get('profit_margin', 0)
        
        project_total['subtotal'] = (
            project_total['total_material_cost'] +
            project_total['total_hardware_cost'] +
            project_total['total_labor_cost']
        )
        
        # Calculate cost per m²
        if project_total['total_area_m2'] > 0:
            project_total['cost_per_m2'] = round(
                project_total['grand_total'] / project_total['total_area_m2'], 2
            )
        
        return project_total
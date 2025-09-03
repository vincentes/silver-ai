"""
Cost calculation engine for generating budget estimates
"""
import logging
from typing import Dict, List, Any
from datetime import datetime
import math

from app.config import Config
from app.models import ExtractedData, BudgetResponse, CostEstimate, Opening, ProjectInfo

logger = logging.getLogger(__name__)

class CostCalculator:
    """Calculates budget estimates based on extracted CAD data"""
    
    def __init__(self):
        self.cost_rules = Config.get_cost_rules()
    
    def update_rules(self, new_rules: Dict[str, Any]):
        """Update cost calculation rules"""
        self.cost_rules.update(new_rules)
        logger.info("Cost rules updated")
    
    def calculate_budget(self, extracted_data: ExtractedData) -> BudgetResponse:
        """
        Calculate complete budget estimate from extracted CAD data
        """
        try:
            logger.info("Starting budget calculation")
            
            estimates = []
            total_cost = 0.0
            
            for opening_data in extracted_data.openings:
                # Convert dict to Opening model if needed
                if isinstance(opening_data, dict):
                    opening = self._dict_to_opening(opening_data)
                else:
                    opening = opening_data
                
                estimate = self._calculate_opening_cost(opening)
                estimates.append(estimate)
                total_cost += estimate.total_cost_all_units
            
            # Create budget response
            budget = BudgetResponse(
                project_info=extracted_data.project_info,
                estimates=estimates,
                total_project_cost=total_cost,
                confidence_score=extracted_data.confidence_score
            )
            
            logger.info(f"Budget calculated: {len(estimates)} openings, total ${total_cost:.2f}")
            return budget
            
        except Exception as e:
            logger.error(f"Budget calculation failed: {e}")
            # Return empty budget with error
            return BudgetResponse(
                project_info=ProjectInfo(name="Calculation Error"),
                estimates=[],
                total_project_cost=0.0,
                confidence_score=0.0
            )
    
    def _dict_to_opening(self, data: Dict[str, Any]) -> Opening:
        """Convert dictionary to Opening model"""
        try:
            # Convert dimensions
            dims_data = data.get('dimensions', {})
            dimensions = Dimensions(
                width_cm=dims_data.get('width_cm', 0),
                height_cm=dims_data.get('height_cm', 0),
                depth_cm=dims_data.get('depth_cm')
            )
            
            # Convert hardware
            hardware_list = []
            for hw_data in data.get('hardware', []):
                hardware_list.append(Hardware(
                    type=hw_data.get('type', ''),
                    quantity=hw_data.get('quantity', 1),
                    description=hw_data.get('description', '')
                ))
            
            return Opening(
                code=data.get('code', ''),
                type=data.get('type', 'puerta_batiente'),
                location=data.get('location', ''),
                dimensions=dimensions,
                quantity=data.get('quantity', 1),
                material=data.get('material', ''),
                glass_type=data.get('glass_type'),
                hardware=hardware_list,
                observations=data.get('observations')
            )
            
        except Exception as e:
            logger.error(f"Failed to convert dict to Opening: {e}")
            # Return minimal opening
            return Opening(
                code=data.get('code', 'UNKNOWN'),
                type='puerta_batiente',
                dimensions=Dimensions(width_cm=80, height_cm=200),
                material='Unknown'
            )
    
    def _calculate_opening_cost(self, opening: Opening) -> CostEstimate:
        """
        Calculate cost estimate for individual opening
        """
        try:
            # Calculate base area in square meters
            area_m2 = opening.dimensions.area_m2
            
            # Calculate material cost
            material_cost = self._calculate_material_cost(opening.material, area_m2)
            
            # Calculate glass cost
            glass_cost = self._calculate_glass_cost(opening.glass_type, area_m2)
            
            # Calculate hardware cost
            hardware_cost = self._calculate_hardware_cost(opening.hardware)
            
            # Calculate total per unit
            total_per_unit = material_cost + glass_cost + hardware_cost
            
            # Calculate total for all units
            total_all_units = total_per_unit * opening.quantity
            
            # Create detailed calculation breakdown
            calculation_details = {
                'area_m2': round(area_m2, 2),
                'material_breakdown': {
                    'type': opening.material,
                    'area_m2': round(area_m2, 2),
                    'cost_per_m2': self._get_material_cost_per_m2(opening.material),
                    'total_cost': round(material_cost, 2)
                },
                'glass_breakdown': {
                    'type': opening.glass_type or 'standard',
                    'area_m2': round(area_m2 * 0.5, 2),  # Assume 50% glass coverage
                    'cost_per_m2': self.cost_rules['glass_cost_per_m2'],
                    'total_cost': round(glass_cost, 2)
                },
                'hardware_breakdown': [
                    {
                        'type': hw.type,
                        'quantity': hw.quantity,
                        'unit_cost': self._get_hardware_unit_cost(hw.type),
                        'total_cost': hw.quantity * self._get_hardware_unit_cost(hw.type)
                    } for hw in opening.hardware
                ],
                'quantity': opening.quantity,
                'cost_per_unit': round(total_per_unit, 2)
            }
            
            return CostEstimate(
                opening_code=opening.code,
                material_cost=round(material_cost, 2),
                glass_cost=round(glass_cost, 2),
                hardware_cost=round(hardware_cost, 2),
                total_cost=round(total_per_unit, 2),
                total_cost_all_units=round(total_all_units, 2),
                calculation_details=calculation_details
            )
            
        except Exception as e:
            logger.error(f"Failed to calculate cost for opening {opening.code}: {e}")
            return CostEstimate(
                opening_code=opening.code,
                material_cost=0.0,
                glass_cost=0.0,
                hardware_cost=0.0,
                total_cost=0.0,
                total_cost_all_units=0.0,
                calculation_details={'error': str(e)}
            )
    
    def _calculate_material_cost(self, material: str, area_m2: float) -> float:
        """Calculate material cost based on type and area"""
        try:
            # Get material-specific cost multiplier
            material_info = self.cost_rules['materials'].get(
                material, 
                {'base_cost': self.cost_rules['aluminum_cost_per_m2'], 'multiplier': 1.0}
            )
            
            base_cost = material_info['base_cost']
            multiplier = material_info['multiplier']
            
            return area_m2 * base_cost * multiplier
            
        except Exception as e:
            logger.error(f"Material cost calculation error: {e}")
            return area_m2 * self.cost_rules['aluminum_cost_per_m2']
    
    def _get_material_cost_per_m2(self, material: str) -> float:
        """Get cost per square meter for material"""
        material_info = self.cost_rules['materials'].get(
            material,
            {'base_cost': self.cost_rules['aluminum_cost_per_m2'], 'multiplier': 1.0}
        )
        return material_info['base_cost'] * material_info['multiplier']
    
    def _calculate_glass_cost(self, glass_type: Optional[str], area_m2: float) -> float:
        """Calculate glass cost - assume 50% of opening is glass"""
        if not glass_type:
            return 0.0
        
        glass_area = area_m2 * 0.5  # Assume 50% glass coverage
        return glass_area * self.cost_rules['glass_cost_per_m2']
    
    def _calculate_hardware_cost(self, hardware_list: List[Hardware]) -> float:
        """Calculate total hardware cost"""
        total_cost = 0.0
        
        if not hardware_list:
            # Use base hardware cost if no specific hardware listed
            return self.cost_rules['hardware_base_cost']
        
        for hardware in hardware_list:
            unit_cost = self._get_hardware_unit_cost(hardware.type)
            total_cost += unit_cost * hardware.quantity
        
        return max(total_cost, 100)  # Minimum hardware cost
    
    def _get_hardware_unit_cost(self, hardware_type: str) -> float:
        """Get unit cost for specific hardware type"""
        # Normalize hardware type for lookup
        hw_type_lower = hardware_type.lower().strip()
        
        # Look for matches in hardware types
        for known_type, cost in self.cost_rules['hardware_types'].items():
            if known_type.lower() in hw_type_lower:
                return cost
        
        # Default hardware cost
        return 50.0
    
    def generate_cost_summary(self, budget: BudgetResponse) -> Dict[str, Any]:
        """Generate a summary of the cost estimate"""
        try:
            total_area = sum(
                est.calculation_details.get('area_m2', 0) 
                for est in budget.estimates
            )
            
            total_units = sum(
                est.calculation_details.get('quantity', 1)
                for est in budget.estimates
            )
            
            avg_cost_per_unit = (
                budget.total_project_cost / total_units 
                if total_units > 0 else 0
            )
            
            avg_cost_per_m2 = (
                budget.total_project_cost / total_area 
                if total_area > 0 else 0
            )
            
            return {
                'project_name': budget.project_info.name,
                'total_openings': len(budget.estimates),
                'total_units': total_units,
                'total_area_m2': round(total_area, 2),
                'total_cost_usd': round(budget.total_project_cost, 2),
                'avg_cost_per_unit': round(avg_cost_per_unit, 2),
                'avg_cost_per_m2': round(avg_cost_per_m2, 2),
                'confidence_score': budget.confidence_score,
                'generation_date': budget.generation_timestamp.strftime('%Y-%m-%d %H:%M:%S')
            }
            
        except Exception as e:
            logger.error(f"Failed to generate cost summary: {e}")
            return {'error': str(e)}
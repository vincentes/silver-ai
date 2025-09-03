import logging
from typing import Dict, List
from models import (
    Opening, OpeningEstimate, ProjectEstimate, CostBreakdown,
    OpeningType, MaterialSeries, GlassType, HardwareItem, ProjectInfo
)
from config import settings

logger = logging.getLogger(__name__)


class CostCalculator:
    """Rule-based cost calculation engine for window/door estimates"""
    
    def __init__(self):
        self.cost_rules = self._load_cost_rules()
    
    def _load_cost_rules(self) -> Dict:
        """Load cost calculation rules - these would normally come from client"""
        return {
            # Material costs per m² (USD)
            'aluminum': {
                MaterialSeries.GALA_66: settings.ALUMINUM_COST_PER_M2,
                MaterialSeries.MDF_18MM: settings.ALUMINUM_COST_PER_M2 * 0.6,  # MDF cheaper
                MaterialSeries.ALUMINUM: settings.ALUMINUM_COST_PER_M2
            },
            
            # Glass costs per m² (USD)
            'glass': {
                GlassType.FLOAT_TRANSPARENT: settings.GLASS_COST_PER_M2,
                GlassType.TEMPERED: settings.GLASS_COST_PER_M2 * 1.5,
                GlassType.LAMINATED: settings.GLASS_COST_PER_M2 * 1.3,
                None: settings.GLASS_COST_PER_M2  # Default
            },
            
            # Hardware base costs (USD) - per unit
            'hardware': {
                'brazo hidráulico': 120.0,
                'barra antipánico': 150.0,
                'bisagras': 15.0,  # Per hinge
                'cerradura': 80.0,
                'cierre interior': 45.0,
                'pasador metálico': 25.0,
                'bisagras acero inoxidable': 20.0,  # Per hinge
                'default': 50.0  # Default hardware cost
            },
            
            # Opening type modifiers
            'opening_type_modifiers': {
                OpeningType.DOOR: 1.0,
                OpeningType.PANIC_DOOR: 1.3,  # 30% more expensive
                OpeningType.WINDOW: 0.9,  # 10% cheaper
                OpeningType.CLOSURE: 0.8  # 20% cheaper
            },
            
            # Labor cost as percentage of material cost
            'labor_multiplier': settings.LABOR_COST_MULTIPLIER,
            
            # Size modifiers (larger openings cost more per m²)
            'size_modifiers': [
                {'max_area': 1.0, 'multiplier': 1.0},
                {'max_area': 2.0, 'multiplier': 1.1}, 
                {'max_area': 4.0, 'multiplier': 1.2},
                {'max_area': float('inf'), 'multiplier': 1.3}
            ]
        }
    
    def calculate_opening_estimate(self, opening: Opening) -> OpeningEstimate:
        """Calculate cost estimate for a single opening"""
        logger.info(f"Calculating estimate for opening {opening.code}")
        
        # Initialize cost breakdown
        cost_breakdown = CostBreakdown()
        
        # Calculate basic costs
        cost_breakdown.aluminum_cost = self._calculate_aluminum_cost(opening)
        cost_breakdown.glass_cost = self._calculate_glass_cost(opening)
        cost_breakdown.hardware_cost = self._calculate_hardware_cost(opening)
        
        # Calculate material subtotal
        material_subtotal = cost_breakdown.aluminum_cost + cost_breakdown.glass_cost + cost_breakdown.hardware_cost
        
        # Apply opening type modifier
        type_modifier = self.cost_rules['opening_type_modifiers'].get(opening.opening_type, 1.0)
        material_subtotal *= type_modifier
        
        # Apply size modifier
        area_m2 = opening.get_area_m2()
        size_modifier = self._get_size_modifier(area_m2)
        material_subtotal *= size_modifier
        
        # Update cost breakdown with modifiers applied
        cost_breakdown.aluminum_cost *= type_modifier * size_modifier
        cost_breakdown.glass_cost *= type_modifier * size_modifier
        cost_breakdown.hardware_cost *= type_modifier * size_modifier
        
        # Calculate labor cost
        cost_breakdown.labor_cost = material_subtotal * (self.cost_rules['labor_multiplier'] - 1.0)
        
        # Calculate totals
        cost_breakdown.calculate_total()
        
        unit_cost = cost_breakdown.total_cost / max(opening.get_total_quantity(), 1)
        
        return OpeningEstimate(
            opening=opening,
            cost_breakdown=cost_breakdown,
            unit_cost=unit_cost,
            total_cost=cost_breakdown.total_cost,
            notes=self._generate_cost_notes(opening, type_modifier, size_modifier)
        )
    
    def _calculate_aluminum_cost(self, opening: Opening) -> float:
        """Calculate aluminum/frame material cost"""
        area_m2 = opening.get_area_m2()
        
        # Get material cost rate
        material_series = opening.material_series or MaterialSeries.ALUMINUM
        cost_per_m2 = self.cost_rules['aluminum'].get(material_series, settings.ALUMINUM_COST_PER_M2)
        
        # For doors and windows, assume 70% of area is frame material
        # For closures (MDF), use 100% of area
        if opening.opening_type == OpeningType.CLOSURE:
            material_area = area_m2
        else:
            material_area = area_m2 * 0.7  # Frame area
        
        return material_area * cost_per_m2
    
    def _calculate_glass_cost(self, opening: Opening) -> float:
        """Calculate glass cost"""
        # Glass only applies to doors and windows, not closures
        if opening.opening_type == OpeningType.CLOSURE:
            return 0.0
        
        area_m2 = opening.get_area_m2()
        
        # For doors and windows, assume 50% of area is glass
        glass_area = area_m2 * 0.5
        
        glass_type = opening.glass_type
        cost_per_m2 = self.cost_rules['glass'].get(glass_type, settings.GLASS_COST_PER_M2)
        
        return glass_area * cost_per_m2
    
    def _calculate_hardware_cost(self, opening: Opening) -> float:
        """Calculate total hardware cost"""
        total_hardware_cost = 0.0
        
        # Calculate cost for each hardware item
        for hardware_item in opening.hardware_items:
            item_name_lower = hardware_item.name.lower()
            
            # Find matching cost rule
            unit_cost = None
            for rule_name, cost in self.cost_rules['hardware'].items():
                if rule_name.lower() in item_name_lower:
                    unit_cost = cost
                    break
            
            if unit_cost is None:
                unit_cost = self.cost_rules['hardware']['default']
                logger.warning(f"Using default hardware cost for: {hardware_item.name}")
            
            item_total = unit_cost * hardware_item.quantity
            total_hardware_cost += item_total
        
        # If no hardware specified, use base hardware cost
        if not opening.hardware_items:
            total_hardware_cost = settings.HARDWARE_BASE_COST
        
        # Apply quantity multiplier (cost per opening unit)
        total_quantity = opening.get_total_quantity()
        return total_hardware_cost * total_quantity
    
    def _get_size_modifier(self, area_m2: float) -> float:
        """Get cost modifier based on opening size"""
        for modifier_rule in self.cost_rules['size_modifiers']:
            if area_m2 <= modifier_rule['max_area']:
                return modifier_rule['multiplier']
        
        return 1.0  # Default
    
    def _generate_cost_notes(self, opening: Opening, type_modifier: float, size_modifier: float) -> str:
        """Generate explanatory notes for cost calculation"""
        notes = []
        
        if type_modifier != 1.0:
            percentage = int((type_modifier - 1.0) * 100)
            if percentage > 0:
                notes.append(f"Tipo de abertura: +{percentage}% por {opening.opening_type.value}")
            else:
                notes.append(f"Tipo de abertura: {percentage}% por {opening.opening_type.value}")
        
        if size_modifier != 1.0:
            percentage = int((size_modifier - 1.0) * 100)
            notes.append(f"Tamaño: +{percentage}% por área {opening.get_area_m2():.2f}m²")
        
        if opening.material_series:
            notes.append(f"Material: {opening.material_series.value}")
        
        return "; ".join(notes) if notes else None
    
    def calculate_project_estimate(self, project_info: ProjectInfo) -> ProjectEstimate:
        """Calculate complete project estimate"""
        logger.info(f"Calculating project estimate for: {project_info.name}")
        
        project_estimate = ProjectEstimate(project_info=project_info)
        
        # Calculate estimate for each opening
        for opening in project_info.openings:
            opening_estimate = self.calculate_opening_estimate(opening)
            project_estimate.opening_estimates.append(opening_estimate)
        
        # Calculate total project cost
        project_estimate.calculate_total()
        
        logger.info(f"Project total: ${project_estimate.total_project_cost:.2f}")
        
        return project_estimate
    
    def apply_bulk_discount(self, project_estimate: ProjectEstimate, threshold: float = 5000.0, discount: float = 0.05) -> float:
        """Apply bulk discount for large projects"""
        if project_estimate.total_project_cost > threshold:
            discount_amount = project_estimate.total_project_cost * discount
            project_estimate.total_project_cost -= discount_amount
            
            logger.info(f"Applied {discount*100:.1f}% bulk discount: ${discount_amount:.2f}")
            return discount_amount
        
        return 0.0
    
    def get_cost_breakdown_summary(self, project_estimate: ProjectEstimate) -> Dict[str, float]:
        """Get summary of cost breakdown across all openings"""
        summary = {
            'aluminum_total': sum(est.cost_breakdown.aluminum_cost for est in project_estimate.opening_estimates),
            'glass_total': sum(est.cost_breakdown.glass_cost for est in project_estimate.opening_estimates),
            'hardware_total': sum(est.cost_breakdown.hardware_cost for est in project_estimate.opening_estimates),
            'labor_total': sum(est.cost_breakdown.labor_cost for est in project_estimate.opening_estimates),
            'total': project_estimate.total_project_cost
        }
        
        return summary


def test_cost_calculator():
    """Test the cost calculator with sample data"""
    from pdf_extractor import PDFExtractor
    
    # Get sample project data
    extractor = PDFExtractor()
    project_info = extractor.extract_sample_data()
    
    # Calculate costs
    calculator = CostCalculator()
    project_estimate = calculator.calculate_project_estimate(project_info)
    
    print(f"Project: {project_estimate.project_info.name}")
    print(f"Total Cost: ${project_estimate.total_project_cost:.2f}")
    print("\nDetailed breakdown:")
    
    for estimate in project_estimate.opening_estimates:
        opening = estimate.opening
        print(f"\n{opening.code} - {opening.description}")
        print(f"  Dimensions: {opening.width_cm} x {opening.height_cm} cm")
        print(f"  Area: {opening.get_area_m2():.2f} m²")
        print(f"  Unit cost: ${estimate.unit_cost:.2f}")
        print(f"  Total cost: ${estimate.total_cost:.2f}")
        print(f"  Aluminum: ${estimate.cost_breakdown.aluminum_cost:.2f}")
        print(f"  Glass: ${estimate.cost_breakdown.glass_cost:.2f}")
        print(f"  Hardware: ${estimate.cost_breakdown.hardware_cost:.2f}")
        print(f"  Labor: ${estimate.cost_breakdown.labor_cost:.2f}")
        if estimate.notes:
            print(f"  Notes: {estimate.notes}")
    
    # Test cost summary
    summary = calculator.get_cost_breakdown_summary(project_estimate)
    print(f"\nProject Summary:")
    for category, amount in summary.items():
        print(f"  {category}: ${amount:.2f}")


if __name__ == "__main__":
    test_cost_calculator()
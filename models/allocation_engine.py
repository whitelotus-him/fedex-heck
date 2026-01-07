"""
Intelligent Case Allocation Engine
Matches cases to DCAs based on specialization, capacity, and performance
"""

from database import db_manager
from typing import List, Dict, Tuple


def calculate_match_score(case: Dict, dca: Dict) -> Tuple[float, Dict]:
    """
    Calculate how well a DCA matches a case.
    Returns (score, explanation_details)
    """
    score = 0.0
    explanation = {}
    
    # Industry match (40 points)
    if dca['specialization_industry']:
        if case['industry'] and case['industry'].lower() in dca['specialization_industry'].lower():
            score += 40
            explanation['industry_match'] = f"✅ {case['industry']} matches DCA specialization"
        else:
            explanation['industry_match'] = f"⚠️ {case['industry']} not a primary specialization"
    
    # Geography match (30 points)
    if dca['specialization_geography']:
        if case['geography'] and case['geography'].lower() in dca['specialization_geography'].lower():
            score += 30
            explanation['geography_match'] = f"✅ {case['geography']} matches DCA region"
        else:
            explanation['geography_match'] = f"⚠️ {case['geography']} not a primary region"
    
    # Segment match (20 points)
    if dca['specialization_segment']:
        if case['segment'] and case['segment'].lower() in dca['specialization_segment'].lower():
            score += 20
            explanation['segment_match'] = f"✅ {case['segment']} matches DCA segment experience"
        else:
            explanation['segment_match'] = f"⚠️ {case['segment']} not a primary segment"
    
    # Capacity availability (10 points)
    current_load = dca['current_load'] or 0
    max_capacity = dca['max_capacity'] or 10
    capacity_ratio = current_load / max_capacity if max_capacity > 0 else 1
    
    if capacity_ratio < 0.5:
        score += 10
        explanation['capacity'] = f"✅ Low workload ({current_load}/{max_capacity} = {int(capacity_ratio*100)}%)"
    elif capacity_ratio < 0.8:
        score += 5
        explanation['capacity'] = f"⚠️ Medium workload ({current_load}/{max_capacity} = {int(capacity_ratio*100)}%)"
    else:
        explanation['capacity'] = f"❌ High workload ({current_load}/{max_capacity} = {int(capacity_ratio*100)}%)"
    
    return score, explanation


def find_best_dca_for_case(case: Dict) -> Dict:
    """
    Find the best DCA for a case and provide explanation.
    Returns dict with: best_dca, score, explanation, alternatives
    """
    dcas = db_manager.get_all_dcas()
    
    if not dcas:
        return {
            'best_dca': None,
            'score': 0,
            'explanation': "No DCAs available",
            'alternatives': []
        }
    
    # Calculate scores for all DCAs
    scored_dcas = []
    for dca in dcas:
        # Skip if at max capacity
        if dca['current_load'] >= dca['max_capacity']:
            continue
        
        score, explanation_details = calculate_match_score(case, dca)
        scored_dcas.append({
            'dca': dca,
            'score': score,
            'explanation_details': explanation_details
        })
    
    if not scored_dcas:
        return {
            'best_dca': None,
            'score': 0,
            'explanation': "All DCAs at full capacity",
            'alternatives': []
        }
    
    # Sort by score (descending)
    scored_dcas.sort(key=lambda x: x['score'], reverse=True)
    
    best = scored_dcas[0]
    alternatives = scored_dcas[1:4]  # Top 3 alternatives
    
    # Build explanation text
    explanation_text = f"**{best['dca']['name']}** (Score: {best['score']}/100)\n\n"
    for key, value in best['explanation_details'].items():
        explanation_text += f"- {value}\n"
    
    return {
        'best_dca': best['dca'],
        'score': best['score'],
        'explanation': explanation_text,
        'explanation_details': best['explanation_details'],
        'alternatives': alternatives
    }


def allocate_unassigned_cases(user_name: str = "System") -> Dict:
    """
    Automatically allocate all unassigned cases to best-fit DCAs.
    Returns summary of allocations.
    """
    unassigned_cases = db_manager.get_cases_by_status('NEW')
    
    allocated_count = 0
    skipped_count = 0
    allocations = []
    
    for case in unassigned_cases:
        result = find_best_dca_for_case(case)
        
        if result['best_dca']:
            # Assign case to DCA
            db_manager.assign_case_to_dca(
                case_id=case['case_id'],
                dca_id=result['best_dca']['dca_id'],
                user_name=user_name
            )
            allocated_count += 1
            allocations.append({
                'case_id': case['case_id'],
                'customer_name': case['customer_name'],
                'dca_name': result['best_dca']['name'],
                'score': result['score']
            })
        else:
            skipped_count += 1
    
    return {
        'total_cases': len(unassigned_cases),
        'allocated': allocated_count,
        'skipped': skipped_count,
        'allocations': allocations
    }

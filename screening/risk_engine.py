"""
Risk Engine Module
Calculates transparent, rule-based risk score (0-100) and classifies risk severity.
"""

def calculate_risk_score(indicators):
    """
    Calculates total risk score and assigns risk classification.
    
    Args:
        indicators (list): List of indicator dicts with score_impact and status.
        
    Returns:
        dict: {
            'risk_score': int (0-100),
            'risk_level': 'LOW' | 'MEDIUM' | 'HIGH',
            'recommendation': str,
            'indicators': list
        }
    """
    raw_score = 0
    for item in indicators:
        if item.get('status') in ['FAIL', 'WARN']:
            raw_score += item.get('score_impact', 0)
            
    # Cap score strictly between 0 and 100
    final_score = max(0, min(100, raw_score))
    
    # Categorization
    if final_score < 30:
        risk_level = "LOW"
        recommendation = "Continue to manual verification."
    elif final_score < 60:
        risk_level = "MEDIUM"
        recommendation = "Additional verification recommended."
    else:
        risk_level = "HIGH"
        recommendation = "Manual investigation required."
        
    return {
        'risk_score': final_score,
        'risk_level': risk_level,
        'recommendation': recommendation,
        'indicators': indicators
    }

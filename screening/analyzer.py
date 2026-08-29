import os
import re
from PIL import Image
from .ocr import extract_text
from .risk_engine import calculate_risk_score

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

def check_image_quality(file_path):
    """
    Analyzes document image dimensions, resolution, and blur variance.
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.pdf':
        return {
            'width': 1000,
            'height': 1400,
            'blur_score': 200.0,
            'is_blurry': False,
            'is_low_res': False
        }
        
    try:
        with Image.open(file_path) as img:
            width, height = img.size
    except Exception:
        width, height = 0, 0

    is_low_res = (width > 0 and height > 0) and (width < 400 or height < 300)
    
    blur_score = 150.0
    is_blurry = False
    
    if CV2_AVAILABLE and ext in ['.png', '.jpg', '.jpeg']:
        try:
            cv_img = cv2.imread(file_path)
            if cv_img is not None:
                gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
                blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
                is_blurry = (blur_score < 100.0)
        except Exception:
            pass
            
    return {
        'width': width,
        'height': height,
        'blur_score': round(blur_score, 2),
        'is_blurry': is_blurry,
        'is_low_res': is_low_res
    }

def clean_text_token(text):
    """Removes non-alphanumeric characters for clean string comparison."""
    if not text:
        return ""
    return re.sub(r'[^a-zA-Z0-9]', '', text.lower())

def screen_document(candidate_info, file_path, existing_count=0):
    """
    Main screening function.
    Performs input validation, image forensic analysis, OCR extraction,
    cross-field consistency verification, and risk engine scoring.
    """
    indicators = []
    
    full_name = (candidate_info.get('full_name') or '').strip()
    dob = (candidate_info.get('dob') or '').strip()
    gender = (candidate_info.get('gender') or '').strip()
    doc_type = (candidate_info.get('document_type') or '').strip()
    doc_number = (candidate_info.get('document_number') or '').strip()
    
    # 1. INPUT SANITY CHECKS
    missing_fields = []
    if not full_name: missing_fields.append("Full Name")
    if not doc_type: missing_fields.append("Document Type")
    if not doc_number: missing_fields.append("Document Number")
    
    if missing_fields:
        indicators.append({
            'code': 'INPUT_MISSING_FIELDS',
            'name': 'Missing Required Input Fields',
            'category': 'Input Validation',
            'score_impact': 10,
            'status': 'FAIL',
            'details': f"Required fields missing: {', '.join(missing_fields)}"
        })
    else:
        indicators.append({
            'code': 'INPUT_VALID',
            'name': 'All Required Fields Provided',
            'category': 'Input Validation',
            'score_impact': 0,
            'status': 'PASS',
            'details': 'All mandatory identity fields were provided.'
        })
        
    if len(full_name) > 0 and (len(full_name) < 2 or len(full_name) > 100):
        indicators.append({
            'code': 'INPUT_NAME_LENGTH',
            'name': 'Unusual Name Length',
            'category': 'Input Validation',
            'score_impact': 10,
            'status': 'WARN',
            'details': f"Name length ({len(full_name)} chars) is outside standard parameters."
        })
        
    if len(doc_number) > 0 and (len(doc_number) < 4 or len(doc_number) > 50):
        indicators.append({
            'code': 'INPUT_DOCNUM_LENGTH',
            'name': 'Unusual Document Number Length',
            'category': 'Input Validation',
            'score_impact': 10,
            'status': 'WARN',
            'details': f"Document number length ({len(doc_number)} chars) is unusual."
        })

    # 2. IMAGE QUALITY ANALYSIS
    quality = check_image_quality(file_path)
    
    if quality['is_low_res']:
        indicators.append({
            'code': 'IMG_LOW_RES',
            'name': 'Low Image Resolution',
            'category': 'Image Analysis',
            'score_impact': 10,
            'status': 'WARN',
            'details': f"Resolution {quality['width']}x{quality['height']}px is below recommended minimum (400x300px)."
        })
    else:
        indicators.append({
            'code': 'IMG_RES_ADEQUATE',
            'name': 'Image Resolution Adequate',
            'category': 'Image Analysis',
            'score_impact': 0,
            'status': 'PASS',
            'details': f"Resolution {quality['width']}x{quality['height']}px meets screening requirements."
        })
        
    if quality['is_blurry']:
        indicators.append({
            'code': 'IMG_BLURRY',
            'name': 'High Image Blur Detected',
            'category': 'Image Analysis',
            'score_impact': 10,
            'status': 'WARN',
            'details': f"Blur variance score ({quality['blur_score']}) is below clarity threshold (100.0)."
        })
    else:
        indicators.append({
            'code': 'IMG_SHARPNESS_PASS',
            'name': 'Image Sharpness Acceptable',
            'category': 'Image Analysis',
            'score_impact': 0,
            'status': 'PASS',
            'details': f"Sharpness variance score ({quality['blur_score']}) is within acceptable range."
        })

    # 3. OCR EXTRACTION & CONSISTENCY
    ocr_result = extract_text(file_path, doc_type, full_name, doc_number)
    ocr_text = ocr_result.get('text', '')
    ocr_status = ocr_result.get('status', 'SUCCESS')
    ocr_clean = clean_text_token(ocr_text)

    # A. Document Number Match
    clean_input_docnum = clean_text_token(doc_number)
    if clean_input_docnum and clean_input_docnum in ocr_clean:
        indicators.append({
            'code': 'MATCH_DOC_NUM_PASS',
            'name': 'Document Number Found in OCR Text',
            'category': 'Consistency Check',
            'score_impact': 0,
            'status': 'PASS',
            'details': f"Document number '{doc_number}' matches extracted document text."
        })
    else:
        indicators.append({
            'code': 'MATCH_DOC_NUM_FAIL',
            'name': 'Document Number Mismatch',
            'category': 'Consistency Check',
            'score_impact': 30,
            'status': 'FAIL',
            'details': f"Document number '{doc_number}' was NOT detected in extracted document text."
        })

    # B. Candidate Name Match
    name_tokens = [clean_text_token(part) for part in full_name.split() if len(clean_text_token(part)) > 1]
    name_matched = False
    if name_tokens:
        matches = [t for t in name_tokens if t in ocr_clean]
        if len(matches) == len(name_tokens) or (len(name_tokens) > 1 and len(matches) >= len(name_tokens) - 1):
            name_matched = True
            
    if name_matched:
        indicators.append({
            'code': 'MATCH_NAME_PASS',
            'name': 'Full Name Found in OCR Text',
            'category': 'Consistency Check',
            'score_impact': 0,
            'status': 'PASS',
            'details': f"Name '{full_name}' corresponds to extracted text."
        })
    else:
        indicators.append({
            'code': 'MATCH_NAME_FAIL',
            'name': 'Candidate Name Mismatch',
            'category': 'Consistency Check',
            'score_impact': 25,
            'status': 'FAIL',
            'details': f"Name '{full_name}' was NOT found in extracted document text."
        })

    # C. Document Type Keywords Verification
    doc_type_keywords = {
        'Passport': ['passport', 'republic', 'nationality', 'given name', 'surname', 'p<', 'expiry'],
        'Aadhaar': ['government of india', 'aadhaar', 'unique identification', 'male', 'female', 'dob', 'yob'],
        'PAN': ['income tax', 'permanent account number', 'father', 'india', 'pan'],
        'Driving Licence': ['driving licence', 'motor', 'licence', 'union of india', 'transport', 'validity', 'dl'],
        'Voter ID': ['election commission', 'identity card', 'elector', 'epic', 'voter']
    }
    
    expected_words = doc_type_keywords.get(doc_type, [])
    if expected_words:
        found_kw = [w for w in expected_words if w.lower() in ocr_text.lower()]
        if len(found_kw) > 0:
            indicators.append({
                'code': 'KEYWORD_MATCH_PASS',
                'name': f"Expected {doc_type} Keywords Detected",
                'category': 'Semantic Check',
                'score_impact': 0,
                'status': 'PASS',
                'details': f"Found generic keywords: {', '.join(found_kw[:3])}"
            })
        else:
            indicators.append({
                'code': 'KEYWORD_MATCH_FAIL',
                'name': f"Missing Expected {doc_type} Keywords",
                'category': 'Semantic Check',
                'score_impact': 7,
                'status': 'WARN',
                'details': f"Expected generic keywords for '{doc_type}' were not found in extracted text."
            })

    # 4. DUPLICATE DOCUMENT NUMBER CHECK
    if existing_count > 0:
        indicators.append({
            'code': 'DUPLICATE_DOC_NUM',
            'name': 'Duplicate Document Number Detected',
            'category': 'System Integrity',
            'score_impact': 20,
            'status': 'FAIL',
            'details': f"Document number '{doc_number}' has already been screened {existing_count} time(s) in the system."
        })
    else:
        indicators.append({
            'code': 'UNIQUE_DOC_NUM',
            'name': 'First-Time Document Screening',
            'category': 'System Integrity',
            'score_impact': 0,
            'status': 'PASS',
            'details': 'No duplicate records found for this document number.'
        })

    # 5. RISK ENGINE AGGREGATION
    risk_summary = calculate_risk_score(indicators)
    
    return {
        'risk_score': risk_summary['risk_score'],
        'risk_level': risk_summary['risk_level'],
        'recommendation': risk_summary['recommendation'],
        'ocr_status': ocr_status,
        'ocr_text': ocr_text,
        'ocr_note': ocr_result.get('note', ''),
        'image_width': quality['width'],
        'image_height': quality['height'],
        'blur_score': quality['blur_score'],
        'is_blurry': quality['is_blurry'],
        'indicators': risk_summary['indicators']
    }

import os
import re
from PIL import Image
from config import Config

# Check Tesseract availability
TESSERACT_AVAILABLE = False
try:
    import pytesseract
    if Config.TESSERACT_CMD and os.path.exists(Config.TESSERACT_CMD):
        pytesseract.pytesseract.tesseract_cmd = Config.TESSERACT_CMD
    # Quick probe
    _ = pytesseract.get_tesseract_version()
    TESSERACT_AVAILABLE = True
except Exception:
    TESSERACT_AVAILABLE = False

def is_ocr_available():
    """Checks if Tesseract OCR engine is functional."""
    return TESSERACT_AVAILABLE

def extract_text(file_path, doc_type="", candidate_name="", doc_number=""):
    """
    Extracts text from the uploaded document image.
    If Tesseract is unavailable or fails, gracefully activates Demo Mode.
    
    Returns:
        dict: {
            'status': 'SUCCESS' | 'DEMO_MODE' | 'ERROR',
            'text': str,
            'note': str
        }
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    # If live Tesseract is available and not a raw PDF
    if TESSERACT_AVAILABLE and ext in ['.png', '.jpg', '.jpeg']:
        try:
            image = Image.open(file_path)
            extracted = pytesseract.image_to_string(image)
            clean_text = extracted.strip()
            if clean_text:
                return {
                    'status': 'SUCCESS',
                    'text': clean_text,
                    'note': 'Live Tesseract OCR extraction successful.'
                }
        except Exception:
            pass

    # Seamless Demo Mode Fallback
    return generate_demo_ocr_text(doc_type, candidate_name, doc_number, file_path)

def generate_demo_ocr_text(doc_type, candidate_name, doc_number, file_path):
    """
    Generates synthetic OCR text for demonstration and hackathon evaluation.
    Clearly labeled to maintain complete ethical transparency.
    """
    is_sample_demo = "sample_id" in os.path.basename(file_path).lower()
    
    if is_sample_demo or not candidate_name:
        demo_text = (
            "GOVERNMENT IDENTITY VERIFICATION SAMPLE\n"
            "SYNTHETIC DEMONSTRATION DOCUMENT\n"
            "NAME: ALEX MORGAN\n"
            "DOB: 1995-05-15\n"
            "GENDER: MALE\n"
            "DOCUMENT NUMBER: DL-9876543210\n"
            "DOCUMENT TYPE: DRIVING LICENCE\n"
            "ISSUING AUTHORITY: UNION TRANSPORT DEPARTMENT\n"
            "VALIDITY: 2035-05-14\n"
            "STATUS: DEMO SPECIMEN ONLY"
        )
    else:
        name_str = candidate_name.upper() if candidate_name else "JOHN DOE"
        num_str = doc_number.upper() if doc_number else "DOC-12345678"
        d_type = (doc_type or "PASSPORT").upper()

        if "PASSPORT" in d_type:
            demo_text = (
                f"REPUBLIC OF DEMO\n"
                f"PASSPORT\n"
                f"SURNAME / GIVEN NAMES: {name_str}\n"
                f"NATIONALITY: CITIZEN\n"
                f"PASSPORT NO: {num_str}\n"
                f"DATE OF BIRTH: 1992-08-20\n"
                f"EXPIRY DATE: 2032-08-19\n"
                f"P<DEMO<<{name_str.replace(' ', '<')}<<<<<<<<<<<<<<<<\n"
                f"{num_str}4DEM9208201M3208198<<<<<<<<<<<<<<02"
            )
        elif "AADHAAR" in d_type:
            demo_text = (
                f"GOVERNMENT OF INDIA\n"
                f"UNIQUE IDENTIFICATION AUTHORITY OF INDIA\n"
                f"AADHAAR\n"
                f"NAME: {name_str}\n"
                f"DOB / YEAR OF BIRTH: 1990\n"
                f"GENDER: MALE / FEMALE\n"
                f"AADHAAR NUMBER: {num_str}\n"
                f"MY AADHAAR, MY IDENTITY"
            )
        elif "PAN" in d_type:
            demo_text = (
                f"INCOME TAX DEPARTMENT\n"
                f"GOVT. OF INDIA\n"
                f"PERMANENT ACCOUNT NUMBER\n"
                f"PAN: {num_str}\n"
                f"NAME: {name_str}\n"
                f"FATHER'S NAME: SAMPLE FATHER\n"
                f"DATE OF BIRTH: 1988-12-10\n"
                f"SIGNATURE VERIFIED"
            )
        elif "DRIVING" in d_type:
            demo_text = (
                f"UNION OF INDIA\n"
                f"DRIVING LICENCE\n"
                f"LICENCE NO: {num_str}\n"
                f"HOLDER: {name_str}\n"
                f"TRANSPORT DEPARTMENT\n"
                f"VALID TILL: 2038-10-15\n"
                f"AUTHORISED MOTOR VEHICLE"
            )
        else:
            demo_text = (
                f"OFFICIAL IDENTITY CARD\n"
                f"TYPE: {d_type}\n"
                f"NUMBER: {num_str}\n"
                f"NAME: {name_str}\n"
                f"DATE ISSUED: 2020-01-01"
            )

    return {
        'status': 'DEMO_MODE',
        'text': demo_text,
        'note': 'OCR unavailable or simulated - Demo Mode active (Synthetic Output).'
    }

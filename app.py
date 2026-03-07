import os
import tempfile
import logging
import zipfile
import shutil
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename

# Import androguard for APK analysis
try:
    from androguard.core.apk import APK
except ImportError:
    pass

app = Flask(__name__)

# Basic logging configuration for production
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
# Increase upload limit to 150MB
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  
app.config['UPLOAD_FOLDER'] = 'uploads'
PORT = int(os.environ.get('PORT', 5000))

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# List of dangerous permissions to flag during analysis
DANGEROUS_PERMISSIONS = [
    "android.permission.READ_SMS",
    "android.permission.READ_CONTACTS",
    "android.permission.RECORD_AUDIO",
    "android.permission.ACCESS_FINE_LOCATION",
    "android.permission.SYSTEM_ALERT_WINDOW",
    "android.permission.RECEIVE_SMS",
    "android.permission.SEND_SMS",
    "android.permission.CALL_PHONE"
]

# Known legitimate apps to check against for fake package names
KNOWN_APPS = {
    "com.whatsapp": "WhatsApp",
    "com.instagram.android": "Instagram",
    "com.facebook.katana": "Facebook",
    "org.telegram.messenger": "Telegram"
}

def extract_base_apk(filepath, extract_dir):
    """
    Extracts a .xapk or .apkm file and finds the base APK.
    Usually, .xapk contains multiple APKs (split APKs) and an icon/manifest.
    We'll look for an APK whose name does not contain 'split' or the largest APK.
    """
    try:
        with zipfile.ZipFile(filepath, 'r') as z:
            z.extractall(extract_dir)
            
        # Find all .apk files in the extracted directory
        apk_files = []
        for root, dirs, files in os.walk(extract_dir):
            for file in files:
                if file.endswith('.apk'):
                    apk_files.append(os.path.join(root, file))
                    
        if not apk_files:
            return None, "No APK found inside the archive."
            
        # Try to find base.apk or something not containing 'config' or 'split'
        base_apk = None
        for apk in apk_files:
            name = os.path.basename(apk).lower()
            if name == 'base.apk':
                base_apk = apk
                break
        
        if not base_apk:
            # Fallback to the largest APK file, which is usually the base
            base_apk = max(apk_files, key=os.path.getsize)
            
        return base_apk, None
        
    except zipfile.BadZipFile:
        return None, "Invalid zip archive format."
    except Exception as e:
        return None, f"Extraction failed: {str(e)}"

def analyze_apk(file_path):
    """
    Analyzes an APK file to detect if it might be fake or malicious.
    """
    try:
        # Load the APK using androguard
        apk = APK(file_path)
        
        # 1. Extract basic application information
        app_name = apk.get_app_name()
        package_name = apk.get_package()
        version_name = apk.get_androidversion_name()
        
        # 2. Get requested permissions
        permissions = apk.get_permissions()
        
        # Extract certificates (developer signing certificates)
        certificates = []
        for cert in apk.get_certificates():
            # Extract basic human-readable issuer and subject info
            issuer = cert.issuer.human_friendly if hasattr(cert, 'issuer') else "Unknown"
            subject = cert.subject.human_friendly if hasattr(cert, 'subject') else "Unknown"
            certificates.append({"issuer": issuer, "subject": subject})
            
        # 3. Detect Dangerous Permissions
        suspicious_permissions = []
        for perm in permissions:
            if perm in DANGEROUS_PERMISSIONS:
                suspicious_permissions.append(perm)
                
        # 4. Fake App Detection
        is_fake = False
        fake_reason = ""
        for known_pkg, known_name in KNOWN_APPS.items():
            if package_name and package_name.startswith(known_pkg) and package_name != known_pkg:
                is_fake = True
                fake_reason = f"Spoofed Package: Looks like {known_name} but has modified name (Expected: {known_pkg}, Found: {package_name})"
                break
                
        # 5. Calculate Risk Score System
        score = 0
        score += len(suspicious_permissions) * 10
        if is_fake:
            score += 50
            
        # Additional suspicious behaviors
        suspicious_behaviors = []
        if len(permissions) > 30:
            suspicious_behaviors.append("App requests an unusually high number of permissions.")
            score += 15
            
        if score >= 50:
            risk_level = "High"
        elif score >= 20:
            risk_level = "Medium"
        else:
            risk_level = "Low"
            
        return {
            "success": True,
            "app_name": app_name,
            "package_name": package_name,
            "version": version_name,
            "permissions_count": len(permissions),
            "suspicious_permissions": suspicious_permissions,
            "suspicious_behaviors": suspicious_behaviors,
            "is_fake": is_fake,
            "fake_reason": fake_reason,
            "certificates": certificates,
            "risk_level": risk_level,
            "score": score
        }
    except Exception as e:
        logger.error(f"Analysis Error: {e}")
        return {
            "success": False,
            "error": f"Failed to analyze APK. It might be corrupted or malformed. Details: {str(e)}"
        }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "No file parameter found."})
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({"success": False, "error": "No file selected."})
        
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ['.apk', '.apkm', '.xapk']:
        return jsonify({"success": False, "error": "Invalid file format. Only .apk, .apkm, and .xapk are supported."})

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    try:
        file.save(filepath)
        logger.info(f"Processing uploaded file: {filename}")
        
        apk_to_analyze = filepath
        extract_dir = None
        
        # If it's xapk or apkm, extract and find the base apk
        if ext in ['.xapk', '.apkm']:
            extract_dir = tempfile.mkdtemp(prefix="fakeapp_")
            logger.info(f"Extracting {ext} archive to {extract_dir}")
            base_apk, error = extract_base_apk(filepath, extract_dir)
            
            if error:
                return jsonify({"success": False, "error": error})
                
            apk_to_analyze = base_apk
            logger.info(f"Successfully extracted base APK: {apk_to_analyze}")
            
        # Analyze
        results = analyze_apk(apk_to_analyze)
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"Upload processing error: {e}")
        return jsonify({"success": False, "error": "Server error during processing."})
        
    finally:
        # Cleanup
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
            if extract_dir and os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
        except Exception as e:
            logger.warning(f"Cleanup failed: {e}")

@app.route('/test_sample/<sample_type>', methods=['POST'])
def test_sample(sample_type):
    """
    Endpoint to test with a built-in mock/sample result without downloading.
    Since real APKs take space and might violate Terms of Service, we mock responses for samples.
    """
    if sample_type == 'safe':
        return jsonify({
            "success": True,
            "app_name": "Calculator",
            "package_name": "com.android.calculator2",
            "version": "10.1",
            "permissions_count": 2,
            "suspicious_permissions": [],
            "suspicious_behaviors": [],
            "is_fake": False,
            "fake_reason": "",
            "certificates": [{"subject": "CN=Android", "issuer": "CN=Android"}],
            "risk_level": "Low",
            "score": 0
        })
    elif sample_type == 'malicious':
        return jsonify({
            "success": True,
            "app_name": "WhatsApp Pro Mod",
            "package_name": "com.whatsapp.promod",
            "version": "1.0",
            "permissions_count": 45,
            "suspicious_permissions": [
                "android.permission.READ_SMS",
                "android.permission.RECORD_AUDIO",
                "android.permission.SYSTEM_ALERT_WINDOW"
            ],
            "suspicious_behaviors": ["App requests an unusually high number of permissions."],
            "is_fake": True,
            "fake_reason": "Spoofed Package: Looks like WhatsApp but has modified name (Expected: com.whatsapp, Found: com.whatsapp.promod)",
            "certificates": [{"subject": "CN=Hacker", "issuer": "CN=Hacker"}],
            "risk_level": "High",
            "score": 95
        })
    else:
        return jsonify({"success": False, "error": "Sample not found."})

@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({"success": False, "error": "File too large. Maximum upload size is 150MB."}), 413

if __name__ == '__main__':
    debug_mode = os.environ.get('FLASK_DEBUG', 'False').lower() in ['true', '1', 't']
    app.run(host='0.0.0.0', port=PORT, debug=debug_mode)

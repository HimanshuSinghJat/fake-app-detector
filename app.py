<<<<<<< HEAD
import os
import tempfile
import logging
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

# Import androguard for APK analysis
# The APK class is used to extract metadata, permissions, and certificates
try:
    from androguard.core.apk import APK
except ImportError:
    pass

app = Flask(__name__)

# Basic logging configuration for production
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 100 MB max upload limit
PORT = int(os.environ.get('PORT', 5000))


# List of dangerous permissions to flag during analysis
DANGEROUS_PERMISSIONS = [
    "android.permission.READ_SMS",
    "android.permission.READ_CONTACTS",
    "android.permission.RECORD_AUDIO",
    "android.permission.ACCESS_FINE_LOCATION",
    "android.permission.SYSTEM_ALERT_WINDOW"
]

# Known legitimate apps to check against for fake package names
KNOWN_APPS = {
    "com.whatsapp": "WhatsApp",
    "com.instagram.android": "Instagram",
    "com.facebook.katana": "Facebook",
    "org.telegram.messenger": "Telegram"
}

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
        # Cross-reference requested permissions with our DANGEROUS_PERMISSIONS list
        suspicious_permissions = []
        for perm in permissions:
            if perm in DANGEROUS_PERMISSIONS:
                suspicious_permissions.append(perm)
                
        # 4. Fake App Detection
        # Compare package name with known legitimate ones
        # Example: com.whatsapp.pro starts with com.whatsapp but isn't exact
        is_fake = False
        fake_reason = ""
        for known_pkg, known_name in KNOWN_APPS.items():
            if package_name.startswith(known_pkg) and package_name != known_pkg:
                is_fake = True
                fake_reason = f"Spoofed Package: Looks like {known_name} but has modified name (Expected: {known_pkg}, Found: {package_name})"
                break
                
        # 5. Calculate Risk Score System
        # Base score on dangerous permissions and fake app detection
        score = 0
        score += len(suspicious_permissions) * 10  # +10 for each dangerous perm
        if is_fake:
            score += 50  # severe penalty for spoofing a package name
            
        # Determine qualitative risk level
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
            "is_fake": is_fake,
            "fake_reason": fake_reason,
            "certificates": certificates,
            "risk_level": risk_level,
            "score": score
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@app.route('/')
def index():
    """Serve the main UI mapping to index.html"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Endpoint to handle APK upload and return analysis"""
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "No file parameter found"})
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({"success": False, "error": "No file selected"})
        
    if file and file.filename.endswith('.apk'):
        filename = secure_filename(file.filename)
        
        # Use a temporary file to avoid filesystem collisions when scaling
        fd, filepath = tempfile.mkstemp(suffix='.apk')
        os.close(fd)
        
        try:
            # Save uploaded file temporarily
            file.save(filepath)
            logger.info(f"Analyzing APK: {filename}")
            
            # Analyze the saved APK
            results = analyze_apk(filepath)
            return jsonify(results)
            
        except Exception as e:
            logger.error(f"Error analyzing APK: {e}")
            return jsonify({"success": False, "error": "Internal server error during analysis."})
            
        finally:
            # Clean up the APK after analysis to save space
            try:
                if os.path.exists(filepath):
                    os.remove(filepath)
            except OSError as e:
                logger.warning(f"Failed to remove temp file {filepath}: {e}")
    else:
        return jsonify({"success": False, "error": "Invalid file type. Please upload a valid .apk file."})

if __name__ == '__main__':
    # Disable debug mode in production!
    debug_mode = os.environ.get('FLASK_DEBUG', 'False').lower() in ['true', '1', 't']
    app.run(host='0.0.0.0', port=PORT, debug=debug_mode)
=======
import os
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

# Import androguard for APK analysis
# The APK class is used to extract metadata, permissions, and certificates
try:
    from androguard.core.apk import APK
except ImportError:
    pass

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100 MB max upload

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# List of dangerous permissions to flag during analysis
DANGEROUS_PERMISSIONS = [
    "android.permission.READ_SMS",
    "android.permission.READ_CONTACTS",
    "android.permission.RECORD_AUDIO",
    "android.permission.ACCESS_FINE_LOCATION",
    "android.permission.SYSTEM_ALERT_WINDOW"
]

# Known legitimate apps to check against for fake package names
KNOWN_APPS = {
    "com.whatsapp": "WhatsApp",
    "com.instagram.android": "Instagram",
    "com.facebook.katana": "Facebook",
    "org.telegram.messenger": "Telegram"
}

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
        # Cross-reference requested permissions with our DANGEROUS_PERMISSIONS list
        suspicious_permissions = []
        for perm in permissions:
            if perm in DANGEROUS_PERMISSIONS:
                suspicious_permissions.append(perm)
                
        # 4. Fake App Detection
        # Compare package name with known legitimate ones
        # Example: com.whatsapp.pro starts with com.whatsapp but isn't exact
        is_fake = False
        fake_reason = ""
        for known_pkg, known_name in KNOWN_APPS.items():
            if package_name.startswith(known_pkg) and package_name != known_pkg:
                is_fake = True
                fake_reason = f"Spoofed Package: Looks like {known_name} but has modified name (Expected: {known_pkg}, Found: {package_name})"
                break
                
        # 5. Calculate Risk Score System
        # Base score on dangerous permissions and fake app detection
        score = 0
        score += len(suspicious_permissions) * 10  # +10 for each dangerous perm
        if is_fake:
            score += 50  # severe penalty for spoofing a package name
            
        # Determine qualitative risk level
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
            "is_fake": is_fake,
            "fake_reason": fake_reason,
            "certificates": certificates,
            "risk_level": risk_level,
            "score": score
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@app.route('/')
def index():
    """Serve the main UI mapping to index.html"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Endpoint to handle APK upload and return analysis"""
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "No file parameter found"})
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({"success": False, "error": "No file selected"})
        
    if file and file.filename.endswith('.apk'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        # Save uploaded file temporarily
        file.save(filepath)
        
        # Analyze the saved APK
        results = analyze_apk(filepath)
        
        # Clean up the APK after analysis to save space
        try:
            os.remove(filepath)
        except Exception:
            pass
            
        return jsonify(results)
    else:
        return jsonify({"success": False, "error": "Invalid file type. Please upload a valid .apk file."})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
>>>>>>> d55181940cc0fa672cadf5a6810b11e96aad0dc7

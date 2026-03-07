document.addEventListener('DOMContentLoaded', () => {
    const uploadForm = document.getElementById('uploadForm');
    const uploadBtn = document.getElementById('uploadBtn');
    const apkFileInput = document.getElementById('apkFile');
    const loadingIndicator = document.getElementById('loadingIndicator');
    const resultsDashboard = document.getElementById('resultsDashboard');
    const errorAlert = document.getElementById('errorAlert');
    const dropZone = document.getElementById('dropZone');
    const fileNameDisplay = document.getElementById('fileNameDisplay');
    const sampleBtns = document.querySelectorAll('.sample-btn');

    // Click anywhere on dropzone to open file dialog, except buttons
    dropZone.addEventListener('click', (e) => {
        if (e.target.tagName !== 'BUTTON' && e.target.tagName !== 'INPUT' && !e.target.closest('button')) {
            apkFileInput.click();
        }
    });

    // Drag and Drop handlers
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.add('drag-over');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.remove('drag-over');
        }, false);
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) {
            apkFileInput.files = files;
            updateFileName();
        }
    }, false);

    apkFileInput.addEventListener('change', updateFileName);

    function updateFileName() {
        if (apkFileInput.files.length > 0) {
            const file = apkFileInput.files[0];
            fileNameDisplay.innerHTML = `<strong>Selected file:</strong> ${file.name} (${(file.size / (1024 * 1024)).toFixed(2)} MB)`;
            fileNameDisplay.classList.add('text-primary');
            uploadBtn.disabled = false;
        } else {
            fileNameDisplay.textContent = 'Supported formats: .apk, .apkm, .xapk (Max 150MB)';
            fileNameDisplay.classList.remove('text-primary');
            uploadBtn.disabled = true;
        }
    }

    // Sample Testing
    sampleBtns.forEach(btn => {
        btn.addEventListener('click', async () => {
            const sampleType = btn.dataset.sample;
            resetUI();
            loadingIndicator.style.display = 'block';

            try {
                const response = await fetch(`/test_sample/${sampleType}`, { method: 'POST' });
                const data = await response.json();

                if (data.success) {
                    displayResults(data);
                } else {
                    showError(data.error);
                }
            } catch (error) {
                showError('Failed to load test sample.');
                console.error(error);
            } finally {
                loadingIndicator.style.display = 'none';
            }
        });
    });

    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const file = apkFileInput.files[0];
        if (!file) return;

        // Check file size client side (150MB = 150 * 1024 * 1024 bytes)
        if (file.size > 150 * 1024 * 1024) {
            showError("File is too large. Maximum size is 150MB.");
            return;
        }

        resetUI();
        uploadBtn.style.display = 'none';
        loadingIndicator.style.display = 'block';

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (data.success) {
                displayResults(data);
            } else {
                showError(data.error || 'An unknown error occurred during analysis.');
            }
        } catch (error) {
            showError('Network error or server is unreachable. Please try again later. If the file is very large, it may have exceeded server limits.');
            console.error('Upload Error:', error);
        } finally {
            // Restore UI state
            loadingIndicator.style.display = 'none';
            uploadBtn.style.display = 'block';
            uploadForm.reset();
            updateFileName();
        }
    });

    function resetUI() {
        resultsDashboard.style.display = 'none';
        errorAlert.style.display = 'none';
    }

    function displayResults(data) {
        // App Details
        document.getElementById('appName').textContent = data.app_name || 'Unknown';
        document.getElementById('packageName').textContent = data.package_name || 'Unknown';
        document.getElementById('appVersion').textContent = data.version || 'Unknown';

        // Risk Level
        const riskLevelEl = document.getElementById('riskLevel');
        riskLevelEl.textContent = data.risk_level;

        // Reset classes
        riskLevelEl.className = 'display-3 fw-bolder mb-0 mt-2';
        const conclusionAlert = document.getElementById('conclusionAlert');
        conclusionAlert.className = 'alert mt-4 mb-0 border-0 shadow-sm';

        if (data.risk_level === 'High') {
            riskLevelEl.classList.add('risk-high');
            conclusionAlert.classList.add('alert-danger');
            conclusionAlert.innerHTML = `<strong>⚠️ CRITICAL RISK:</strong> This application poses a severe threat based on its permissions and package characteristics. Installation is highly discouraged. (Risk Score: ${data.score})`;
        } else if (data.risk_level === 'Medium') {
            riskLevelEl.classList.add('risk-medium');
            conclusionAlert.classList.add('alert-warning');
            conclusionAlert.innerHTML = `<strong>⚠️ MODERATE RISK:</strong> This application requests several dangerous permissions or has suspicious flags. Proceed with caution. (Risk Score: ${data.score})`;
        } else {
            riskLevelEl.classList.add('risk-low');
            conclusionAlert.classList.add('alert-success');
            conclusionAlert.innerHTML = `<strong>✅ LOW RISK:</strong> This application appears relatively safe and does not raise major red flags. (Risk Score: ${data.score})`;
        }

        // Fake App Detection & Behaviors
        const fakeAppAlert = document.getElementById('fakeAppAlert');
        const fakeAppReason = document.getElementById('fakeAppReason');
        const suspiciousBehaviors = document.getElementById('suspiciousBehaviors');

        if (data.is_fake) {
            fakeAppAlert.className = 'alert alert-danger border-0 shadow-sm text-center mb-0';
            fakeAppAlert.innerHTML = '<strong>🚨 POTENTIAL FAKE APP DETECTED</strong>';
            fakeAppReason.textContent = data.fake_reason;
            fakeAppReason.style.display = 'block';
        } else {
            fakeAppAlert.className = 'alert alert-success border-0 shadow-sm text-center mb-0';
            fakeAppAlert.innerHTML = '<strong>✅ No package spoofing detected.</strong>';
            fakeAppReason.style.display = 'none';
        }

        suspiciousBehaviors.innerHTML = '';
        if (data.suspicious_behaviors && data.suspicious_behaviors.length > 0) {
            suspiciousBehaviors.innerHTML = data.suspicious_behaviors.map(b => `⚠️ ${b}`).join('<br>');
        }

        // Permissions
        const permList = document.getElementById('suspiciousPermissionsList');
        permList.innerHTML = '';
        document.getElementById('suspiciousPermCount').textContent = data.suspicious_permissions.length;

        if (data.suspicious_permissions.length > 0) {
            data.suspicious_permissions.forEach(perm => {
                const li = document.createElement('li');
                li.className = 'list-group-item px-0 text-danger fw-semibold small bg-transparent d-flex align-items-center border-bottom border-light';
                const cleanName = perm.replace('android.permission.', '');
                li.innerHTML = `<span class="badge bg-danger rounded-pill me-2">!</span> ${cleanName}`;
                permList.appendChild(li);
            });
        } else {
            permList.innerHTML = '<li class="list-group-item px-0 text-success bg-transparent border-0">No highly dangerous permissions detected.</li>';
        }

        // Certificates
        const certList = document.getElementById('certificatesList');
        certList.innerHTML = '';

        if (data.certificates && data.certificates.length > 0) {
            data.certificates.forEach((cert, idx) => {
                const div = document.createElement('div');
                div.className = idx > 0 ? 'mt-3 pt-3 border-top' : '';
                div.innerHTML = `
                    <p class="mb-1 small"><strong class="text-muted">Subject:</strong> <br> ${cert.subject || 'Unknown'}</p>
                    <p class="mb-0 small"><strong class="text-muted">Issuer:</strong> <br> ${cert.issuer || 'Unknown'}</p>
                `;
                certList.appendChild(div);
            });
        } else {
            certList.innerHTML = '<p class="text-muted small mb-0">No certificate information found.</p>';
        }

        // Show dashboard
        resultsDashboard.style.display = 'block';

        // Scroll to results smoothly
        setTimeout(() => {
            resultsDashboard.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 100);
    }

    function showError(message) {
        errorAlert.textContent = message;
        errorAlert.style.display = 'block';
    }
});

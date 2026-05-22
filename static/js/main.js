/* ═══════════════════════════════════════════════════════════════════════
   ShadeMatch — Main JavaScript
   Upload handling · Drag & drop · Loading states · Utilities
   ═══════════════════════════════════════════════════════════════════════ */

'use strict';

// ── Run on DOM ready ────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initUploadZones();
});


// ══════════════════════════════════════════════════════════════════════
// UPLOAD ZONE — Drag-and-drop with preview
// ══════════════════════════════════════════════════════════════════════

function initUploadZones() {
    document.querySelectorAll('.upload-zone').forEach(zone => {
        const input = zone.querySelector('.upload-input');
        if (!input) return;

        // Click to open file dialog
        zone.addEventListener('click', (e) => {
            // Don't trigger if clicking remove button
            if (e.target.closest('.upload-remove')) return;
            input.click();
        });

        // File selected via browser dialog
        input.addEventListener('change', () => {
            if (input.files && input.files[0]) {
                handleFile(zone, input.files[0]);
            }
        });

        // Drag events
        ['dragenter', 'dragover'].forEach(evt => {
            zone.addEventListener(evt, (e) => {
                e.preventDefault();
                e.stopPropagation();
                zone.classList.add('drag-over');
            });
        });

        ['dragleave', 'drop'].forEach(evt => {
            zone.addEventListener(evt, (e) => {
                e.preventDefault();
                e.stopPropagation();
                zone.classList.remove('drag-over');
            });
        });

        zone.addEventListener('drop', (e) => {
            const files = e.dataTransfer?.files;
            if (files && files[0]) {
                input.files = files;
                handleFile(zone, files[0]);
            }
        });
    });
}

function handleFile(zone, file) {
    // Validate
    if (!file.type.match(/^image\/(jpeg|png)$/)) {
        showError('Please upload a JPEG or PNG image.');
        zone.querySelector('.upload-input').value = '';
        return;
    }

    if (file.size > 10 * 1024 * 1024) {
        showError('File is too large. Maximum size is 10 MB.');
        zone.querySelector('.upload-input').value = '';
        return;
    }

    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => {
        const preview = zone.querySelector('.upload-preview');
        const placeholder = zone.querySelector('.upload-placeholder');
        const img = preview.querySelector('img');

        if (img && placeholder) {
            img.src = e.target.result;
            placeholder.style.display = 'none';
            preview.style.display = 'block';
        }

        // Enable the primary button in this card
        const card = zone.closest('.card');
        if (card) {
            const btn = card.querySelector('.btn-full');
            if (btn) btn.disabled = false;
        }
    };
    reader.readAsDataURL(file);
}

function resetUpload(prefix) {
    const zone = document.getElementById(prefix + 'Upload') ||
                 document.querySelector(`[data-target="${prefix}"]`);
    if (!zone) return;

    const input = zone.querySelector('.upload-input');
    const preview = zone.querySelector('.upload-preview');
    const placeholder = zone.querySelector('.upload-placeholder');

    if (input) input.value = '';
    if (preview) preview.style.display = 'none';
    if (placeholder) placeholder.style.display = 'block';

    // Disable the primary button
    const card = zone.closest('.card');
    if (card) {
        const btn = card.querySelector('.btn-full');
        if (btn) btn.disabled = true;
    }

    // Hide any results
    const parent = zone.closest('.feature-col');
    if (parent) {
        parent.querySelectorAll('.results-card').forEach(el => {
            el.style.display = 'none';
        });
    }
}


// ══════════════════════════════════════════════════════════════════════
// LOADING OVERLAY
// ══════════════════════════════════════════════════════════════════════

function showLoading(text) {
    const overlay = document.getElementById('loadingOverlay');
    const textEl = document.getElementById('loadingText');
    if (overlay && textEl) {
        textEl.textContent = text || 'Processing...';
        overlay.classList.add('active');
    }
}

function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.classList.remove('active');
    }
}


// ══════════════════════════════════════════════════════════════════════
// ERROR TOAST
// ══════════════════════════════════════════════════════════════════════

function showError(message) {
    // Remove any existing toast
    const existing = document.querySelector('.error-toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = 'error-toast';
    toast.textContent = message;
    document.body.appendChild(toast);

    // Auto-dismiss after 4 seconds
    setTimeout(() => {
        if (toast.parentNode) {
            toast.style.opacity = '0';
            toast.style.transform = 'translateX(-50%) translateY(20px)';
            toast.style.transition = 'all 0.3s ease-out';
            setTimeout(() => toast.remove(), 300);
        }
    }, 4000);
}


// ══════════════════════════════════════════════════════════════════════
// SCROLL TO ELEMENT (smooth)
// ══════════════════════════════════════════════════════════════════════

function scrollToElement(id) {
    const el = typeof id === 'string' ? document.getElementById(id) : id;
    if (!el) return;

    setTimeout(() => {
        el.scrollIntoView({
            behavior: 'smooth',
            block: 'start',
        });
    }, 100);
}


// ══════════════════════════════════════════════════════════════════════
// UTILITY: Format ingredient name
// ══════════════════════════════════════════════════════════════════════

function formatIngredient(name) {
    return name
        .replace(/_/g, ' ')
        .replace(/\b\w/g, c => c.toUpperCase());
}

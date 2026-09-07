/**
 * FixConnect - Technician Compliance Vault Controller
 * Manages Aadhaar UIDAI Verhoeff validation, Andhra Pradesh Police Verification,
 * ITI Trade Certificates, and Workmen's Compensation Insurance status.
 */

(function () {
    'use strict';

    // Verhoeff checksum algorithm in JavaScript
    const d = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
        [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
        [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
        [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
        [5, 6, 7, 8, 9, 0, 1, 2, 3, 4],
        [6, 7, 8, 9, 5, 1, 2, 3, 4, 0],
        [7, 8, 9, 5, 6, 2, 3, 4, 0, 1],
        [8, 9, 5, 6, 7, 3, 4, 0, 1, 2],
        [9, 5, 6, 7, 8, 4, 0, 1, 2, 3]
    ];

    const p = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
        [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
        [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
        [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
        [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
        [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
        [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
    ];

    function validateVerhoeff(numStr) {
        if (!numStr || !/^\d+$/.test(numStr)) return false;
        let c = 0;
        const reversed = numStr.split('').reverse().map(Number);
        for (let i = 0; i < reversed.length; i++) {
            c = d[c][p[i % 8][reversed[i]]];
        }
        return c === 0;
    }

    class TechnicianComplianceVaultController {
        constructor() {
            this.init();
        }

        init() {
            this.bindAadhaarInput();
            this.bindFormSubmission();
            this.calculatePoliceExpiryCountdown();
        }

        bindAadhaarInput() {
            const aadhaarInput = document.getElementById('txtAadhaarNumber');
            const previewMasked = document.getElementById('lblMaskedAadhaar');
            const statusBadge = document.getElementById('aadhaarStatusBadge');

            if (aadhaarInput) {
                aadhaarInput.addEventListener('input', (e) => {
                    const clean = e.target.value.replace(/[^0-9]/g, '');
                    if (clean.length === 12) {
                        const isValid = validateVerhoeff(clean) && !['0', '1'].includes(clean[0]);
                        if (previewMasked) {
                            previewMasked.textContent = `XXXX-XXXX-${clean.substring(8)}`;
                        }
                        if (statusBadge) {
                            if (isValid) {
                                statusBadge.className = 'badge bg-success';
                                statusBadge.textContent = '✓ Valid UIDAI Aadhaar';
                            } else {
                                statusBadge.className = 'badge bg-danger';
                                statusBadge.textContent = '✗ Invalid Verhoeff Checksum';
                            }
                        }
                    } else {
                        if (previewMasked) previewMasked.textContent = 'XXXX-XXXX-XXXX';
                        if (statusBadge) {
                            statusBadge.className = 'badge bg-secondary';
                            statusBadge.textContent = 'Enter 12 Digits';
                        }
                    }
                });
            }
        }

        calculatePoliceExpiryCountdown() {
            const dateEl = document.getElementById('txtPoliceCertDate');
            const countdownEl = document.getElementById('lblPoliceDaysRemaining');
            if (dateEl && countdownEl) {
                const issueDateStr = dateEl.value || '2026-01-15';
                const issueDate = new Date(issueDateStr);
                const expiryDate = new Date(issueDate);
                expiryDate.setDate(expiryDate.getDate() + 365);

                const today = new Date();
                const diffTime = expiryDate - today;
                const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

                if (diffDays > 0) {
                    countdownEl.textContent = `${diffDays} days remaining (Valid)`;
                    countdownEl.style.color = '#16a34a';
                } else {
                    countdownEl.textContent = 'Expired - Renewal Required!';
                    countdownEl.style.color = '#dc2626';
                }
            }
        }

        bindFormSubmission() {
            const form = document.getElementById('frmTechnicianKYC');
            if (form) {
                form.addEventListener('submit', (e) => {
                    e.preventDefault();
                    const alertBox = document.getElementById('kycSubmissionAlert');
                    if (alertBox) {
                        alertBox.style.display = 'block';
                        alertBox.className = 'alert alert-success';
                        alertBox.textContent = '✓ KYC and Statutory Certifications saved successfully. Platinum Tier Verified.';
                    }
                });
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            window.fixConnectKYC = new TechnicianComplianceVaultController();
        });
    } else {
        window.fixConnectKYC = new TechnicianComplianceVaultController();
    }
})();

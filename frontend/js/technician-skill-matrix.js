/**
 * FixConnect - Technician Skill Matrix & Technical Advancement Controller
 * Visualizes career progression from Level 1 Apprentice to Level 4 Master Diagnostics Engineer,
 * tracks brand certification badges, and enforces mandatory 5-point post-service QA checklists.
 */

(function () {
    'use strict';

    class TechnicianSkillMatrixController {
        constructor() {
            this.currentJobs = 428;
            this.currentFtfr = 96.8;
            this.init();
        }

        init() {
            this.renderProgressionBar();
            this.bindQaChecklistForm();
        }

        renderProgressionBar() {
            const elJobs = document.getElementById('lblTechTotalJobs');
            const elFtfr = document.getElementById('lblTechFtfr');
            const elTier = document.getElementById('lblTechCurrentTier');

            if (elJobs) elJobs.textContent = `${this.currentJobs} Jobs Completed`;
            if (elFtfr) elFtfr.textContent = `${this.currentFtfr}% First-Time-Fix-Rate`;
            if (elTier) elTier.textContent = 'Level 3: Senior Field Lead (Next: Master Engineer at 500 jobs & 97% FTFR)';
        }

        bindQaChecklistForm() {
            const form = document.getElementById('frmPostRepairQaChecklist');
            if (form) {
                form.addEventListener('submit', (e) => {
                    e.preventDefault();
                    const allChecks = form.querySelectorAll('input[type="checkbox"]');
                    let allPassed = true;
                    allChecks.forEach(c => {
                        if (!c.checked) allPassed = false;
                    });

                    const alertBox = document.getElementById('qaSubmissionAlert');
                    if (alertBox) {
                        alertBox.style.display = 'block';
                        if (allPassed) {
                            alertBox.className = 'alert alert-success';
                            alertBox.innerHTML = '<strong>✓ QA Checklist Passed!</strong> Technical parameters verified. Customer invoice released and 30-Day Guarantee activated.';
                        } else {
                            alertBox.className = 'alert alert-danger';
                            alertBox.innerHTML = '<strong>✗ Incomplete Quality Verification!</strong> All 5 mandatory engineering checks must be confirmed before job completion signoff.';
                        }
                    }
                });
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            window.fixConnectSkillMatrix = new TechnicianSkillMatrixController();
        });
    } else {
        window.fixConnectSkillMatrix = new TechnicianSkillMatrixController();
    }
})();

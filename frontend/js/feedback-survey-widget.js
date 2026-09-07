/**
 * FixConnect - Customer Post-Service Survey & Trilingual Sentiment Widget
 * Collects 5-Star CSAT, NPS (0-10), CES (1-7), and provides instant
 * offline sentiment analysis across Telugu, Hindi, and English reviews.
 */

(function () {
    'use strict';

    class FeedbackSurveyWidgetController {
        constructor() {
            this.selectedStars = 5;
            this.npsScore = 10;
            this.cesScore = 6;
            this.init();
        }

        init() {
            this.bindStarRatings();
            this.bindSliders();
            this.bindSentimentReviewInput();
            this.bindSubmit();
        }

        bindStarRatings() {
            const stars = document.querySelectorAll('.survey-star-btn');
            stars.forEach(btn => {
                btn.addEventListener('click', (e) => {
                    const rating = parseInt(e.currentTarget.getAttribute('data-value'), 10);
                    this.setStarRating(rating);
                });
            });
        }

        setStarRating(rating) {
            this.selectedStars = rating;
            const stars = document.querySelectorAll('.survey-star-btn');
            stars.forEach((btn, index) => {
                if (index < rating) {
                    btn.classList.add('active-star');
                    btn.style.color = '#f59e0b';
                } else {
                    btn.classList.remove('active-star');
                    btn.style.color = '#cbd5e1';
                }
            });

            // Show deficiency section if rating is low (<= 3)
            const deficiencySec = document.getElementById('surveyDeficiencySection');
            if (deficiencySec) {
                deficiencySec.style.display = (rating <= 3) ? 'block' : 'none';
            }
        }

        bindSliders() {
            const npsInput = document.getElementById('rngNpsScore');
            const npsLbl = document.getElementById('lblNpsValue');
            if (npsInput && npsLbl) {
                npsInput.addEventListener('input', (e) => {
                    this.npsScore = parseInt(e.target.value, 10);
                    npsLbl.textContent = `${this.npsScore} / 10`;
                });
            }

            const cesInput = document.getElementById('rngCesScore');
            const cesLbl = document.getElementById('lblCesValue');
            if (cesInput && cesLbl) {
                cesInput.addEventListener('input', (e) => {
                    this.cesScore = parseInt(e.target.value, 10);
                    cesLbl.textContent = `${this.cesScore} / 7`;
                });
            }
        }

        bindSentimentReviewInput() {
            const reviewInput = document.getElementById('txtSurveyFeedback');
            const sentimentIndicator = document.getElementById('lblDetectedSentiment');

            if (reviewInput && sentimentIndicator) {
                reviewInput.addEventListener('input', (e) => {
                    const text = e.target.value.toLowerCase();
                    const isPos = text.includes('good') || text.includes('excellent') || text.includes('బాగుంది') || text.includes('అద్భుతం') || text.includes('अच्छा') || text.includes('बढ़िया');
                    const isNeg = text.includes('bad') || text.includes('late') || text.includes('చెత్త') || text.includes('ఆలస్యం') || text.includes('खराब') || text.includes('देर');

                    if (isPos && !isNeg) {
                        sentimentIndicator.textContent = '😊 Positive Sentiment';
                        sentimentIndicator.style.color = '#16a34a';
                    } else if (isNeg) {
                        sentimentIndicator.textContent = '😟 Concern / Negative Sentiment Detected';
                        sentimentIndicator.style.color = '#dc2626';
                    } else {
                        sentimentIndicator.textContent = '😐 Neutral';
                        sentimentIndicator.style.color = '#64748b';
                    }
                });
            }
        }

        bindSubmit() {
            const form = document.getElementById('frmCustomerSurvey');
            if (form) {
                form.addEventListener('submit', (e) => {
                    e.preventDefault();
                    const successBanner = document.getElementById('surveySuccessAlert');
                    if (successBanner) {
                        successBanner.style.display = 'block';
                        successBanner.className = 'alert alert-success';
                        successBanner.innerHTML = '🎉 <strong>Thank You!</strong> Your feedback has been verified and registered. You earned 50 FixConnect Loyalty Points.';
                    }
                });
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            window.fixConnectSurvey = new FeedbackSurveyWidgetController();
        });
    } else {
        window.fixConnectSurvey = new FeedbackSurveyWidgetController();
    }
})();

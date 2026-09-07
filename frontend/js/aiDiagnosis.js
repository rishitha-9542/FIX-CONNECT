/**
 * FIXCONNECT - AI Problem Classification Engine V2
 * Integrates directly with Flask backend local Scikit-Learn ML pipeline (/api/ai/diagnose).
 * Provides explainable diagnostic cards, safe DIY checks, multilingual support,
 * and offline rule-based fallback.
 * STRICTLY ZERO EXTERNAL AI APIS.
 */

const FCAIDiagnosis = {
    // Asynchronous diagnosis connecting frontend to backend local ML pipeline
    async diagnoseWithBackend(text, categoryHint = null, lang = null) {
        const userLang = lang || (window.i18n ? window.i18n.currentLang : 'en');
        try {
            const res = await fetch('/api/ai/diagnose', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    description: text,
                    device_category: categoryHint,
                    language: userLang
                })
            });

            if (res.ok) {
                const json = await res.json();
                if (json.data) {
                    return this.formatBackendResult(json.data, userLang);
                }
            }
        } catch (e) {
            console.warn("[AI Diagnosis] Backend request failed, utilizing offline rules:", e);
        }

        // Offline client-side rule fallback
        return this.classifyProblemOffline(text, categoryHint, userLang);
    },

    formatBackendResult(data, lang) {
        const severityClass = {
            'LOW': 'success',
            'MEDIUM': 'warning',
            'HIGH': 'danger',
            'CRITICAL': 'danger'
        }[data.severity] || 'warning';

        return {
            predictionId: data.prediction_id,
            category: data.device,
            displayCategory: data.display_device || data.device,
            detectedProblem: data.problem,
            displayProblem: data.display_problem || data.problem,
            severity: data.severity,
            displaySeverity: data.display_severity || data.severity,
            severityClass: severityClass,
            confidenceScore: `${data.confidence_percent}%`,
            confidenceValue: data.confidence,
            isLowConfidence: data.is_low_confidence,
            confidenceStatus: data.confidence_status,
            isFallback: data.is_fallback,
            explanation: data.explanation,
            requiredSkills: data.required_skills || [],
            possibleCauses: data.possible_causes || [],
            basicChecks: data.suggested_solutions || [],
            technicianRecommended: true,
            inspectionFee: 199,
            recommendedAction: data.recommended_action || "Technician inspection recommended."
        };
    },

    // Standalone offline rule-based fallback
    classifyProblemOffline(text = '', category = 'Washing Machine', lang = 'en') {
        const lower = (text || '').toLowerCase();
        let detected = 'Operational Anomaly';
        let causes = ['General mechanical wear', 'Power surge or loose terminal'];
        let checks = ['Power cycle the appliance', 'Check power cord and wall socket'];
        let skills = ['Appliance Diagnostics'];
        let severity = 'Medium';
        let conf = 72;

        if (lower.includes('water') && (lower.includes('not') || lower.includes('inlet') || lower.includes('లేవు') || lower.includes('नहीं'))) {
            detected = 'Water Not Entering Drum';
            causes = [
                'Water inlet solenoid valve coil defective',
                'Inlet filter mesh clogged with sediment',
                'Water tap closed or pipe pinched'
            ];
            checks = [
                'Ensure the main water tap is turned fully open',
                'Unscrew inlet hose from back of machine and clean the tiny mesh filter'
            ];
            skills = ['Washing Machine Repair', 'Inlet Valve Diagnostics'];
            conf = 92;
        } else if (lower.includes('cool') || lower.includes('warm') || lower.includes('చల్ల') || lower.includes('ठंडा')) {
            detected = 'Low Cooling / Refrigeration Failure';
            causes = [
                'Slow refrigerant gas leak in copper coils',
                'Compressor starter relay defective',
                'Condenser coil blocked with dust'
            ];
            checks = [
                'Verify temperature setting is set to Medium / Normal',
                'Ensure 4 inches of clear airflow space behind the appliance'
            ];
            skills = ['Refrigerator & AC Technician', 'Compressor Gas Charging'];
            conf = 94;
        }

        return {
            predictionId: null,
            category: category || 'Washing Machine',
            displayCategory: category || 'Washing Machine',
            detectedProblem: detected,
            displayProblem: detected,
            severity: severity,
            displaySeverity: severity,
            severityClass: severity === 'High' ? 'danger' : 'warning',
            confidenceScore: `${conf}%`,
            confidenceValue: conf / 100,
            isLowConfidence: conf < 60,
            confidenceStatus: `AI Confidence: ${conf}%`,
            isFallback: true,
            explanation: `Identified using offline diagnostic heuristics based on symptoms detected in description.`,
            requiredSkills: skills,
            possibleCauses: causes,
            basicChecks: checks,
            technicianRecommended: true,
            inspectionFee: 199,
            recommendedAction: "Technician inspection recommended."
        };
    },

    async recordAction(predictionId, action, bookingId = null) {
        if (!predictionId) return;
        try {
            await fetch(`/api/ai/history/${predictionId}/action`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ action, booking_id: bookingId })
            });
        } catch (e) {
            // Ignore offline errors
        }
    },

    async submitFeedback(predictionId, isAccurate, correction = '', comments = '') {
        if (!predictionId) return;
        try {
            const res = await fetch('/api/ai/feedback', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    prediction_id: predictionId,
                    is_accurate: isAccurate,
                    user_correction: correction,
                    feedback_text: comments
                })
            });
            return res.ok;
        } catch (e) {
            return false;
        }
    }
};

window.FCAIDiagnosis = FCAIDiagnosis;

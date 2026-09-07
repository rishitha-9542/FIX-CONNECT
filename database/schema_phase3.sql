-- ============================================================
-- FIXCONNECT – PHASE 3 DATABASE SCHEMA ADDITIONS
-- AI Predictions, Diagnostics History, Recommendation Audits,
-- and Multilingual Translations Schema
-- ============================================================

-- 1. Supported Languages
CREATE TABLE IF NOT EXISTS supported_languages (
    code VARCHAR(10) PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    native_name VARCHAR(100) NOT NULL,
    direction VARCHAR(5) DEFAULT 'ltr',
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. User Language Preferences
CREATE TABLE IF NOT EXISTS user_language_preferences (
    user_id INT PRIMARY KEY,
    language_code VARCHAR(10) NOT NULL DEFAULT 'en',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (language_code) REFERENCES supported_languages(code)
);

-- 3. AI Predictions
CREATE TABLE IF NOT EXISTS ai_predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    input_text TEXT NOT NULL,
    detected_language VARCHAR(10) DEFAULT 'en',
    detected_device VARCHAR(100) NOT NULL,
    detected_problem VARCHAR(150) NOT NULL,
    severity VARCHAR(20) DEFAULT 'Medium',
    confidence_score DECIMAL(5, 2) NOT NULL,
    is_fallback BOOLEAN DEFAULT FALSE,
    possible_causes TEXT NOT NULL,      -- JSON array of strings
    suggested_solutions TEXT NOT NULL,  -- JSON array of strings
    required_skills TEXT NOT NULL,      -- JSON array of strings
    explanation TEXT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_ai_user (user_id),
    INDEX idx_ai_device (detected_device),
    INDEX idx_ai_confidence (confidence_score)
);

-- 4. AI Prediction History & Lifecycle Tracking
CREATE TABLE IF NOT EXISTS ai_prediction_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    prediction_id INT NOT NULL,
    user_id INT NULL,
    action_taken VARCHAR(50) DEFAULT 'VIEWED', -- VIEWED, DIY_SOLVED, BOOKING_INITIATED, DISCARDED
    associated_booking_id INT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (prediction_id) REFERENCES ai_predictions(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (associated_booking_id) REFERENCES bookings(id) ON DELETE SET NULL,
    INDEX idx_history_user (user_id),
    INDEX idx_history_action (action_taken)
);

-- 5. AI Feedback Logs (Customer Feedback on Accuracy)
CREATE TABLE IF NOT EXISTS ai_feedback_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    prediction_id INT NOT NULL,
    user_id INT NULL,
    is_accurate BOOLEAN NOT NULL,
    user_correction VARCHAR(150) NULL,
    feedback_text TEXT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (prediction_id) REFERENCES ai_predictions(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- 6. Recommendation Scores Audit
CREATE TABLE IF NOT EXISTS recommendation_scores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NULL,
    technician_id INT NOT NULL,
    customer_id INT NULL,
    skill_match_score DECIMAL(5, 2) NOT NULL,
    device_expertise_score DECIMAL(5, 2) NOT NULL,
    distance_km DECIMAL(6, 2) NOT NULL,
    distance_score DECIMAL(5, 2) NOT NULL,
    rating_score DECIMAL(5, 2) NOT NULL,
    availability_score DECIMAL(5, 2) NOT NULL,
    reliability_score DECIMAL(5, 2) NOT NULL,
    final_score DECIMAL(5, 2) NOT NULL,
    reasons TEXT NOT NULL, -- JSON array of bullet points
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE SET NULL,
    FOREIGN KEY (technician_id) REFERENCES technician_profiles(id) ON DELETE CASCADE,
    FOREIGN KEY (customer_id) REFERENCES customer_profiles(id) ON DELETE SET NULL,
    INDEX idx_rec_tech (technician_id),
    INDEX idx_rec_score (final_score)
);

-- 7. Category Multilingual Translations
CREATE TABLE IF NOT EXISTS category_translations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    language_code VARCHAR(10) NOT NULL,
    translated_name VARCHAR(100) NOT NULL,
    translated_description TEXT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES device_categories(id) ON DELETE CASCADE,
    FOREIGN KEY (language_code) REFERENCES supported_languages(code) ON DELETE CASCADE,
    UNIQUE KEY uq_cat_lang (category_id, language_code)
);

-- 8. Problem Taxonomy Multilingual Translations
CREATE TABLE IF NOT EXISTS problem_translations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    problem_id INT NOT NULL,
    language_code VARCHAR(10) NOT NULL,
    translated_name VARCHAR(150) NOT NULL,
    translated_symptoms TEXT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (problem_id) REFERENCES problem_taxonomies(id) ON DELETE CASCADE,
    FOREIGN KEY (language_code) REFERENCES supported_languages(code) ON DELETE CASCADE,
    UNIQUE KEY uq_prob_lang (problem_id, language_code)
);

-- 9. Solution Knowledge Multilingual Translations
CREATE TABLE IF NOT EXISTS solution_translations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    solution_id INT NOT NULL,
    language_code VARCHAR(10) NOT NULL,
    translated_title VARCHAR(200) NOT NULL,
    translated_steps TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (solution_id) REFERENCES solution_knowledge(id) ON DELETE CASCADE,
    FOREIGN KEY (language_code) REFERENCES supported_languages(code) ON DELETE CASCADE,
    UNIQUE KEY uq_sol_lang (solution_id, language_code)
);

-- ============================================================
-- SEED INITIAL SUPPORTED LANGUAGES
-- ============================================================
INSERT INTO supported_languages (code, name, native_name, direction, is_active)
VALUES
('en', 'English', 'English', 'ltr', TRUE),
('te', 'Telugu', 'తెలుగు', 'ltr', TRUE),
('hi', 'Hindi', 'हिन्दी', 'ltr', TRUE)
ON DUPLICATE KEY UPDATE name=VALUES(name), native_name=VALUES(native_name);

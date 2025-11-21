-- Initialize database for Signals Agent

-- Feature catalog table
CREATE TABLE IF NOT EXISTS feature_catalog (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    category VARCHAR(50) NOT NULL,
    data_type VARCHAR(50) NOT NULL,
    example_values JSONB,
    use_cases JSONB,
    time_window VARCHAR(20),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Query logs for analytics
CREATE TABLE IF NOT EXISTS query_logs (
    id SERIAL PRIMARY KEY,
    query TEXT NOT NULL,
    user_id VARCHAR(100),
    intent TEXT,
    features_used JSONB,
    execution_time_ms FLOAT,
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create indexes
CREATE INDEX idx_query_logs_created_at ON query_logs(created_at);
CREATE INDEX idx_query_logs_user_id ON query_logs(user_id);
CREATE INDEX idx_feature_catalog_category ON feature_catalog(category);

-- Insert default features
INSERT INTO feature_catalog (id, name, description, category, data_type, example_values, use_cases, time_window)
VALUES
    ('engagement_score_7d', '7-Day Engagement Score', 'Composite engagement score based on sessions, page views, and time spent over last 7 days', 'engagement', 'numeric', '["0.85", "0.23", "0.91"]', '["churn prediction", "user segmentation", "personalization"]', '7d'),
    ('content_category_affinity', 'Content Category Affinity', 'User preference scores for each content category', 'content_affinity', 'categorical', '["{\"tech\": 0.8, \"finance\": 0.3}"]', '["content recommendation", "personalization"]', NULL),
    ('session_frequency_30d', '30-Day Session Frequency', 'Average sessions per week over last 30 days', 'temporal', 'numeric', '["4.2", "1.1", "12.5"]', '["engagement analysis", "churn prediction"]', '30d'),
    ('purchase_intent_score', 'Purchase Intent Score', 'ML-derived purchase probability', 'intent', 'numeric', '["0.73", "0.12", "0.89"]', '["conversion optimization", "targeting"]', NULL),
    ('churn_risk_score', 'Churn Risk Score', 'Probability of churning in next 30 days', 'predictive', 'numeric', '["0.15", "0.82", "0.04"]', '["retention", "re-engagement"]', NULL)
ON CONFLICT (id) DO NOTHING;

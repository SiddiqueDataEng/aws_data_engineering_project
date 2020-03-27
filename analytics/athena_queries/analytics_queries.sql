-- AWS Data Engineering Analytics Queries
-- Comprehensive SQL queries for data analysis and reporting

-- =============================================================================
-- E-COMMERCE ANALYTICS QUERIES
-- =============================================================================

-- 1. Sales Overview Dashboard
-- Daily, weekly, and monthly sales trends
SELECT 
    DATE(order_date) as order_date,
    COUNT(*) as total_orders,
    SUM(total_amount) as total_revenue,
    AVG(total_amount) as avg_order_value,
    COUNT(DISTINCT customer_id) as unique_customers
FROM ecommerce_orders
WHERE order_date >= CURRENT_DATE - INTERVAL '30' DAY
GROUP BY DATE(order_date)
ORDER BY order_date DESC;

-- 2. Product Category Performance
-- Revenue and order count by product category
SELECT 
    category,
    COUNT(*) as total_orders,
    SUM(total_amount) as total_revenue,
    AVG(total_amount) as avg_order_value,
    SUM(quantity) as total_quantity_sold,
    ROUND(SUM(total_amount) / SUM(SUM(total_amount)) OVER() * 100, 2) as revenue_percentage
FROM ecommerce_orders
WHERE order_date >= CURRENT_DATE - INTERVAL '90' DAY
GROUP BY category
ORDER BY total_revenue DESC;

-- 3. Customer Segmentation Analysis
-- Customer segments based on order value and frequency
WITH customer_metrics AS (
    SELECT 
        customer_id,
        COUNT(*) as order_count,
        SUM(total_amount) as total_spent,
        AVG(total_amount) as avg_order_value,
        MAX(order_date) as last_order_date
    FROM ecommerce_orders
    WHERE order_date >= CURRENT_DATE - INTERVAL '365' DAY
    GROUP BY customer_id
),
customer_segments AS (
    SELECT 
        customer_id,
        order_count,
        total_spent,
        avg_order_value,
        last_order_date,
        CASE 
            WHEN total_spent >= 1000 AND order_count >= 5 THEN 'VIP'
            WHEN total_spent >= 500 AND order_count >= 3 THEN 'Regular'
            WHEN total_spent >= 100 THEN 'Occasional'
            ELSE 'New'
        END as customer_segment
    FROM customer_metrics
)
SELECT 
    customer_segment,
    COUNT(*) as customer_count,
    AVG(total_spent) as avg_total_spent,
    AVG(order_count) as avg_order_count,
    AVG(avg_order_value) as avg_order_value
FROM customer_segments
GROUP BY customer_segment
ORDER BY avg_total_spent DESC;

-- 4. Payment Method Analysis
-- Payment method preferences and performance
SELECT 
    payment_method,
    COUNT(*) as usage_count,
    SUM(total_amount) as total_revenue,
    AVG(total_amount) as avg_order_value,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as usage_percentage
FROM ecommerce_orders
WHERE order_date >= CURRENT_DATE - INTERVAL '90' DAY
GROUP BY payment_method
ORDER BY usage_count DESC;

-- 5. Order Status Analysis
-- Order status distribution and trends
SELECT 
    status,
    COUNT(*) as order_count,
    SUM(total_amount) as total_revenue,
    AVG(total_amount) as avg_order_value,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as status_percentage
FROM ecommerce_orders
WHERE order_date >= CURRENT_DATE - INTERVAL '30' DAY
GROUP BY status
ORDER BY order_count DESC;

-- 6. Time-based Analysis
-- Hourly, daily, and monthly patterns
SELECT 
    EXTRACT(HOUR FROM order_date) as hour_of_day,
    COUNT(*) as order_count,
    SUM(total_amount) as total_revenue,
    AVG(total_amount) as avg_order_value
FROM ecommerce_orders
WHERE order_date >= CURRENT_DATE - INTERVAL '30' DAY
GROUP BY EXTRACT(HOUR FROM order_date)
ORDER BY hour_of_day;

-- 7. Customer Lifetime Value (CLV)
-- Calculate customer lifetime value
WITH customer_lifetime AS (
    SELECT 
        customer_id,
        COUNT(*) as total_orders,
        SUM(total_amount) as total_revenue,
        MIN(order_date) as first_order_date,
        MAX(order_date) as last_order_date,
        DATEDIFF('day', MIN(order_date), MAX(order_date)) as customer_lifetime_days
    FROM ecommerce_orders
    GROUP BY customer_id
    HAVING COUNT(*) > 1
)
SELECT 
    customer_id,
    total_orders,
    total_revenue,
    customer_lifetime_days,
    ROUND(total_revenue / customer_lifetime_days, 2) as daily_revenue_rate,
    ROUND(total_revenue / total_orders, 2) as avg_order_value
FROM customer_lifetime
ORDER BY total_revenue DESC
LIMIT 100;

-- =============================================================================
-- IoT SENSOR ANALYTICS QUERIES
-- =============================================================================

-- 8. Sensor Data Overview
-- Overall sensor data statistics
SELECT 
    device_type,
    COUNT(*) as total_readings,
    AVG(temperature) as avg_temperature,
    STDDEV(temperature) as temperature_std,
    MIN(temperature) as min_temperature,
    MAX(temperature) as max_temperature,
    AVG(humidity) as avg_humidity,
    AVG(pressure) as avg_pressure,
    AVG(battery_level) as avg_battery_level
FROM iot_sensor_data
WHERE timestamp >= CURRENT_DATE - INTERVAL '7' DAY
GROUP BY device_type
ORDER BY total_readings DESC;

-- 9. Temperature Anomaly Detection
-- Identify temperature anomalies
WITH temperature_stats AS (
    SELECT 
        device_type,
        AVG(temperature) as avg_temp,
        STDDEV(temperature) as temp_std
    FROM iot_sensor_data
    WHERE timestamp >= CURRENT_DATE - INTERVAL '30' DAY
    GROUP BY device_type
),
anomalies AS (
    SELECT 
        s.sensor_id,
        s.device_type,
        s.temperature,
        s.timestamp,
        t.avg_temp,
        t.temp_std,
        ABS(s.temperature - t.avg_temp) / t.temp_std as z_score
    FROM iot_sensor_data s
    JOIN temperature_stats t ON s.device_type = t.device_type
    WHERE s.timestamp >= CURRENT_DATE - INTERVAL '1' DAY
)
SELECT 
    sensor_id,
    device_type,
    temperature,
    timestamp,
    z_score
FROM anomalies
WHERE z_score > 3  -- Anomaly threshold
ORDER BY z_score DESC;

-- 10. Battery Level Monitoring
-- Monitor battery levels across devices
SELECT 
    device_type,
    COUNT(*) as total_devices,
    AVG(battery_level) as avg_battery_level,
    COUNT(CASE WHEN battery_level < 20 THEN 1 END) as low_battery_count,
    COUNT(CASE WHEN battery_level < 10 THEN 1 END) as critical_battery_count
FROM iot_sensor_data
WHERE timestamp >= CURRENT_DATE - INTERVAL '1' DAY
GROUP BY device_type
ORDER BY avg_battery_level;

-- 11. Location-based Analysis
-- Sensor data by location
SELECT 
    location,
    device_type,
    COUNT(*) as reading_count,
    AVG(temperature) as avg_temperature,
    AVG(humidity) as avg_humidity,
    AVG(pressure) as avg_pressure
FROM iot_sensor_data
WHERE timestamp >= CURRENT_DATE - INTERVAL '7' DAY
GROUP BY location, device_type
ORDER BY location, reading_count DESC;

-- 12. Time Series Analysis
-- Hourly temperature trends
SELECT 
    EXTRACT(HOUR FROM timestamp) as hour_of_day,
    device_type,
    AVG(temperature) as avg_temperature,
    COUNT(*) as reading_count
FROM iot_sensor_data
WHERE timestamp >= CURRENT_DATE - INTERVAL '7' DAY
GROUP BY EXTRACT(HOUR FROM timestamp), device_type
ORDER BY hour_of_day, device_type;

-- =============================================================================
-- LOG ANALYTICS QUERIES
-- =============================================================================

-- 13. Application Performance Overview
-- Service performance and error rates
SELECT 
    service,
    level,
    COUNT(*) as log_count,
    AVG(response_time) as avg_response_time,
    COUNT(CASE WHEN status_code >= 400 THEN 1 END) as error_count,
    ROUND(COUNT(CASE WHEN status_code >= 400 THEN 1 END) * 100.0 / COUNT(*), 2) as error_rate
FROM application_logs
WHERE timestamp >= CURRENT_DATE - INTERVAL '24' HOUR
GROUP BY service, level
ORDER BY service, log_count DESC;

-- 14. Error Analysis
-- Detailed error analysis by service
SELECT 
    service,
    status_code,
    COUNT(*) as error_count,
    AVG(response_time) as avg_response_time,
    MIN(timestamp) as first_error,
    MAX(timestamp) as last_error
FROM application_logs
WHERE status_code >= 400 
    AND timestamp >= CURRENT_DATE - INTERVAL '24' HOUR
GROUP BY service, status_code
ORDER BY error_count DESC;

-- 15. User Activity Analysis
-- User activity patterns
SELECT 
    user_id,
    COUNT(*) as session_count,
    COUNT(DISTINCT session_id) as unique_sessions,
    AVG(response_time) as avg_response_time,
    MAX(timestamp) as last_activity
FROM application_logs
WHERE timestamp >= CURRENT_DATE - INTERVAL '7' DAY
    AND user_id IS NOT NULL
GROUP BY user_id
HAVING COUNT(*) > 10
ORDER BY session_count DESC
LIMIT 50;

-- 16. Security Event Analysis
-- Security log analysis
SELECT 
    event_type,
    success,
    COUNT(*) as event_count,
    COUNT(DISTINCT user_id) as unique_users,
    COUNT(DISTINCT ip_address) as unique_ips,
    MIN(timestamp) as first_event,
    MAX(timestamp) as last_event
FROM security_logs
WHERE timestamp >= CURRENT_DATE - INTERVAL '7' DAY
GROUP BY event_type, success
ORDER BY event_count DESC;

-- 17. Geographic Analysis
-- User activity by IP address (geographic analysis)
SELECT 
    ip_address,
    COUNT(*) as request_count,
    COUNT(DISTINCT user_id) as unique_users,
    AVG(response_time) as avg_response_time,
    COUNT(CASE WHEN status_code >= 400 THEN 1 END) as error_count
FROM application_logs
WHERE timestamp >= CURRENT_DATE - INTERVAL '24' HOUR
    AND ip_address IS NOT NULL
GROUP BY ip_address
HAVING COUNT(*) > 100
ORDER BY request_count DESC
LIMIT 20;

-- =============================================================================
-- CROSS-DATASET ANALYTICS QUERIES
-- =============================================================================

-- 18. Data Pipeline Health Dashboard
-- Overall pipeline health metrics
WITH pipeline_metrics AS (
    -- E-commerce metrics
    SELECT 
        'ecommerce' as data_source,
        COUNT(*) as record_count,
        COUNT(DISTINCT DATE(order_date)) as active_days,
        AVG(total_amount) as avg_value
    FROM ecommerce_orders
    WHERE order_date >= CURRENT_DATE - INTERVAL '7' DAY
    
    UNION ALL
    
    -- IoT metrics
    SELECT 
        'iot' as data_source,
        COUNT(*) as record_count,
        COUNT(DISTINCT DATE(timestamp)) as active_days,
        AVG(temperature) as avg_value
    FROM iot_sensor_data
    WHERE timestamp >= CURRENT_DATE - INTERVAL '7' DAY
    
    UNION ALL
    
    -- Log metrics
    SELECT 
        'logs' as data_source,
        COUNT(*) as record_count,
        COUNT(DISTINCT DATE(timestamp)) as active_days,
        AVG(response_time) as avg_value
    FROM application_logs
    WHERE timestamp >= CURRENT_DATE - INTERVAL '7' DAY
)
SELECT 
    data_source,
    record_count,
    active_days,
    avg_value,
    ROUND(record_count / active_days, 2) as daily_avg_records
FROM pipeline_metrics
ORDER BY record_count DESC;

-- 19. Data Quality Assessment
-- Cross-dataset data quality metrics
WITH quality_metrics AS (
    -- E-commerce quality
    SELECT 
        'ecommerce' as dataset,
        COUNT(*) as total_records,
        COUNT(CASE WHEN order_id IS NOT NULL THEN 1 END) as valid_order_ids,
        COUNT(CASE WHEN customer_id IS NOT NULL THEN 1 END) as valid_customer_ids,
        COUNT(CASE WHEN total_amount > 0 THEN 1 END) as valid_amounts
    FROM ecommerce_orders
    WHERE order_date >= CURRENT_DATE - INTERVAL '7' DAY
    
    UNION ALL
    
    -- IoT quality
    SELECT 
        'iot' as dataset,
        COUNT(*) as total_records,
        COUNT(CASE WHEN sensor_id IS NOT NULL THEN 1 END) as valid_sensor_ids,
        COUNT(CASE WHEN timestamp IS NOT NULL THEN 1 END) as valid_timestamps,
        COUNT(CASE WHEN temperature BETWEEN -50 AND 100 THEN 1 END) as valid_temperatures
    FROM iot_sensor_data
    WHERE timestamp >= CURRENT_DATE - INTERVAL '7' DAY
    
    UNION ALL
    
    -- Log quality
    SELECT 
        'logs' as dataset,
        COUNT(*) as total_records,
        COUNT(CASE WHEN log_id IS NOT NULL THEN 1 END) as valid_log_ids,
        COUNT(CASE WHEN timestamp IS NOT NULL THEN 1 END) as valid_timestamps,
        COUNT(CASE WHEN level IS NOT NULL THEN 1 END) as valid_levels
    FROM application_logs
    WHERE timestamp >= CURRENT_DATE - INTERVAL '7' DAY
)
SELECT 
    dataset,
    total_records,
    ROUND(valid_order_ids * 100.0 / total_records, 2) as order_id_quality,
    ROUND(valid_customer_ids * 100.0 / total_records, 2) as customer_id_quality,
    ROUND(valid_amounts * 100.0 / total_records, 2) as amount_quality,
    ROUND((valid_order_ids + valid_customer_ids + valid_amounts) * 100.0 / (total_records * 3), 2) as overall_quality
FROM quality_metrics
ORDER BY overall_quality DESC;

-- 20. Real-time Monitoring Queries
-- Queries for real-time dashboard monitoring

-- Recent activity (last hour)
SELECT 
    'ecommerce' as source,
    COUNT(*) as recent_activity
FROM ecommerce_orders
WHERE order_date >= CURRENT_TIMESTAMP - INTERVAL '1' HOUR

UNION ALL

SELECT 
    'iot' as source,
    COUNT(*) as recent_activity
FROM iot_sensor_data
WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL '1' HOUR

UNION ALL

SELECT 
    'logs' as source,
    COUNT(*) as recent_activity
FROM application_logs
WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL '1' HOUR;

-- Error rate in last 15 minutes
SELECT 
    service,
    COUNT(*) as total_requests,
    COUNT(CASE WHEN status_code >= 400 THEN 1 END) as errors,
    ROUND(COUNT(CASE WHEN status_code >= 400 THEN 1 END) * 100.0 / COUNT(*), 2) as error_rate
FROM application_logs
WHERE timestamp >= CURRENT_TIMESTAMP - INTERVAL '15' MINUTE
GROUP BY service
HAVING COUNT(*) > 0
ORDER BY error_rate DESC;

-- =============================================================================
-- ADVANCED ANALYTICS QUERIES
-- =============================================================================

-- 21. Customer Churn Analysis
-- Identify customers at risk of churning
WITH customer_activity AS (
    SELECT 
        customer_id,
        MAX(order_date) as last_order_date,
        COUNT(*) as total_orders,
        SUM(total_amount) as total_spent,
        DATEDIFF('day', MAX(order_date), CURRENT_DATE) as days_since_last_order
    FROM ecommerce_orders
    GROUP BY customer_id
),
churn_risk AS (
    SELECT 
        customer_id,
        last_order_date,
        total_orders,
        total_spent,
        days_since_last_order,
        CASE 
            WHEN days_since_last_order > 90 THEN 'Churned'
            WHEN days_since_last_order > 60 THEN 'At Risk'
            WHEN days_since_last_order > 30 THEN 'Active'
            ELSE 'Very Active'
        END as churn_status
    FROM customer_activity
)
SELECT 
    churn_status,
    COUNT(*) as customer_count,
    AVG(total_orders) as avg_orders,
    AVG(total_spent) as avg_spent,
    AVG(days_since_last_order) as avg_days_since_order
FROM churn_risk
GROUP BY churn_status
ORDER BY 
    CASE churn_status
        WHEN 'Churned' THEN 1
        WHEN 'At Risk' THEN 2
        WHEN 'Active' THEN 3
        WHEN 'Very Active' THEN 4
    END;

-- 22. Seasonal Analysis
-- Identify seasonal patterns in sales
SELECT 
    EXTRACT(MONTH FROM order_date) as month,
    EXTRACT(YEAR FROM order_date) as year,
    COUNT(*) as total_orders,
    SUM(total_amount) as total_revenue,
    AVG(total_amount) as avg_order_value,
    COUNT(DISTINCT customer_id) as unique_customers
FROM ecommerce_orders
WHERE order_date >= CURRENT_DATE - INTERVAL '2' YEAR
GROUP BY EXTRACT(MONTH FROM order_date), EXTRACT(YEAR FROM order_date)
ORDER BY year, month;

-- 23. Product Recommendation Analysis
-- Analyze product co-purchases
WITH product_pairs AS (
    SELECT 
        o1.product_id as product1,
        o2.product_id as product2,
        COUNT(*) as co_purchase_count
    FROM ecommerce_orders o1
    JOIN ecommerce_orders o2 ON o1.order_id = o2.order_id
    WHERE o1.product_id < o2.product_id
        AND o1.order_date >= CURRENT_DATE - INTERVAL '90' DAY
    GROUP BY o1.product_id, o2.product_id
    HAVING COUNT(*) >= 5
)
SELECT 
    p1.product_name as product1_name,
    p2.product_name as product2_name,
    pp.co_purchase_count
FROM product_pairs pp
JOIN ecommerce_products p1 ON pp.product1 = p1.product_id
JOIN ecommerce_products p2 ON pp.product2 = p2.product_id
ORDER BY pp.co_purchase_count DESC
LIMIT 20;

-- 24. Performance Trend Analysis
-- Track system performance over time
SELECT 
    DATE(timestamp) as date,
    service,
    AVG(response_time) as avg_response_time,
    COUNT(*) as request_count,
    COUNT(CASE WHEN status_code >= 400 THEN 1 END) as error_count,
    ROUND(COUNT(CASE WHEN status_code >= 400 THEN 1 END) * 100.0 / COUNT(*), 2) as error_rate
FROM application_logs
WHERE timestamp >= CURRENT_DATE - INTERVAL '30' DAY
GROUP BY DATE(timestamp), service
ORDER BY date DESC, service;

-- 25. Data Volume Trends
-- Monitor data volume growth
SELECT 
    DATE(order_date) as date,
    COUNT(*) as daily_orders,
    SUM(total_amount) as daily_revenue,
    COUNT(DISTINCT customer_id) as daily_customers
FROM ecommerce_orders
WHERE order_date >= CURRENT_DATE - INTERVAL '90' DAY
GROUP BY DATE(order_date)
ORDER BY date DESC; 
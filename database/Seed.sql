CREATE TEMP TABLE temp_customers (
    customer_id VARCHAR(50),
    gender VARCHAR(20),
    senior_citizen INTEGER,
    partner VARCHAR(3),
    dependents VARCHAR(3),
    tenure INTEGER,
    phone_service VARCHAR(3),
    multiple_lines VARCHAR(50),
    internet_service VARCHAR(50),
    online_security VARCHAR(50),
    online_backup VARCHAR(50),
    device_protection VARCHAR(50),
    tech_support VARCHAR(50),
    streaming_tv VARCHAR(50),
    streaming_movies VARCHAR(50),
    contract VARCHAR(50),
    paperless_billing VARCHAR(3),
    payment_method VARCHAR(50),
    monthly_charges VARCHAR(50),
    total_charges VARCHAR(50),
    churn VARCHAR(3)
);

COPY temp_customers(customer_id, gender, senior_citizen, partner, dependents, tenure, phone_service, multiple_lines, internet_service, online_security, online_backup, device_protection, tech_support, streaming_tv, streaming_movies, contract, paperless_billing, payment_method, monthly_charges, total_charges, churn)
FROM '/docker-entrypoint-initdb.d/WA_Fn-UseC_-Telco-Customer-Churn.xls'
DELIMITER ','
CSV HEADER;

INSERT INTO customers (
    customer_id, gender, senior_citizen, partner, dependents, tenure,
    phone_service, multiple_lines, internet_service, online_security,
    online_backup, device_protection, tech_support, streaming_tv,
    streaming_movies, contract, paperless_billing, payment_method,
    monthly_charges, total_charges, churn
)
SELECT 
    customer_id, gender, senior_citizen, partner, dependents, tenure,
    phone_service, multiple_lines, internet_service, online_security,
    online_backup, device_protection, tech_support, streaming_tv,
    streaming_movies, contract, paperless_billing, payment_method,
    CAST(NULLIF(TRIM(monthly_charges), '') AS NUMERIC),
    CAST(NULLIF(TRIM(total_charges), '') AS NUMERIC),
    churn
FROM temp_customers
ON CONFLICT (customer_id) DO NOTHING;

DROP TABLE temp_customers;

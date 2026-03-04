-- Seed data for banking demo
-- Counts: 5 branches, 20 customers, 30 accounts, 10 loans, 100 transactions

INSERT INTO branches (branch_id, branch_name, city)
VALUES
    (1, 'Fort Main Branch', 'Mumbai'),
    (2, 'MG Road Branch', 'Bengaluru'),
    (3, 'Banjara Hills Branch', 'Hyderabad'),
    (4, 'T Nagar Branch', 'Chennai'),
    (5, 'Connaught Place Branch', 'Delhi')
ON CONFLICT (branch_id) DO NOTHING;

INSERT INTO customers (customer_id, full_name, email, phone, city, branch_id, created_at)
VALUES
    (1, 'Aarav Mehta', 'aarav.mehta@example.com', '9000000001', 'Mumbai', 1, CURRENT_TIMESTAMP - INTERVAL '120 days'),
    (2, 'Diya Sharma', 'diya.sharma@example.com', '9000000002', 'Mumbai', 1, CURRENT_TIMESTAMP - INTERVAL '115 days'),
    (3, 'Vivaan Reddy', 'vivaan.reddy@example.com', '9000000003', 'Hyderabad', 3, CURRENT_TIMESTAMP - INTERVAL '110 days'),
    (4, 'Anaya Iyer', 'anaya.iyer@example.com', '9000000004', 'Chennai', 4, CURRENT_TIMESTAMP - INTERVAL '108 days'),
    (5, 'Aditya Rao', 'aditya.rao@example.com', '9000000005', 'Bengaluru', 2, CURRENT_TIMESTAMP - INTERVAL '106 days'),
    (6, 'Ishita Kapoor', 'ishita.kapoor@example.com', '9000000006', 'Delhi', 5, CURRENT_TIMESTAMP - INTERVAL '103 days'),
    (7, 'Krish Patel', 'krish.patel@example.com', '9000000007', 'Mumbai', 1, CURRENT_TIMESTAMP - INTERVAL '100 days'),
    (8, 'Myra Nair', 'myra.nair@example.com', '9000000008', 'Chennai', 4, CURRENT_TIMESTAMP - INTERVAL '96 days'),
    (9, 'Reyansh Gupta', 'reyansh.gupta@example.com', '9000000009', 'Delhi', 5, CURRENT_TIMESTAMP - INTERVAL '94 days'),
    (10, 'Sara Das', 'sara.das@example.com', '9000000010', 'Hyderabad', 3, CURRENT_TIMESTAMP - INTERVAL '92 days'),
    (11, 'Arjun Singh', 'arjun.singh@example.com', '9000000011', 'Bengaluru', 2, CURRENT_TIMESTAMP - INTERVAL '88 days'),
    (12, 'Kiara Joshi', 'kiara.joshi@example.com', '9000000012', 'Mumbai', 1, CURRENT_TIMESTAMP - INTERVAL '85 days'),
    (13, 'Rohan Malhotra', 'rohan.malhotra@example.com', '9000000013', 'Delhi', 5, CURRENT_TIMESTAMP - INTERVAL '81 days'),
    (14, 'Meera Pillai', 'meera.pillai@example.com', '9000000014', 'Chennai', 4, CURRENT_TIMESTAMP - INTERVAL '78 days'),
    (15, 'Nikhil Verma', 'nikhil.verma@example.com', '9000000015', 'Bengaluru', 2, CURRENT_TIMESTAMP - INTERVAL '75 days'),
    (16, 'Tara Kulkarni', 'tara.kulkarni@example.com', '9000000016', 'Mumbai', 1, CURRENT_TIMESTAMP - INTERVAL '70 days'),
    (17, 'Yash Chawla', 'yash.chawla@example.com', '9000000017', 'Hyderabad', 3, CURRENT_TIMESTAMP - INTERVAL '66 days'),
    (18, 'Pooja Menon', 'pooja.menon@example.com', '9000000018', 'Chennai', 4, CURRENT_TIMESTAMP - INTERVAL '62 days'),
    (19, 'Kabir Bhatia', 'kabir.bhatia@example.com', '9000000019', 'Delhi', 5, CURRENT_TIMESTAMP - INTERVAL '58 days'),
    (20, 'Neha Arora', 'neha.arora@example.com', '9000000020', 'Bengaluru', 2, CURRENT_TIMESTAMP - INTERVAL '54 days')
ON CONFLICT (customer_id) DO NOTHING;

INSERT INTO accounts (account_id, account_number, customer_id, branch_id, account_type, balance, status, opened_at)
VALUES
    (1, 'ACCT0000000000000001', 1, 1, 'savings', 185000.00, 'active', CURRENT_DATE - 320),
    (2, 'ACCT0000000000000002', 1, 1, 'current', 620000.00, 'active', CURRENT_DATE - 280),
    (3, 'ACCT0000000000000003', 2, 1, 'salary', 76000.00, 'active', CURRENT_DATE - 250),
    (4, 'ACCT0000000000000004', 2, 1, 'savings', 540000.00, 'active', CURRENT_DATE - 210),
    (5, 'ACCT0000000000000005', 3, 3, 'savings', 99000.00, 'active', CURRENT_DATE - 330),
    (6, 'ACCT0000000000000006', 3, 3, 'fixed_deposit', 980000.00, 'active', CURRENT_DATE - 200),
    (7, 'ACCT0000000000000007', 4, 4, 'salary', 54000.00, 'active', CURRENT_DATE - 190),
    (8, 'ACCT0000000000000008', 4, 4, 'savings', 121000.00, 'active', CURRENT_DATE - 180),
    (9, 'ACCT0000000000000009', 5, 2, 'current', 143000.00, 'active', CURRENT_DATE - 300),
    (10, 'ACCT0000000000000010', 5, 2, 'savings', 585000.00, 'active', CURRENT_DATE - 260),
    (11, 'ACCT0000000000000011', 6, 5, 'salary', 67000.00, 'active', CURRENT_DATE - 220),
    (12, 'ACCT0000000000000012', 6, 5, 'savings', 112000.00, 'active', CURRENT_DATE - 210),
    (13, 'ACCT0000000000000013', 7, 1, 'savings', 74000.00, 'active', CURRENT_DATE - 205),
    (14, 'ACCT0000000000000014', 8, 4, 'salary', 52000.00, 'active', CURRENT_DATE - 202),
    (15, 'ACCT0000000000000015', 8, 4, 'savings', 96000.00, 'active', CURRENT_DATE - 199),
    (16, 'ACCT0000000000000016', 9, 5, 'current', 760000.00, 'active', CURRENT_DATE - 195),
    (17, 'ACCT0000000000000017', 9, 5, 'savings', 102000.00, 'active', CURRENT_DATE - 190),
    (18, 'ACCT0000000000000018', 10, 3, 'salary', 61000.00, 'active', CURRENT_DATE - 185),
    (19, 'ACCT0000000000000019', 10, 3, 'savings', 119000.00, 'active', CURRENT_DATE - 180),
    (20, 'ACCT0000000000000020', 11, 2, 'savings', 132000.00, 'active', CURRENT_DATE - 175),
    (21, 'ACCT0000000000000021', 12, 1, 'salary', 83000.00, 'active', CURRENT_DATE - 170),
    (22, 'ACCT0000000000000022', 13, 5, 'savings', 690000.00, 'active', CURRENT_DATE - 165),
    (23, 'ACCT0000000000000023', 14, 4, 'current', 91000.00, 'active', CURRENT_DATE - 160),
    (24, 'ACCT0000000000000024', 15, 2, 'salary', 73000.00, 'active', CURRENT_DATE - 155),
    (25, 'ACCT0000000000000025', 15, 2, 'savings', 125000.00, 'active', CURRENT_DATE - 150),
    (26, 'ACCT0000000000000026', 16, 1, 'savings', 840000.00, 'active', CURRENT_DATE - 145),
    (27, 'ACCT0000000000000027', 17, 3, 'current', 510000.00, 'active', CURRENT_DATE - 140),
    (28, 'ACCT0000000000000028', 18, 4, 'salary', 64000.00, 'active', CURRENT_DATE - 135),
    (29, 'ACCT0000000000000029', 19, 5, 'savings', 930000.00, 'active', CURRENT_DATE - 130),
    (30, 'ACCT0000000000000030', 20, 2, 'savings', 137000.00, 'active', CURRENT_DATE - 125)
ON CONFLICT (account_id) DO NOTHING;

INSERT INTO loans (loan_id, customer_id, branch_id, loan_type, loan_amount, interest_rate, tenure_months, status, start_date)
VALUES
    (1, 1, 1, 'home', 2500000.00, 8.25, 240, 'active', CURRENT_DATE - 500),
    (2, 3, 3, 'vehicle', 650000.00, 9.10, 60, 'active', CURRENT_DATE - 400),
    (3, 5, 2, 'personal', 300000.00, 12.50, 36, 'active', CURRENT_DATE - 365),
    (4, 6, 5, 'education', 850000.00, 10.20, 84, 'active', CURRENT_DATE - 300),
    (5, 8, 4, 'home', 1800000.00, 8.75, 180, 'active', CURRENT_DATE - 280),
    (6, 10, 3, 'business', 1200000.00, 11.40, 96, 'active', CURRENT_DATE - 260),
    (7, 12, 1, 'vehicle', 780000.00, 9.40, 72, 'active', CURRENT_DATE - 240),
    (8, 14, 4, 'personal', 220000.00, 13.10, 24, 'closed', CURRENT_DATE - 420),
    (9, 17, 3, 'education', 600000.00, 10.00, 60, 'active', CURRENT_DATE - 200),
    (10, 19, 5, 'business', 1450000.00, 11.90, 120, 'active', CURRENT_DATE - 190)
ON CONFLICT (loan_id) DO NOTHING;

-- 100 synthetic transactions distributed across 30 accounts.
INSERT INTO transactions (txn_reference, account_id, amount, txn_type, channel, txn_date, description)
SELECT
    'TXN' || to_char(CURRENT_DATE, 'YYYYMMDD') || lpad(g::text, 8, '0') AS txn_reference,
    ((g - 1) % 30) + 1 AS account_id,
    ((g % 17) * 345.50 + 500)::numeric(14,2) AS amount,
    CASE WHEN g % 2 = 0 THEN 'credit' ELSE 'debit' END AS txn_type,
    CASE
        WHEN g % 5 = 0 THEN 'upi'
        WHEN g % 5 = 1 THEN 'atm'
        WHEN g % 5 = 2 THEN 'branch'
        WHEN g % 5 = 3 THEN 'netbanking'
        ELSE 'card'
    END AS channel,
    CASE
        WHEN g <= 15 THEN CURRENT_TIMESTAMP - ((g % 24) || ' hours')::interval
        WHEN g <= 45 THEN CURRENT_TIMESTAMP - (((g % 6) + 1) || ' days')::interval
        WHEN g <= 80 THEN CURRENT_TIMESTAMP - (((g % 23) + 7) || ' days')::interval
        ELSE CURRENT_TIMESTAMP - (((g % 150) + 31) || ' days')::interval
    END AS txn_date,
    'Seed transaction #' || g AS description
FROM generate_series(1, 100) AS g
ON CONFLICT (txn_reference) DO NOTHING;

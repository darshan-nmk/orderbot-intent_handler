-- Create the authentication and agent management database
CREATE DATABASE IF NOT EXISTS auth_and_agents;

-- Switch to the auth_and_agents database
USE auth_and_agents;

-- Users table for authentication and agent information
CREATE TABLE IF NOT EXISTS users (
    user_id INT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    shop_name VARCHAR(100) NOT NULL,
    database_name VARCHAR(100) NOT NULL,
    agent_name VARCHAR(100) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Indexes for faster lookups
CREATE INDEX idx_agent_name ON users(agent_name);
CREATE INDEX idx_database_name ON users(database_name);

-- Session management table
CREATE TABLE IF NOT EXISTS sessions (
    session_id VARCHAR(255) PRIMARY KEY,
    user_id INT NOT NULL,
    agent_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (agent_name) REFERENCES users(agent_name) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Function to get database connection info by agent name
DELIMITER //
CREATE FUNCTION IF NOT EXISTS get_agent_database(agent_name_param VARCHAR(100))
RETURNS JSON
DETERMINISTIC
READS SQL DATA
BEGIN
    DECLARE result JSON;
    
    SELECT JSON_OBJECT(
        'database_name', database_name,
        'shop_name', shop_name,
        'username', username,
        'agent_name', agent_name
    ) INTO result
    FROM users
    WHERE agent_name = agent_name_param
    AND is_active = TRUE
    LIMIT 1;
    
    RETURN result;
END //

DELIMITER ;

-- Sample data for testing
INSERT IGNORE INTO users (
    user_id,
    username, 
    password_hash, 
    email, 
    shop_name, 
    database_name, 
    agent_name
) VALUES 
(1, 'pizza_admin', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'pizza@example.com', 'Pizza Palace', 'pizza_palace_db', 'pizza_agent'),
(2, 'burger_admin', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'burger@example.com', 'Burger House', 'burger_house_db', 'burger_agent'),
(3, 'sushi_admin', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'sushi@example.com', 'Sushi Express', 'sushi_express_db', 'sushi_agent');

-- Create a view for agent information
CREATE OR REPLACE VIEW agent_info AS
SELECT 
    user_id,
    username,
    email,
    shop_name,
    database_name,
    agent_name,
    created_at,
    updated_at
FROM users
WHERE is_active = TRUE;

-- Create a view for active sessions
CREATE OR REPLACE VIEW active_sessions AS
SELECT 
    s.session_id,
    u.user_id,
    u.username,
    u.agent_name,
    s.created_at,
    s.expires_at
FROM sessions s
JOIN users u ON s.user_id = u.user_id
WHERE s.is_active = TRUE
AND s.expires_at > NOW();

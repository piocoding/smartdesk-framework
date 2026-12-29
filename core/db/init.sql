CREATE DATABASE registry_db;
CREATE DATABASE telemetry_db;
CREATE DATABASE control_db;
CREATE DATABASE auth_db;

\connect registry_db
CREATE TABLE devices (
  device_id      VARCHAR(64) PRIMARY KEY,
  name           VARCHAR(100) NOT NULL,
  type           VARCHAR(20)  NOT NULL,          -- sensor / actuator
  model          VARCHAR(50),
  bus            VARCHAR(10)  NOT NULL,          -- I2C / GPIO / SPI
  address_or_pin VARCHAR(20)  NOT NULL,
  capabilities   JSONB,
  mode           VARCHAR(10)  DEFAULT 'auto',    -- auto / manual
  status         VARCHAR(10)  DEFAULT 'offline', -- online / offline
  registered_at  TIMESTAMP    DEFAULT now(),
  last_seen      TIMESTAMP
);
CREATE TABLE alerts (
  alert_id   SERIAL PRIMARY KEY,
  device_id  VARCHAR(64) REFERENCES devices(device_id) ON DELETE CASCADE,
  type       VARCHAR(30),
  priority   VARCHAR(10),
  message    TEXT,
  status     VARCHAR(10) DEFAULT 'unread',
  created_at TIMESTAMP DEFAULT now(),
  updated_at TIMESTAMP DEFAULT now()
);

\connect telemetry_db
CREATE TABLE readings (
  reading_id  BIGSERIAL PRIMARY KEY,
  device_id   VARCHAR(64) NOT NULL,
  metric      VARCHAR(30) NOT NULL,
  value       REAL NOT NULL,
  unit        VARCHAR(10),
  recorded_at TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX idx_readings_device_time ON readings (device_id, recorded_at);

\connect control_db
CREATE TABLE thresholds (
  threshold_id SERIAL PRIMARY KEY,
  device_id    VARCHAR(64) NOT NULL,
  metric       VARCHAR(30) NOT NULL,
  on_value     REAL,
  off_value    REAL,
  updated_at   TIMESTAMP DEFAULT now(),
  UNIQUE (device_id, metric)
);
CREATE TABLE light_presets (
  preset_id    SERIAL PRIMARY KEY,
  name         VARCHAR(30) NOT NULL,
  servo_angles JSONB NOT NULL,
  brightness   INTEGER DEFAULT 80,
  is_default   BOOLEAN DEFAULT false
);
CREATE TABLE actuator_actions (
  action_id  BIGSERIAL PRIMARY KEY,
  device_id  VARCHAR(64) NOT NULL,
  preset_id  INTEGER REFERENCES light_presets(preset_id),
  action     VARCHAR(30) NOT NULL,
  value      REAL,
  trigger    VARCHAR(10) NOT NULL,   -- auto / manual
  result     VARCHAR(10),            -- ok / failed
  created_at TIMESTAMP DEFAULT now()
);

\connect auth_db
CREATE TABLE users (
  user_id       SERIAL PRIMARY KEY,
  username      VARCHAR(50) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at    TIMESTAMP DEFAULT now(),
  last_login_at TIMESTAMP
);

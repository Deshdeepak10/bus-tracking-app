import sqlite3
import json

# Connect to the database
conn = sqlite3.connect('bus_tracking.db')
cursor = conn.cursor()

# Create tables if they don't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS route (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        route_number TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        stops TEXT
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS driver (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        license_number TEXT UNIQUE NOT NULL
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS bus (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bus_id TEXT UNIQUE NOT NULL,
        route_id INTEGER,
        driver_id INTEGER,
        capacity INTEGER NOT NULL,
        current_occupancy INTEGER DEFAULT 0,
        FOREIGN KEY (route_id) REFERENCES route (id),
        FOREIGN KEY (driver_id) REFERENCES driver (id)
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS location (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bus_id INTEGER NOT NULL,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (bus_id) REFERENCES bus (id)
    )
''')

# Insert sample data
routes_data = [
    ('R101', 'Downtown Loop', json.dumps(['Central Station', 'City Mall', 'University', 'Hospital'])),
    ('R202', 'Airport Express', json.dumps(['Airport Terminal', 'Business District', 'Convention Center', 'Hotel Zone'])),
    ('R303', 'University Route', json.dumps(['Campus North', 'Student Housing', 'Library', 'Sports Complex'])),
    ('R404', 'Shopping Shuttle', json.dumps(['Mall Central', 'Outlet Park', 'Fashion District', 'Market Street'])),
    ('R505', 'Night Owl', json.dumps(['Downtown', 'Entertainment District', 'University', 'Residential Area']))
]

for route in routes_data:
    try:
        cursor.execute('INSERT INTO route (route_number, name, stops) VALUES (?, ?, ?)', route)
    except sqlite3.IntegrityError:
        pass  # Route already exists

drivers_data = [
    ('John Smith', 'DL123456'),
    ('Emily Johnson', 'DL789012'),
    ('Michael Brown', 'DL345678'),
    ('Sarah Davis', 'DL901234'),
    ('Robert Wilson', 'DL567890')
]

for driver in drivers_data:
    try:
        cursor.execute('INSERT INTO driver (name, license_number) VALUES (?, ?)', driver)
    except sqlite3.IntegrityError:
        pass  # Driver already exists

buses_data = [
    ('BUS001', 1, 1, 50, 25),
    ('BUS002', 2, 2, 40, 18),
    ('BUS003', 3, 3, 35, 12),
    ('BUS004', 4, 4, 45, 30),
    ('BUS005', 5, 5, 30, 8)
]

for bus in buses_data:
    try:
        cursor.execute('INSERT INTO bus (bus_id, route_id, driver_id, capacity, current_occupancy) VALUES (?, ?, ?, ?, ?)', bus)
    except sqlite3.IntegrityError:
        pass  # Bus already exists

# Commit changes and close connection
conn.commit()
conn.close()

print("Database initialized with sample data!")
# Real-Time Bus Tracking System

A comprehensive bus tracking system built with Python Flask, HTML, CSS, and JavaScript that provides real-time bus location tracking using Google Maps.

## Features

### User Interface
- Responsive design using Bootstrap 5
- Home page with bus routes and live tracking map
- Search functionality for buses by route number or stop

### Real-Time Bus Tracking
- Integration with Google Maps API
- Live bus location updates using WebSockets
- Automatic refreshing of bus positions without page reload

### Bus Information
- Display of bus details: route number, driver name, capacity, current occupancy
- Estimated arrival times at stops

### Student/Passenger Features
- Route selection and live status viewing
- Visual notification when bus is near selected stop

### Admin Dashboard
- Management of bus routes, drivers, and vehicles
- Add, update, and delete functionality for all entities
- Analytics dashboard with system statistics

### Backend Logic
- Python Flask server with SQLAlchemy ORM
- SQLite database with models for Bus, Route, Driver, and Location
- RESTful API endpoints for all functionality

### Real-Time Updates
- WebSocket integration for real-time location updates
- Simulated GPS data for demonstration purposes

## Installation

1. Clone the repository:
   ```
   git clone <repository-url>
   cd bus-tracking-system
   ```

2. Create a virtual environment:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

4. Run the application:
   ```
   python app.py
   ```

5. Open your browser and navigate to `http://localhost:5000`

## Project Structure

```
bus-tracking-system/
│
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── templates/             # HTML templates
│   ├── base.html          # Base template
│   ├── index.html         # Home page
│   ├── admin.html         # Admin dashboard
│   └── driver.html        # Driver portal
└── README.md              # This file
```

## API Endpoints

### Public Endpoints
- `GET /` - Home page
- `GET /admin` - Admin dashboard
- `GET /driver` - Driver portal

### API Routes
- `GET /api/routes` - Get all bus routes
- `GET /api/buses` - Get all buses
- `GET /api/bus/<id>/location` - Get current location of a bus
- `GET /api/route/<id>/buses` - Get all buses on a route

### Admin API
- `GET/POST /api/admin/routes` - Manage routes
- `GET/POST /api/admin/drivers` - Manage drivers
- `GET/POST /api/admin/buses` - Manage buses

### Driver API
- `POST /api/driver/update_location` - Update bus location

## Technology Stack

- **Backend**: Python Flask
- **Database**: SQLite
- **Frontend**: HTML5, CSS3, JavaScript
- **Frameworks**: Bootstrap 5, jQuery
- **Real-time Communication**: Flask-SocketIO
- **Maps**: Google Maps API

## Demo Features

The system includes a simulation feature that automatically moves buses around the map to demonstrate the real-time tracking capability. In a production environment, this would be replaced with actual GPS data from buses.

## Future Enhancements

- User authentication for admin and driver portals
- Mobile-responsive design optimizations
- Notification system for passengers
- Analytics dashboard with route performance metrics
- Integration with actual GPS hardware
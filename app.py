from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO, emit
import json
import random
import threading
import time
import hashlib
from datetime import datetime, timedelta

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bus_tracking.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Database Models
class AdminUser(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    
    def set_password(self, password):
        self.password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    def check_password(self, password):
        return self.password_hash == hashlib.sha256(password.encode()).hexdigest()

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, nullable=False)  # Driver ID or admin ID
    sender_type = db.Column(db.String(20), nullable=False)  # 'driver' or 'admin'
    recipient_id = db.Column(db.Integer)  # Specific recipient or NULL for broadcast
    recipient_type = db.Column(db.String(20))  # 'driver' or 'admin'
    subject = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=db.func.now())
    is_read = db.Column(db.Boolean, default=False)

class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    passenger_name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    subject = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer)  # 1-5 stars
    timestamp = db.Column(db.DateTime, nullable=False, default=db.func.now())
    status = db.Column(db.String(20), default='new')  # new, reviewed, resolved

class EmergencyAlert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'), nullable=False)
    alert_type = db.Column(db.String(50), nullable=False)  # accident, breakdown, security, medical
    description = db.Column(db.Text, nullable=False)
    location_latitude = db.Column(db.Float)
    location_longitude = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, nullable=False, default=db.func.now())
    status = db.Column(db.String(20), default='active')  # active, acknowledged, resolved
    
    bus = db.relationship('Bus')
    driver = db.relationship('Driver')

class Announcement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(20), default='normal')  # low, normal, high, urgent
    created_by = db.Column(db.String(100), nullable=False)  # Admin name
    timestamp = db.Column(db.DateTime, nullable=False, default=db.func.now())
    expires_at = db.Column(db.DateTime)  # When announcement should expire

class Trip(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    passenger_id = db.Column(db.String(100), nullable=False)  # Could be user ID or session ID
    route_id = db.Column(db.Integer, db.ForeignKey('route.id'), nullable=False)
    start_stop = db.Column(db.String(100), nullable=False)
    end_stop = db.Column(db.String(100), nullable=False)
    scheduled_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='scheduled')  # scheduled, active, completed, cancelled
    created_at = db.Column(db.DateTime, nullable=False, default=db.func.now())
    
    route = db.relationship('Route')

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    passenger_id = db.Column(db.String(100), nullable=False)  # Could be user ID or session ID
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=db.func.now())
    notification_type = db.Column(db.String(50))  # delay, change, info

class Bus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bus_id = db.Column(db.String(50), unique=True, nullable=False)
    route_id = db.Column(db.Integer, db.ForeignKey('route.id'), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    current_occupancy = db.Column(db.Integer, default=0)
    
    # Relationships
    route = db.relationship('Route', back_populates='buses')
    driver = db.relationship('Driver', back_populates='buses')

class Route(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    route_number = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    stops = db.Column(db.Text, nullable=False)  # JSON string of stops
    
    # Relationships
    buses = db.relationship('Bus', back_populates='route')

class Driver(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    license_number = db.Column(db.String(50), unique=True, nullable=False)
    
    # Relationships
    buses = db.relationship('Bus', back_populates='driver')

class Location(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False)
    
    # Relationship
    bus = db.relationship('Bus')

# Create tables
with app.app_context():
    db.create_all()
    
    # Create default admin user if it doesn't exist
    if not AdminUser.query.first():
        admin_user = AdminUser(username='admin')
        admin_user.set_password('admin123')  # Default password: admin123
        db.session.add(admin_user)
        db.session.commit()

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/admin')
def admin():
    # Check if user is logged in
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))
    return render_template('admin.html')

@app.route('/admin/login')
def admin_login():
    return render_template('login.html')

@app.route('/admin/login', methods=['POST'])
def admin_login_post():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    # Check credentials
    admin_user = AdminUser.query.filter_by(username=username).first()
    if admin_user and admin_user.check_password(password):
        session['admin_logged_in'] = True
        return jsonify({'success': True})
    else:
        return jsonify({'success': False})

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))

@app.route('/driver')
def driver():
    return render_template('driver.html')

# API Endpoints
@app.route('/api/routes')
def get_routes():
    routes = Route.query.all()
    routes_data = []
    for route in routes:
        routes_data.append({
            'id': route.id,
            'route_number': route.route_number,
            'name': route.name
        })
    return jsonify(routes_data)

@app.route('/api/buses')
def get_buses():
    buses = Bus.query.all()
    buses_data = []
    for bus in buses:
        buses_data.append({
            'id': bus.id,
            'bus_id': bus.bus_id,
            'route_id': bus.route_id,
            'driver_id': bus.driver_id,
            'capacity': bus.capacity,
            'current_occupancy': bus.current_occupancy
        })
    return jsonify(buses_data)

@app.route('/api/bus/<int:bus_id>/location')
def get_bus_location(bus_id):
    location = Location.query.filter_by(bus_id=bus_id).order_by(Location.timestamp.desc()).first()
    if location:
        return jsonify({
            'latitude': location.latitude,
            'longitude': location.longitude,
            'timestamp': location.timestamp.isoformat()
        })
    return jsonify({'error': 'Location not found'}), 404

@app.route('/api/route/<int:route_id>/buses')
def get_buses_on_route(route_id):
    buses = Bus.query.filter_by(route_id=route_id).all()
    buses_data = []
    for bus in buses:
        # Get latest location
        location = Location.query.filter_by(bus_id=bus.id).order_by(Location.timestamp.desc()).first()
        buses_data.append({
            'id': bus.id,
            'bus_id': bus.bus_id,
            'route_id': bus.route_id,
            'driver_name': bus.driver.name if bus.driver else 'Unknown',
            'capacity': bus.capacity,
            'current_occupancy': bus.current_occupancy,
            'latitude': location.latitude if location else None,
            'longitude': location.longitude if location else None
        })
    return jsonify(buses_data)

# Admin API endpoints
@app.route('/api/admin/routes', methods=['GET', 'POST'])
def admin_routes():
    if request.method == 'POST':
        data = request.json
        route = Route(
            route_number=data['route_number'],
            name=data['name'],
            stops=json.dumps(data['stops'])
        )
        db.session.add(route)
        db.session.commit()
        return jsonify({'success': True, 'id': route.id})
    else:
        routes = Route.query.all()
        routes_data = []
        for route in routes:
            routes_data.append({
                'id': route.id,
                'route_number': route.route_number,
                'name': route.name,
                'stops': json.loads(route.stops) if route.stops else []
            })
        return jsonify(routes_data)

@app.route('/api/admin/routes/<int:route_id>', methods=['PUT', 'DELETE'])
def admin_route_detail(route_id):
    route = Route.query.get_or_404(route_id)
    
    if request.method == 'PUT':
        data = request.json
        route.route_number = data.get('route_number', route.route_number)
        route.name = data.get('name', route.name)
        route.stops = json.dumps(data.get('stops', []))
        db.session.commit()
        return jsonify({'success': True})
    
    elif request.method == 'DELETE':
        db.session.delete(route)
        db.session.commit()
        return jsonify({'success': True})

@app.route('/api/admin/drivers', methods=['GET', 'POST'])
def admin_drivers():
    if request.method == 'POST':
        data = request.json
        driver = Driver(
            name=data['name'],
            license_number=data['license_number']
        )
        db.session.add(driver)
        db.session.commit()
        return jsonify({'success': True, 'id': driver.id})
    else:
        drivers = Driver.query.all()
        drivers_data = []
        for driver in drivers:
            # Count assigned buses
            assigned_buses_count = Bus.query.filter_by(driver_id=driver.id).count()
            drivers_data.append({
                'id': driver.id,
                'name': driver.name,
                'license_number': driver.license_number,
                'assigned_buses': assigned_buses_count
            })
        return jsonify(drivers_data)

@app.route('/api/admin/drivers/<int:driver_id>', methods=['PUT', 'DELETE'])
def admin_driver_detail(driver_id):
    driver = Driver.query.get_or_404(driver_id)
    
    if request.method == 'PUT':
        data = request.json
        driver.name = data.get('name', driver.name)
        driver.license_number = data.get('license_number', driver.license_number)
        db.session.commit()
        return jsonify({'success': True})
    
    elif request.method == 'DELETE':
        db.session.delete(driver)
        db.session.commit()
        return jsonify({'success': True})

@app.route('/api/admin/buses', methods=['GET', 'POST'])
def admin_buses():
    if request.method == 'POST':
        data = request.json
        bus = Bus(
            bus_id=data['bus_id'],
            route_id=data['route_id'],
            driver_id=data['driver_id'],
            capacity=data['capacity'],
            current_occupancy=data.get('current_occupancy', 0)
        )
        db.session.add(bus)
        db.session.commit()
        return jsonify({'success': True, 'id': bus.id})
    else:
        buses = Bus.query.all()
        buses_data = []
        for bus in buses:
            buses_data.append({
                'id': bus.id,
                'bus_id': bus.bus_id,
                'route_id': bus.route_id,
                'route_number': bus.route.route_number if bus.route else None,
                'driver_id': bus.driver_id,
                'driver_name': bus.driver.name if bus.driver else None,
                'capacity': bus.capacity,
                'current_occupancy': bus.current_occupancy
            })
        return jsonify(buses_data)

@app.route('/api/admin/buses/<int:bus_id>', methods=['PUT', 'DELETE'])
def admin_bus_detail(bus_id):
    bus = Bus.query.get_or_404(bus_id)
    
    if request.method == 'PUT':
        data = request.json
        bus.bus_id = data.get('bus_id', bus.bus_id)
        bus.route_id = data.get('route_id', bus.route_id)
        bus.driver_id = data.get('driver_id', bus.driver_id)
        bus.capacity = data.get('capacity', bus.capacity)
        bus.current_occupancy = data.get('current_occupancy', bus.current_occupancy)
        db.session.commit()
        return jsonify({'success': True})
    
    elif request.method == 'DELETE':
        db.session.delete(bus)
        db.session.commit()
        return jsonify({'success': True})

# Driver API endpoint for updating location
@app.route('/api/driver/update_location', methods=['POST'])
def update_location():
    data = request.json
    location = Location(
        bus_id=data['bus_id'],
        latitude=data['latitude'],
        longitude=data['longitude'],
        timestamp=db.func.now()
    )
    db.session.add(location)
    db.session.commit()
    
    # Emit real-time update via WebSocket
    socketio.emit('bus_location_update', {
        'bus_id': data['bus_id'],
        'latitude': data['latitude'],
        'longitude': data['longitude']
    })
    
    return jsonify({'success': True})

# Messaging endpoints
@app.route('/api/messages', methods=['GET', 'POST'])
def messages():
    if request.method == 'POST':
        data = request.json
        message = Message(
            sender_id=data['sender_id'],
            sender_type=data['sender_type'],
            recipient_id=data.get('recipient_id'),
            recipient_type=data.get('recipient_type'),
            subject=data['subject'],
            content=data['content']
        )
        db.session.add(message)
        db.session.commit()
        return jsonify({'success': True, 'id': message.id})
    else:
        # Get messages for a specific user
        sender_type = request.args.get('sender_type')
        recipient_id = request.args.get('recipient_id')
        messages = Message.query.filter(
            (Message.recipient_id == recipient_id) & (Message.recipient_type == sender_type)
        ).order_by(Message.timestamp.desc()).all()
        
        messages_data = []
        for msg in messages:
            messages_data.append({
                'id': msg.id,
                'sender_id': msg.sender_id,
                'sender_type': msg.sender_type,
                'subject': msg.subject,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'is_read': msg.is_read
            })
        return jsonify(messages_data)

@app.route('/api/messages/<int:message_id>/read', methods=['PUT'])
def mark_message_read(message_id):
    message = Message.query.get_or_404(message_id)
    message.is_read = True
    db.session.commit()
    return jsonify({'success': True})

# Feedback endpoints
@app.route('/api/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        data = request.json
        feedback_entry = Feedback(
            passenger_name=data.get('passenger_name'),
            email=data.get('email'),
            subject=data['subject'],
            content=data['content'],
            rating=data.get('rating')
        )
        db.session.add(feedback_entry)
        db.session.commit()
        return jsonify({'success': True, 'id': feedback_entry.id})
    else:
        # Get all feedback (admin only)
        feedback_entries = Feedback.query.order_by(Feedback.timestamp.desc()).all()
        feedback_data = []
        for fb in feedback_entries:
            feedback_data.append({
                'id': fb.id,
                'passenger_name': fb.passenger_name,
                'email': fb.email,
                'subject': fb.subject,
                'content': fb.content,
                'rating': fb.rating,
                'timestamp': fb.timestamp.isoformat(),
                'status': fb.status
            })
        return jsonify(feedback_data)

@app.route('/api/feedback/<int:feedback_id>/status', methods=['PUT'])
def update_feedback_status(feedback_id):
    feedback_entry = Feedback.query.get_or_404(feedback_id)
    data = request.json
    feedback_entry.status = data['status']
    db.session.commit()
    return jsonify({'success': True})

# Emergency alert endpoints
@app.route('/api/emergency_alerts', methods=['GET', 'POST'])
def emergency_alerts():
    if request.method == 'POST':
        data = request.json
        alert = EmergencyAlert(
            bus_id=data['bus_id'],
            driver_id=data['driver_id'],
            alert_type=data['alert_type'],
            description=data['description'],
            location_latitude=data.get('location_latitude'),
            location_longitude=data.get('location_longitude')
        )
        db.session.add(alert)
        db.session.commit()
        
        # Emit real-time alert via WebSocket
        socketio.emit('emergency_alert', {
            'id': alert.id,
            'bus_id': alert.bus_id,
            'alert_type': alert.alert_type,
            'description': alert.description,
            'timestamp': alert.timestamp.isoformat()
        })
        
        return jsonify({'success': True, 'id': alert.id})
    else:
        # Get all active emergency alerts
        alerts = EmergencyAlert.query.filter(EmergencyAlert.status == 'active').order_by(EmergencyAlert.timestamp.desc()).all()
        alerts_data = []
        for alert in alerts:
            alerts_data.append({
                'id': alert.id,
                'bus_id': alert.bus_id,
                'driver_id': alert.driver_id,
                'alert_type': alert.alert_type,
                'description': alert.description,
                'location_latitude': alert.location_latitude,
                'location_longitude': alert.location_longitude,
                'timestamp': alert.timestamp.isoformat(),
                'status': alert.status
            })
        return jsonify(alerts_data)

@app.route('/api/emergency_alerts/<int:alert_id>/status', methods=['PUT'])
def update_emergency_alert_status(alert_id):
    alert = EmergencyAlert.query.get_or_404(alert_id)
    data = request.json
    alert.status = data['status']
    db.session.commit()
    return jsonify({'success': True})

# Announcement endpoints
@app.route('/api/announcements', methods=['GET', 'POST'])
def announcements():
    if request.method == 'POST':
        data = request.json
        announcement = Announcement(
            title=data['title'],
            content=data['content'],
            priority=data.get('priority', 'normal'),
            created_by=data['created_by']
        )
        db.session.add(announcement)
        db.session.commit()
        return jsonify({'success': True, 'id': announcement.id})
    else:
        # Get all active announcements
        announcements = Announcement.query.order_by(Announcement.timestamp.desc()).all()
        announcements_data = []
        for ann in announcements:
            announcements_data.append({
                'id': ann.id,
                'title': ann.title,
                'content': ann.content,
                'priority': ann.priority,
                'created_by': ann.created_by,
                'timestamp': ann.timestamp.isoformat()
            })
        return jsonify(announcements_data)

@app.route('/api/announcements/<int:announcement_id>', methods=['DELETE'])
def delete_announcement(announcement_id):
    announcement = Announcement.query.get_or_404(announcement_id)
    db.session.delete(announcement)
    db.session.commit()
    return jsonify({'success': True})

# Trip planning endpoints
@app.route('/api/trips', methods=['GET', 'POST'])
def trips():
    if request.method == 'POST':
        data = request.json
        trip = Trip(
            passenger_id=data['passenger_id'],
            route_id=data['route_id'],
            start_stop=data['start_stop'],
            end_stop=data['end_stop'],
            scheduled_time=datetime.fromisoformat(data['scheduled_time'])
        )
        db.session.add(trip)
        db.session.commit()
        return jsonify({'success': True, 'id': trip.id})
    else:
        # Get trips for a passenger
        passenger_id = request.args.get('passenger_id')
        trips = Trip.query.filter_by(passenger_id=passenger_id).order_by(Trip.scheduled_time.desc()).all()
        trips_data = []
        for trip in trips:
            trips_data.append({
                'id': trip.id,
                'route_id': trip.route_id,
                'route_name': trip.route.name if trip.route else None,
                'start_stop': trip.start_stop,
                'end_stop': trip.end_stop,
                'scheduled_time': trip.scheduled_time.isoformat(),
                'status': trip.status,
                'created_at': trip.created_at.isoformat()
            })
        return jsonify(trips_data)

@app.route('/api/trips/<int:trip_id>', methods=['PUT', 'DELETE'])
def trip_detail(trip_id):
    trip = Trip.query.get_or_404(trip_id)
    
    if request.method == 'PUT':
        data = request.json
        trip.status = data.get('status', trip.status)
        db.session.commit()
        return jsonify({'success': True})
    
    elif request.method == 'DELETE':
        db.session.delete(trip)
        db.session.commit()
        return jsonify({'success': True})

# Notification endpoints
@app.route('/api/notifications', methods=['GET', 'POST'])
def notifications():
    if request.method == 'POST':
        data = request.json
        notification = Notification(
            passenger_id=data['passenger_id'],
            message=data['message'],
            notification_type=data.get('notification_type')
        )
        db.session.add(notification)
        db.session.commit()
        return jsonify({'success': True, 'id': notification.id})
    else:
        # Get notifications for a passenger
        passenger_id = request.args.get('passenger_id')
        notifications = Notification.query.filter_by(passenger_id=passenger_id).order_by(Notification.created_at.desc()).all()
        notifications_data = []
        for notif in notifications:
            notifications_data.append({
                'id': notif.id,
                'message': notif.message,
                'is_read': notif.is_read,
                'created_at': notif.created_at.isoformat(),
                'notification_type': notif.notification_type
            })
        return jsonify(notifications_data)

@app.route('/api/notifications/<int:notification_id>/read', methods=['PUT'])
def mark_notification_read(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    notification.is_read = True
    db.session.commit()
    return jsonify({'success': True})

# Bus arrival time prediction endpoint
@app.route('/api/bus/<int:bus_id>/arrival_time')
def get_bus_arrival_time(bus_id):
    # In a real implementation, this would calculate arrival time based on:
    # - Current bus location
    # - Distance to stop
    # - Traffic conditions
    # - Average speed
    
    # For demo purposes, we'll simulate a prediction
    bus = Bus.query.get_or_404(bus_id)
    location = Location.query.filter_by(bus_id=bus_id).order_by(Location.timestamp.desc()).first()
    
    if location:
        # Simulate arrival time (5-15 minutes from now)
        import random
        minutes = random.randint(5, 15)
        arrival_time = datetime.now() + timedelta(minutes=minutes)
        
        return jsonify({
            'bus_id': bus_id,
            'predicted_arrival_time': arrival_time.isoformat(),
            'minutes_until_arrival': minutes,
            'current_location': {
                'latitude': location.latitude,
                'longitude': location.longitude
            }
        })
    else:
        return jsonify({'error': 'Bus location not found'}), 404

# WebSocket event handlers
@socketio.on('connect')
def handle_connect():
    print('Client connected')

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

# Function to simulate bus movement (for demo purposes)
def simulate_bus_movement():
    with app.app_context():
        while True:
            buses = Bus.query.all()
            for bus in buses:
                # Get last location or create initial position
                last_location = Location.query.filter_by(bus_id=bus.id).order_by(Location.timestamp.desc()).first()
                
                if last_location:
                    # Move slightly from last position
                    new_lat = last_location.latitude + random.uniform(-0.001, 0.001)
                    new_lng = last_location.longitude + random.uniform(-0.001, 0.001)
                else:
                    # Initial position (Ghaziabad, UP, India)
                    new_lat = 28.6692 + random.uniform(-0.01, 0.01)
                    new_lng = 77.4538 + random.uniform(-0.01, 0.01)
                
                # Save new location
                location = Location(
                    bus_id=bus.id,
                    latitude=new_lat,
                    longitude=new_lng,
                    timestamp=db.func.now()
                )
                db.session.add(location)
                
                # Emit real-time update
                socketio.emit('bus_location_update', {
                    'bus_id': bus.bus_id,
                    'latitude': new_lat,
                    'longitude': new_lng
                })
            
            db.session.commit()
            time.sleep(5)  # Update every 5 seconds

if __name__ == '__main__':
    # Start simulation thread
    simulation_thread = threading.Thread(target=simulate_bus_movement)
    simulation_thread.daemon = True
    simulation_thread.start()
    
    socketio.run(app, debug=True, port=5002, allow_unsafe_werkzeug=True)

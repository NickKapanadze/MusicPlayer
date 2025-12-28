from flask import Flask, request
from flask_socketio import SocketIO, emit
from datetime import datetime
import sys
import os

# Add the FrontEnd directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'FrontEnd'))

from FrondEnd import create_frontend

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
socketio = SocketIO(app, cors_allowed_origins="*")

# Store devices keyed by `device_id`. Each value is a dict with keys:
# id, last_sid, ip, connected_at, status
connected_devices = {}
# Map socket.sid -> device_id for quick lookup on disconnect
sid_to_device = {}

# Register frontend routes
app.register_blueprint(create_frontend())

def _broadcast_devices(connected_only=True):
    """Emit the device update to all admin clients.
    By default only includes devices with status 'connected'."""
    if connected_only:
        devices = [d for d in connected_devices.values() if d.get('status') == 'connected']
    else:
        devices = list(connected_devices.values())
    # emit to all connected clients on the default namespace
    socketio.emit('device_update', {'devices': devices}, namespace='/')


@socketio.on('connect')
def handle_connect():
    """Handle raw socket connection. We wait for the client to 'register' to
    associate a stable `device_id`. We still record the sid -> IP mapping."""
    sid = request.sid
    ip = request.remote_addr
    print(f"Socket connected: sid={sid} ip={ip}")

    # Keep a temporary mapping from sid -> None until register
    sid_to_device[sid] = None
    # Optionally, notify admins that an unregistered socket connected (not included in device list)


@socketio.on('register')
def handle_register(data):
    """Client provides `device_id` after connecting. We store device info by
    that `device_id` and keep the latest `sid` and `ip` so reconnects preserve identity."""
    sid = request.sid
    ip = request.remote_addr
    device_id = None
    if isinstance(data, dict):
        device_id = data.get('device_id')

    # Fallback to IP-based id if none provided
    if not device_id:
        device_id = f"ip:{ip}"

    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    existing = connected_devices.get(device_id)
    if existing:
        # Update existing record with new sid and ip
        existing['last_sid'] = sid
        existing['ip'] = ip
        existing['connected_at'] = now
        existing['status'] = 'connected'
    else:
        connected_devices[device_id] = {
            'id': device_id,
            'last_sid': sid,
            'ip': ip,
            'connected_at': now,
            'status': 'connected'
        }

    sid_to_device[sid] = device_id

    print(f"Device registered: device_id={device_id} sid={sid} ip={ip}")

    # Notify all admin clients about the updated device list
    _broadcast_devices()

    # Confirm connection to client
    emit('connection_status', {'status': 'connected', 'device_id': device_id})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle socket disconnect: mark the associated device (if any) as disconnected."""
    sid = request.sid
    device_id = sid_to_device.pop(sid, None)
    print(f"Socket disconnect: sid={sid} -> device_id={device_id}")
    if device_id:
        device = connected_devices.get(device_id)
        if device:
            device['status'] = 'disconnected'
            device['last_sid'] = None
            # Optionally remove devices that you don't want to keep after disconnect
            # del connected_devices[device_id]

        # Broadcast updated connected-only list
        _broadcast_devices()


@socketio.on('request_devices')
def handle_request_devices():
    """Send current device list to requesting client (typically admin)"""
    _broadcast_devices()


@socketio.on('ping')
def handle_ping():
    """Handle ping from client to keep connection alive"""
    emit('pong')


if __name__ == '__main__':
    print("Starting SAGIT Server on http://localhost:5000")
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)

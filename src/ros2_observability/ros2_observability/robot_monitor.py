import json
import math
import time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String
from prometheus_client import Counter, Gauge, Histogram, start_http_server

# Prometheus metrics

MESSAGES = Counter('ros2_messages_total', 'ROS 2 messages received', ['topic'])

LINEAR_VELOCITY = Gauge('ros2_linear_velocity_mps', 'Last requested linear velocity in meters per second')

ANGULAR_VELOCITY = Gauge('ros2_angular_velocity_radps', 'Last requested angular velocity in radians per second')

INVALID_COMMANDS = Counter('ros2_invalid_commands_total', 'Invalid robot commands observed')

LAST_MESSAGE_TIMESTAMP = Gauge('ros2_last_message_timestamp_seconds', 'Unix timestamp of the last received command')

CALLBACK_DURATION = Histogram(
    'ros2_callback_duration_seconds',
    'Command callback processing duration in seconds',
    buckets=(
        0.00001,
        0.000025,
        0.00005,
        0.0001,
        0.00025,
        0.0005,
        0.001,
        0.0025,
        0.005,
        0.01,
        0.025,
        0.05,
        0.1
    )
)

BATTERY = Gauge('ros2_robot_battery_percent','Robot battery percentage')

ROBOT_ERRORS = Counter('ros2_robot_errors_total','Robot controller error increments observed')

class RobotMonitor(Node):
    def __init__(self):
        super().__init__('robot_monitor')
        self.previous_errors = None
        self.command_subscription = self.create_subscription(Twist, '/cmd_vel', self.command_callback, 10)
        self.status_subscription = self.create_subscription(String, '/robot/status', self.status_callback, 10)
        MESSAGES.labels(topic='/cmd_vel')
        MESSAGES.labels(topic='/robot/status')
        
        # Initialize unknown metrics
        LINEAR_VELOCITY.set(float('nan'))
        ANGULAR_VELOCITY.set(float('nan'))
        LAST_MESSAGE_TIMESTAMP.set(float('nan'))
        BATTERY.set(float('nan'))

        start_http_server(8000, addr='127.0.0.1')
        self.get_logger().info('Exporter listening on localhost:8000')

    def command_callback(self, msg):
        with CALLBACK_DURATION.time():
            MESSAGES.labels(topic='/cmd_vel').inc()

            # Register the timestamp of the last command
            LAST_MESSAGE_TIMESTAMP.set(time.time())

            # Extract requested velocities
            linear = msg.linear.x
            angular = msg.angular.z

            # Update velocity metrics
            LINEAR_VELOCITY.set(
                linear if math.isfinite(linear) else float('nan')
            )

            ANGULAR_VELOCITY.set(
                angular if math.isfinite(angular) else float('nan')
            )

            # Detect invalid commands
            if (
                not math.isfinite(linear)
                or not math.isfinite(angular)
                or abs(linear) > 1.0
                or abs(angular) > 2.0
            ):
                INVALID_COMMANDS.inc()

    def status_callback(self, msg):
        MESSAGES.labels(topic='/robot/status').inc()

        # Parse and validate JSON
        try:
            status = json.loads(msg.data)

            if not isinstance(status, dict):
                raise ValueError('Invalid status format')

            battery = status['battery']
            errors = status['errors']

            # Validate battery
            if (
                type(battery) not in (int, float)
                or not math.isfinite(battery)
                or not 0 <= battery <= 100
            ):
                raise ValueError('Invalid battery value')

            # Validate error counter
            if (
                type(errors) is not int
                or errors < 0
                or not math.isfinite(errors)
            ):
                raise ValueError('Invalid error counter')

        except (ValueError, KeyError, TypeError, OverflowError) as exc:
            self.get_logger().warning(f'Invalid robot status: {exc}')
            return

        # Update battery metric
        BATTERY.set(battery)

        # Calculate new errors
        if self.previous_errors is None:
            self.previous_errors = errors
            return

        if errors >= self.previous_errors:
            increment = errors - self.previous_errors
        else:
            # Controller restarted
            increment = errors

        ROBOT_ERRORS.inc(increment)

        # Save current error counter
        self.previous_errors = errors


def main(args=None):
    rclpy.init(args=args)
    node = RobotMonitor()
    try:
            rclpy.spin(node)
    except KeyboardInterrupt:
            pass
    finally:
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()

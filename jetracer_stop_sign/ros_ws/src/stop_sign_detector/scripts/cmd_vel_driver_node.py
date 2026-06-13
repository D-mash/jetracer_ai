#!/usr/bin/env python3
"""
cmd_vel_driver_node.py
----------------------
Subscribes to geometry_msgs/Twist and drives the Waveshare JetRacer's
PCA9685 board directly over I2C. This avoids the external `jetracer`
package dependency while staying ROS Melodic friendly.
"""

import signal
import sys
import time

import rospy
from geometry_msgs.msg import Twist

try:
    import smbus
except ImportError:  # pragma: no cover - hardware-only import
    smbus = None


def clamp(value, low=-1.0, high=1.0):
    return max(low, min(high, float(value)))


class PCA9685:
    MODE1 = 0x00
    PRESCALE = 0xFE
    LED0_ON_L = 0x06

    def __init__(self, bus, address, frequency_hz):
        self.bus = bus
        self.address = address
        self.frequency_hz = float(frequency_hz)
        self._configure()

    def _configure(self):
        old_mode = self.bus.read_byte_data(self.address, self.MODE1)
        prescale = int(round(25000000.0 / (4096.0 * self.frequency_hz)) - 1)

        sleep_mode = (old_mode & 0x7F) | 0x10
        self.bus.write_byte_data(self.address, self.MODE1, sleep_mode)
        self.bus.write_byte_data(self.address, self.PRESCALE, prescale)
        self.bus.write_byte_data(self.address, self.MODE1, old_mode)
        time.sleep(0.005)
        self.bus.write_byte_data(self.address, self.MODE1, old_mode | 0xA1)

    def set_pwm(self, channel, on_count, off_count):
        base = self.LED0_ON_L + 4 * int(channel)
        self.bus.write_byte_data(self.address, base + 0, on_count & 0xFF)
        self.bus.write_byte_data(self.address, base + 1, (on_count >> 8) & 0x0F)
        self.bus.write_byte_data(self.address, base + 2, off_count & 0xFF)
        self.bus.write_byte_data(self.address, base + 3, (off_count >> 8) & 0x0F)

    def set_pulse_us(self, channel, pulse_us):
        period_us = 1000000.0 / self.frequency_hz
        counts = int(round((pulse_us / period_us) * 4096.0))
        counts = max(0, min(4095, counts))
        self.set_pwm(channel, 0, counts)


class LocalRacecar:
    def __init__(self):
        if smbus is None:
            raise RuntimeError("python3-smbus is not installed")

        self.i2c_bus = rospy.get_param("~i2c_bus", 1)
        self.i2c_address = int(rospy.get_param("~i2c_address", 0x40))
        self.frequency_hz = float(rospy.get_param("~frequency_hz", 50.0))

        self.steering_channel = int(rospy.get_param("~steering_channel", 0))
        self.throttle_channel = int(rospy.get_param("~throttle_channel", 1))

        self.steering_gain = float(rospy.get_param("~steering_gain", -0.65))
        self.steering_offset = float(rospy.get_param("~steering_offset", 0.0))
        self.throttle_gain = float(rospy.get_param("~throttle_gain", 0.8))

        self.neutral_pulse_us = float(rospy.get_param("~neutral_pulse_us", 1500.0))
        self.pulse_span_us = float(rospy.get_param("~pulse_span_us", 500.0))

        self._bus = smbus.SMBus(self.i2c_bus)
        self._pwm = PCA9685(self._bus, self.i2c_address, self.frequency_hz)

        self._throttle = 0.0
        self._steering = 0.0
        self.steering = 0.0
        self.throttle = 0.0

    def _write_continuous_servo(self, channel, command):
        command = clamp(command)
        pulse_us = self.neutral_pulse_us + self.pulse_span_us * command
        self._pwm.set_pulse_us(channel, pulse_us)

    @property
    def steering(self):
        return self._steering

    @steering.setter
    def steering(self, value):
        self._steering = clamp(value)
        command = self._steering * self.steering_gain + self.steering_offset
        self._write_continuous_servo(self.steering_channel, command)

    @property
    def throttle(self):
        return self._throttle

    @throttle.setter
    def throttle(self, value):
        self._throttle = clamp(value)
        command = self._throttle * self.throttle_gain
        self._write_continuous_servo(self.throttle_channel, command)


class CmdVelDriverNode:
    def __init__(self):
        rospy.init_node("cmd_vel_driver_node", anonymous=False)

        self.cmd_topic = rospy.get_param("~cmd_vel_topic", "/jetracer/cmd_vel")
        self.command_timeout = float(rospy.get_param("~command_timeout", 0.5))
        self.max_throttle = float(rospy.get_param("~max_throttle", 0.25))
        self.max_steering = float(rospy.get_param("~max_steering", 1.0))

        self.last_cmd_at = 0.0
        self.last_cmd = Twist()
        self.car = LocalRacecar()
        self._shutdown_done = False

        rospy.Subscriber(self.cmd_topic, Twist, self.cb_cmd, queue_size=1)
        rospy.Timer(rospy.Duration(0.05), self.tick)
        rospy.on_shutdown(self.shutdown)
        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

        rospy.loginfo(
            "JetRacer cmd_vel driver ready. topic=%s i2c=0x%02x bus=%s",
            self.cmd_topic,
            self.car.i2c_address,
            self.car.i2c_bus,
        )

    def cb_cmd(self, msg):
        self.last_cmd = msg
        self.last_cmd_at = time.time()

    def tick(self, _evt):
        now = time.time()
        if self.last_cmd_at == 0.0 or (now - self.last_cmd_at) > self.command_timeout:
            throttle = 0.0
            steering = 0.0
        else:
            throttle = clamp(self.last_cmd.linear.x, -self.max_throttle, self.max_throttle)
            steering = clamp(self.last_cmd.angular.z, -self.max_steering, self.max_steering)

        self.car.steering = steering
        self.car.throttle = throttle

    def _force_neutral(self):
        # The PCA9685 keeps outputting the last pulse after the process exits, so
        # we write the neutral command several times to make the stop stick.
        for _ in range(8):
            self.car.steering = 0.0
            self.car.throttle = 0.0
            time.sleep(0.02)

    def _handle_signal(self, signum, _frame):
        try:
            rospy.loginfo("cmd_vel driver caught signal %s, forcing neutral", signum)
        except Exception:
            pass
        self.shutdown()
        try:
            rospy.signal_shutdown(f"signal {signum}")
        except Exception:
            pass
        raise SystemExit(0)

    def shutdown(self):
        if self._shutdown_done:
            return
        self._shutdown_done = True
        try:
            self._force_neutral()
        except Exception as exc:
            try:
                rospy.logwarn("cmd_vel driver shutdown neutral failed: %s", exc)
            except Exception:
                pass


if __name__ == "__main__":
    try:
        CmdVelDriverNode()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
    except SystemExit:
        pass

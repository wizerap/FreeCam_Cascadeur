import ctypes
import math
import sys
import time

import csc
import numpy as np
from PySide6 import QtCore, QtGui, QtQuick, QtWidgets


_controller = None
_SETTINGS = QtCore.QSettings("Cascadeur", "CameraFly")
_ACTIVATION_BUTTONS = (
    QtCore.Qt.MouseButton.LeftButton,
    QtCore.Qt.MouseButton.RightButton,
    QtCore.Qt.MouseButton.MiddleButton,
    QtCore.Qt.MouseButton.BackButton,
    QtCore.Qt.MouseButton.ForwardButton,
)
_ACTIVATION_KEY_OPTIONS = (
    (QtCore.Qt.Key.Key_Alt, 0x12, (0x12, 0xA4, 0xA5)),
    (QtCore.Qt.Key.Key_Shift, 0xA0, (0x10, 0xA0)),
    (QtCore.Qt.Key.Key_Control, 0xA2, (0x11, 0xA2)),
    (QtCore.Qt.Key.Key_Space, 0x20, (0x20,)),
)
_DEFAULT_ACTIVATION_BUTTON = 1
_ACTIVATION_OPTION_COUNT = len(_ACTIVATION_BUTTONS) + len(_ACTIVATION_KEY_OPTIONS)
_activation_button_index = max(0, min(
    _ACTIVATION_OPTION_COUNT - 1,
    int(_SETTINGS.value("activation_button", _DEFAULT_ACTIVATION_BUTTON))))
_DEFAULT_MOVE_SPEED = 300.0
_VERTICAL_SPEED_SCALE_MIN = 0.1
_VERTICAL_SPEED_SCALE_MAX = 1.0
_DEFAULT_VERTICAL_SPEED_SCALE = 0.5
_vertical_speed_scale = max(
    _VERTICAL_SPEED_SCALE_MIN,
    min(_VERTICAL_SPEED_SCALE_MAX, float(_SETTINGS.value(
        "vertical_speed_scale", _DEFAULT_VERTICAL_SPEED_SCALE))))
_SPEED_STEP_MIN = 10
_SPEED_STEP_MAX = 100
_DEFAULT_SPEED_STEP = 50
_raw_saved_speed_step = int(_SETTINGS.value("speed_step", _DEFAULT_SPEED_STEP))
_saved_speed_step = max(_SPEED_STEP_MIN, min(
    _SPEED_STEP_MAX, ((_raw_saved_speed_step + 5) // 10) * 10))
if _saved_speed_step != _raw_saved_speed_step:
    _SETTINGS.setValue("speed_step", _saved_speed_step)
_speed_step_percent = _saved_speed_step
_SENSITIVITY_MIN = 0.0005
_SENSITIVITY_MAX = 0.005
_SENSITIVITY_STEPS = 60
_SENSITIVITY_DISPLAY_MIN = 1
_SENSITIVITY_DISPLAY_MAX = 10
_DEFAULT_SENSITIVITY = 27
_DEFAULT_SENSITIVITY_DISPLAY = 5
_saved_sensitivity = max(1, min(
    _SENSITIVITY_STEPS, int(_SETTINGS.value("turn_sensitivity", _DEFAULT_SENSITIVITY))))
_turn_sensitivity = _SENSITIVITY_MIN + (_SENSITIVITY_MAX - _SENSITIVITY_MIN) * (
    _saved_sensitivity - 1) / (_SENSITIVITY_STEPS - 1)
if _SETTINGS.contains("camera_space_movement"):
    _camera_space_movement = _SETTINGS.value("camera_space_movement", False, type=bool)
elif _SETTINGS.contains("world_movement"):
    _camera_space_movement = not _SETTINGS.value("world_movement", False, type=bool)
    _SETTINGS.setValue("camera_space_movement", _camera_space_movement)
    _SETTINGS.remove("world_movement")
else:
    _camera_space_movement = False


def _clamp_sensitivity(value):
    return max(1, min(_SENSITIVITY_STEPS, int(value)))


def _sensitivity_value(step):
    return _SENSITIVITY_MIN + (_SENSITIVITY_MAX - _SENSITIVITY_MIN) * (
        _clamp_sensitivity(step) - 1) / (_SENSITIVITY_STEPS - 1)


def _sensitivity_display_value(step):
    step = _clamp_sensitivity(step)
    if step <= _DEFAULT_SENSITIVITY:
        return round(_SENSITIVITY_DISPLAY_MIN + (step - 1) * (
            _DEFAULT_SENSITIVITY_DISPLAY - _SENSITIVITY_DISPLAY_MIN) / (
                _DEFAULT_SENSITIVITY - 1))
    return round(_DEFAULT_SENSITIVITY_DISPLAY + (step - _DEFAULT_SENSITIVITY) * (
        _SENSITIVITY_DISPLAY_MAX - _DEFAULT_SENSITIVITY_DISPLAY) / (
            _SENSITIVITY_STEPS - _DEFAULT_SENSITIVITY))


def _sensitivity_storage_value(display_value):
    display_value = max(_SENSITIVITY_DISPLAY_MIN, min(
        _SENSITIVITY_DISPLAY_MAX, int(display_value)))
    if display_value <= _DEFAULT_SENSITIVITY_DISPLAY:
        return round(1 + (display_value - 1) * (_DEFAULT_SENSITIVITY - 1) / (
            _DEFAULT_SENSITIVITY_DISPLAY - 1))
    return round(_DEFAULT_SENSITIVITY + (display_value - _DEFAULT_SENSITIVITY_DISPLAY) * (
        _SENSITIVITY_STEPS - _DEFAULT_SENSITIVITY) / (
            _SENSITIVITY_DISPLAY_MAX - _DEFAULT_SENSITIVITY_DISPLAY))


_MOVE_KEYS = {
    QtCore.Qt.Key.Key_W,
    QtCore.Qt.Key.Key_S,
    QtCore.Qt.Key.Key_A,
    QtCore.Qt.Key.Key_D,
    QtCore.Qt.Key.Key_Q,
    QtCore.Qt.Key.Key_E,
}
_MOVE_VIRTUAL_KEYS = {
    0x57: QtCore.Qt.Key.Key_W,
    0x53: QtCore.Qt.Key.Key_S,
    0x41: QtCore.Qt.Key.Key_A,
    0x44: QtCore.Qt.Key.Key_D,
    0x51: QtCore.Qt.Key.Key_Q,
    0x45: QtCore.Qt.Key.Key_E,
}
_WORLD_UP = np.array([0.0, 1.0, 0.0])


def _rotate(vector, axis, angle):
    return (vector * math.cos(angle)
            + np.cross(axis, vector) * math.sin(angle)
            + axis * np.dot(axis, vector) * (1.0 - math.cos(angle)))


class _CameraFlyController(QtCore.QObject):
    def __init__(self, app, qt_app):
        super().__init__(qt_app)
        self._app = app
        self._qt_app = qt_app
        self._keys = set()
        self._active = False
        self._cursor_hidden = False
        self._cursor_lock_position = None
        self._cursor_warp_pending = False
        self._viewport_item = None
        self._extra_button_pressed = False
        self._move_speed = max(10.0, min(
            5000.0, float(_SETTINGS.value("move_speed", _DEFAULT_MOVE_SPEED))))
        self._last_mouse_position = None
        self._last_tick = time.perf_counter()
        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(2)
        self._timer.timeout.connect(self._on_timer)
        self._settings_timer = QtCore.QTimer(self)
        self._settings_timer.setSingleShot(True)
        self._settings_timer.setInterval(300)
        self._settings_timer.timeout.connect(_SETTINGS.sync)
        self._button_poll_timer = QtCore.QTimer(self)
        self._button_poll_timer.setInterval(10)
        self._button_poll_timer.timeout.connect(self._poll_extra_activation_button)
        self._sync_activation_button_polling()
        qt_app.installEventFilter(self)

    def _active_viewport(self):
        scene = self._app.current_scene()
        if scene is None:
            return None
        viewport = scene.active_viewport()
        if viewport is None:
            return None
        return viewport.domain_viewport()

    @staticmethod
    def _mouse_position(event):
        return event.globalPosition().toPoint()

    @staticmethod
    def _is_viewport_item(item):
        try:
            if item.objectName().lower() in ("viewport", "viewportitem"):
                return True
            return 'id="viewportItem"' in repr(item)
        except RuntimeError:
            return False

    def _viewport_item_at(self, watched):
        if not isinstance(watched, QtQuick.QQuickItem):
            return None
        item = watched
        while item is not None:
            if self._is_viewport_item(item):
                return item
            item = item.parentItem()
        return None

    def _viewport_item_under_cursor(self):
        position = QtGui.QCursor.pos()
        for window in QtGui.QGuiApplication.topLevelWindows():
            if not isinstance(window, QtQuick.QQuickWindow):
                continue
            root_item = window.contentItem()
            if root_item is None:
                continue
            pending = [root_item]
            while pending:
                item = pending.pop()
                if self._is_viewport_item(item):
                    try:
                        local_position = item.mapFromGlobal(QtCore.QPointF(position))
                        if item.contains(local_position):
                            return item
                    except RuntimeError as error:
                        QtCore.qWarning("FreeCamera skipped an invalid viewport item: %s" % error)
                pending.extend(item.childItems())
        return None

    def _begin_fly(self, position, viewport_item):
        self._active = True
        self._keys.clear()
        self._viewport_item = viewport_item
        self._cursor_lock_position = position
        self._cursor_warp_pending = False
        self._last_mouse_position = position
        self._last_tick = time.perf_counter()
        if not self._cursor_hidden:
            cursor = QtGui.QCursor(QtCore.Qt.CursorShape.BlankCursor)
            QtWidgets.QApplication.setOverrideCursor(cursor)
            self._cursor_hidden = True
        self._timer.start()
        return True

    def _end_fly(self):
        self._active = False
        self._keys.clear()
        self._last_mouse_position = None
        self._cursor_lock_position = None
        self._cursor_warp_pending = False
        self._timer.stop()
        if self._cursor_hidden:
            QtWidgets.QApplication.restoreOverrideCursor()
            self._cursor_hidden = False
        self._viewport_item = None

    def _look(self, event):
        position = self._mouse_position(event)
        lock_position = self._cursor_lock_position
        if lock_position is None:
            return
        if self._cursor_warp_pending and position == lock_position:
            self._cursor_warp_pending = False
            self._last_mouse_position = lock_position
            return

        self._cursor_warp_pending = False
        delta = position - lock_position
        if position != lock_position:
            QtGui.QCursor.setPos(lock_position)
            self._cursor_warp_pending = True
        self._last_mouse_position = lock_position
        if delta.isNull():
            return

        viewport = self._active_viewport()
        if viewport is None:
            return
        camera = viewport.camera_struct()
        offset = np.asarray(camera.target, dtype=float) - np.asarray(camera.position, dtype=float)
        distance = np.linalg.norm(offset)
        if distance <= 1e-8:
            return

        forward = offset / distance
        yaw = -delta.x() * _turn_sensitivity
        forward = _rotate(forward, _WORLD_UP, yaw)

        pitch = math.asin(float(np.clip(np.dot(forward, _WORLD_UP), -1.0, 1.0)))
        desired_pitch = float(np.clip(pitch - delta.y() * _turn_sensitivity,
                                      math.radians(-89.0), math.radians(89.0)))
        right = np.cross(forward, _WORLD_UP)
        right_length = np.linalg.norm(right)
        if right_length <= 1e-8:
            return
        forward = _rotate(forward, right / right_length, desired_pitch - pitch)

        camera.target = np.asarray(camera.position, dtype=float) + forward * distance
        viewport.set_camera_struct(camera)

    def _on_timer(self):
        try:
            self._move_camera()
        except Exception as error:
            QtCore.qCritical("FreeCamera movement failed: %s" % error)
            self._timer.stop()
            self._keys.clear()

    def _move_camera(self):
        now = time.perf_counter()
        elapsed = min(now - self._last_tick, 0.1)
        self._last_tick = now
        if not self._keys:
            return

        viewport = self._active_viewport()
        if viewport is None:
            return
        camera = viewport.camera_struct()
        position = np.asarray(camera.position, dtype=float)
        target = np.asarray(camera.target, dtype=float)
        forward = target - position
        forward_length = np.linalg.norm(forward)
        if forward_length <= 1e-8:
            return
        forward /= forward_length
        if not _camera_space_movement:
            forward[1] = 0.0
            horizontal_length = np.linalg.norm(forward)
            if horizontal_length <= 1e-8:
                forward = np.array([0.0, 0.0, -1.0])
            else:
                forward /= horizontal_length

        right = np.cross(forward, _WORLD_UP)
        right_length = np.linalg.norm(right)
        if right_length <= 1e-8:
            right = np.array([1.0, 0.0, 0.0])
        else:
            right /= right_length
        camera_up = np.cross(right, forward)
        camera_up_length = np.linalg.norm(camera_up)
        if camera_up_length > 1e-8:
            camera_up /= camera_up_length

        horizontal_movement = np.zeros(3)
        if QtCore.Qt.Key.Key_W in self._keys:
            horizontal_movement += forward
        if QtCore.Qt.Key.Key_S in self._keys:
            horizontal_movement -= forward
        if QtCore.Qt.Key.Key_D in self._keys:
            horizontal_movement += right
        if QtCore.Qt.Key.Key_A in self._keys:
            horizontal_movement -= right
        vertical = camera_up if _camera_space_movement else _WORLD_UP
        vertical_movement = np.zeros(3)
        if QtCore.Qt.Key.Key_E in self._keys:
            vertical_movement += vertical
        if QtCore.Qt.Key.Key_Q in self._keys:
            vertical_movement -= vertical

        movement = horizontal_movement + vertical_movement
        movement_length = np.linalg.norm(movement)
        if movement_length <= 1e-8:
            return
        movement = (horizontal_movement + vertical_movement * _vertical_speed_scale)
        movement *= (self._move_speed * elapsed) / movement_length
        camera.position = position + movement
        camera.target = target + movement
        viewport.set_camera_struct(camera)

    def eventFilter(self, watched, event):
        try:
            return self._handle_event(watched, event)
        except Exception as error:
            QtCore.qCritical("FreeCamera event handling failed: %s" % error)
            if self._active and event.type() in (
                    QtCore.QEvent.Type.Shortcut,
                    QtCore.QEvent.Type.ShortcutOverride,
                    QtCore.QEvent.Type.KeyPress,
                    QtCore.QEvent.Type.KeyRelease):
                event.accept()
                return True
            return False

    def _handle_event(self, watched, event):
        event_type = event.type()
        if event_type == QtCore.QEvent.Type.ApplicationDeactivate:
            self._end_fly()
            return False

        activation_button = _activation_mouse_button()
        if event_type in (QtCore.QEvent.Type.KeyPress, QtCore.QEvent.Type.KeyRelease):
            if _activation_key_matches(event):
                if event.isAutoRepeat():
                    if self._active:
                        event.accept()
                        return True
                    return False

                if event_type == QtCore.QEvent.Type.KeyPress:
                    if not self._active:
                        viewport_item = self._viewport_item_at(watched)
                        if viewport_item is None:
                            viewport_item = self._viewport_item_under_cursor()
                        if viewport_item is not None:
                            self._extra_button_pressed = True
                            self._begin_fly(QtGui.QCursor.pos(), viewport_item)
                    if self._active:
                        event.accept()
                        return True

                self._extra_button_pressed = False
                if self._active:
                    self._end_fly()
                    event.accept()
                    return True

        if event_type == QtCore.QEvent.Type.MouseButtonPress:
            if activation_button is not None and event.button() == activation_button:
                viewport_item = self._viewport_item_at(watched)
                if viewport_item is None:
                    return False
                if self._begin_fly(self._mouse_position(event), viewport_item):
                    event.accept()
                    return True
            return False

        if event_type == QtCore.QEvent.Type.MouseButtonRelease:
            if activation_button is not None and event.button() == activation_button:
                if self._active:
                    self._end_fly()
                    event.accept()
                    return True
            return False

        if not self._active:
            return False

        if event_type == QtCore.QEvent.Type.Shortcut:
            event.accept()
            return True

        if event_type == QtCore.QEvent.Type.ShortcutOverride:
            event.accept()
            return True

        if event_type == QtCore.QEvent.Type.MouseMove:
            self._look(event)
            return True

        if event_type == QtCore.QEvent.Type.Wheel:
            delta = event.angleDelta().y()
            if delta:
                speed_factor = 1.0 + _speed_step_percent / 100.0
                self._move_speed = max(10.0, min(
                    5000.0, self._move_speed * (speed_factor ** (delta / 120.0))))
                _SETTINGS.setValue("move_speed", self._move_speed)
                self._settings_timer.start()
            event.accept()
            return True

        if event_type == QtCore.QEvent.Type.KeyPress:
            key = event.key()
            virtual_key = event.nativeVirtualKey()
            mapped_key = _MOVE_VIRTUAL_KEYS.get(virtual_key, key)
            if key == QtCore.Qt.Key.Key_Escape:
                self._end_fly()
            elif mapped_key in _MOVE_KEYS:
                self._keys.add(mapped_key)
            event.accept()
            return True

        if event_type == QtCore.QEvent.Type.KeyRelease:
            virtual_key = event.nativeVirtualKey()
            mapped_key = _MOVE_VIRTUAL_KEYS.get(virtual_key, event.key())
            self._keys.discard(mapped_key)
            event.accept()
            return True

        return False

    def _sync_activation_button_polling(self):
        if sys.platform == "win32" and _activation_button_index >= 3:
            self._button_poll_timer.start()
        else:
            self._button_poll_timer.stop()
            self._extra_button_pressed = False

    def _poll_extra_activation_button(self):
        virtual_key = _activation_poll_virtual_key()
        if virtual_key is None:
            self._sync_activation_button_polling()
            return

        pressed = bool(ctypes.windll.user32.GetAsyncKeyState(virtual_key) & 0x8000)
        if pressed == self._extra_button_pressed:
            return

        self._extra_button_pressed = pressed
        if pressed:
            if not self._active:
                viewport_item = self._viewport_item_under_cursor()
                if viewport_item is not None:
                    self._begin_fly(QtGui.QCursor.pos(), viewport_item)
        elif self._active:
            self._end_fly()

    def _activation_button_changed(self):
        if self._active:
            self._end_fly()
        self._extra_button_pressed = False
        self._sync_activation_button_polling()

    def stop(self):
        self._end_fly()
        self._button_poll_timer.stop()
        self._qt_app.removeEventFilter(self)
        if self._settings_timer.isActive():
            self._settings_timer.stop()
            _SETTINGS.sync()
        self.deleteLater()


def is_enabled():
    return _controller is not None


def set_enabled(enabled):
    global _controller
    if enabled:
        if _controller is not None:
            return True

        app = csc.app.get_application()
        qt_app = QtWidgets.QApplication.instance()
        if app is None or qt_app is None or app.current_scene() is None:
            return False
        _controller = _CameraFlyController(app, qt_app)
        return True

    if _controller is not None:
        _controller.stop()
        _controller = None
    return False


def _activation_mouse_button():
    if _activation_button_index >= len(_ACTIVATION_BUTTONS):
        return None
    return _ACTIVATION_BUTTONS[_activation_button_index]


def _activation_key_option():
    key_index = _activation_button_index - len(_ACTIVATION_BUTTONS)
    if 0 <= key_index < len(_ACTIVATION_KEY_OPTIONS):
        return _ACTIVATION_KEY_OPTIONS[key_index]
    return None


def _activation_poll_virtual_key():
    if 3 <= _activation_button_index < len(_ACTIVATION_BUTTONS):
        return 0x05 + (_activation_button_index - 3)
    key_option = _activation_key_option()
    return key_option[1] if key_option is not None else None


def _activation_key_matches(event):
    key_option = _activation_key_option()
    if key_option is None:
        return False
    key, virtual_key, accepted_virtual_keys = key_option
    if event.key() != key:
        return False
    native_virtual_key = event.nativeVirtualKey()
    if native_virtual_key and native_virtual_key not in accepted_virtual_keys:
        return False
    if sys.platform == "win32" and key in (
            QtCore.Qt.Key.Key_Shift, QtCore.Qt.Key.Key_Control):
        if native_virtual_key in (0x10, 0x11):
            return bool(ctypes.windll.user32.GetAsyncKeyState(virtual_key) & 0x8000)
    return True


def get_activation_button_index():
    return _activation_button_index


def set_activation_button_index(value):
    global _activation_button_index
    _activation_button_index = max(0, min(_ACTIVATION_OPTION_COUNT - 1, int(value)))
    _SETTINGS.setValue("activation_button", _activation_button_index)
    if _controller is not None:
        _controller._activation_button_changed()


def get_turn_sensitivity_display():
    return _sensitivity_display_value(_SETTINGS.value(
        "turn_sensitivity", _DEFAULT_SENSITIVITY))


def set_turn_sensitivity_display(value):
    set_turn_sensitivity(_sensitivity_storage_value(value))


def set_turn_sensitivity(value):
    global _turn_sensitivity
    step = _clamp_sensitivity(value)
    _SETTINGS.setValue("turn_sensitivity", step)
    _turn_sensitivity = _sensitivity_value(step)


def get_speed_step_display():
    return max(1, min(10, int(round(_speed_step_percent / 10.0))))


def set_speed_step_display(value):
    set_speed_step(max(1, min(10, int(value))) * 10)


def set_speed_step(value):
    global _speed_step_percent
    _speed_step_percent = max(_SPEED_STEP_MIN, min(_SPEED_STEP_MAX, int(value)))
    _SETTINGS.setValue("speed_step", _speed_step_percent)


def set_vertical_speed_scale(value):
    global _vertical_speed_scale
    _vertical_speed_scale = max(
        _VERTICAL_SPEED_SCALE_MIN, min(_VERTICAL_SPEED_SCALE_MAX, float(value)))
    _SETTINGS.setValue("vertical_speed_scale", _vertical_speed_scale)


def is_camera_space_movement():
    return _camera_space_movement


def set_camera_space_movement(enabled):
    global _camera_space_movement
    _camera_space_movement = bool(enabled)
    _SETTINGS.setValue("camera_space_movement", _camera_space_movement)


def __reload_cleanup__():
    global _controller
    if _controller is not None:
        _controller.stop()
        _controller = None

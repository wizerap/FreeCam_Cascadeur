import shiboken6
from PySide6 import QtCore


_SETTINGS = QtCore.QSettings("Cascadeur", "CameraFly")
_DEFAULT_VERTICAL_SPEED_SCALE = 0.5


class FreeCameraSettingsModel(QtCore.QObject):
	enabled_changed = QtCore.Signal()
	activation_button_changed = QtCore.Signal()
	turn_sensitivity_changed = QtCore.Signal()
	speed_step_changed = QtCore.Signal()
	vertical_speed_scale_changed = QtCore.Signal()
	camera_space_movement_changed = QtCore.Signal()

	def __init__(self, parent=None):
		super().__init__(parent)
		self._sync_timer = QtCore.QTimer(self)
		self._sync_timer.setSingleShot(True)
		self._sync_timer.setInterval(250)
		self._sync_timer.timeout.connect(_SETTINGS.sync)

	@QtCore.Property(bool, notify=enabled_changed, final=True)
	def enabled(self):
		from commands import free_camera
		return free_camera.is_enabled()

	@enabled.setter
	def enabled(self, value):
		from commands import free_camera
		free_camera.set_enabled(bool(value))
		self.enabled_changed.emit()

	@QtCore.Property(int, notify=activation_button_changed, final=True)
	def activation_button(self):
		from commands import free_camera
		return free_camera.get_activation_button_index()

	@activation_button.setter
	def activation_button(self, value):
		value = max(0, min(8, int(value)))
		if self.activation_button == value:
			return

		from commands import free_camera
		free_camera.set_activation_button_index(value)
		self._sync_timer.start()
		self.activation_button_changed.emit()

	@QtCore.Property(int, notify=turn_sensitivity_changed, final=True)
	def turn_sensitivity(self):
		from commands import free_camera
		return free_camera.get_turn_sensitivity_display()

	@turn_sensitivity.setter
	def turn_sensitivity(self, value):
		value = max(1, min(10, int(value)))
		if self.turn_sensitivity == value:
			return

		from commands import free_camera
		free_camera.set_turn_sensitivity_display(value)
		self._sync_timer.start()
		self.turn_sensitivity_changed.emit()

	@QtCore.Property(int, notify=speed_step_changed, final=True)
	def speed_step(self):
		from commands import free_camera
		return free_camera.get_speed_step_display()

	@speed_step.setter
	def speed_step(self, value):
		value = max(1, min(10, int(value)))
		if self.speed_step == value:
			return

		from commands import free_camera
		free_camera.set_speed_step_display(value)
		self._sync_timer.start()
		self.speed_step_changed.emit()

	@QtCore.Property(float, notify=vertical_speed_scale_changed, final=True)
	def vertical_speed_scale(self):
		return max(0.1, min(1.0, float(_SETTINGS.value(
			"vertical_speed_scale", _DEFAULT_VERTICAL_SPEED_SCALE))))

	@vertical_speed_scale.setter
	def vertical_speed_scale(self, value):
		value = max(0.1, min(1.0, float(value)))
		if abs(self.vertical_speed_scale - value) < 1e-6:
			return

		from commands import free_camera
		free_camera.set_vertical_speed_scale(value)
		self._sync_timer.start()
		self.vertical_speed_scale_changed.emit()

	@QtCore.Property(bool, notify=camera_space_movement_changed, final=True)
	def camera_space_movement(self):
		from commands import free_camera
		return free_camera.is_camera_space_movement()

	@camera_space_movement.setter
	def camera_space_movement(self, value):
		value = bool(value)
		if self.camera_space_movement == value:
			return

		from commands import free_camera
		free_camera.set_camera_space_movement(value)
		self._sync_timer.start()
		self.camera_space_movement_changed.emit()


def qml_workspace_widget_name():
	return "WorkspaceWidget"


def get_widget_type_title():
	return "FreeCameraSettings", "FreeCam by Wize"


def qml_view_name():
	return "view"


def create_model():
	model = FreeCameraSettingsModel()
	pointer = shiboken6.getCppPointer(model)
	if isinstance(pointer, tuple):
		pointer = pointer[0]
	return model, pointer

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

import Themes
import Workspaces

Item {
	id: root
	property var modelFromPy: null
	readonly property var model: modelFromPy
	anchors.fill: parent
	implicitWidth: 360
	implicitHeight: 524
	property real compactScale: Math.max(0.55, Math.min(1.0,
		(height - title.height - 24) / (implicitHeight - title.height - 24)))

	Rectangle {
		anchors.fill: title
		visible: title.enabled
		color: Theme.colors.workspaceStackTabBackgroundActive
	}

	WidgetTitle {
		id: title
		width: root.width
		height: enabled ? implicitHeight : 0
		sceneWidget: root
	}

	ColumnLayout {
		anchors.left: parent.left
		anchors.right: parent.right
		anchors.top: title.bottom
		anchors.bottom: parent.bottom
		anchors.margins: 12
		spacing: 10 * root.compactScale

		RowLayout {
			Layout.fillWidth: true
			Layout.minimumHeight: 0
			CheckBox {
				id: enabledCheckBox
				Layout.minimumHeight: 0
				Layout.preferredHeight: 30 * root.compactScale
				text: ""
				checked: root.model ? root.model.enabled : false
				onToggled: if (root.model) root.model.enabled = checked
			}
			Text {
				text: "Enabled"
				color: root.model && root.model.enabled ? "green" : "red"
				Layout.minimumHeight: 0
				Layout.fillWidth: true
				verticalAlignment: Text.AlignVCenter
			}
		}

		Text {
			text: "Camera rotation sensitivity"
			color: Theme.colors.textBright
			font.bold: true
			Layout.minimumHeight: 0
			Layout.fillWidth: true
		}

		RowLayout {
			Layout.fillWidth: true
			Layout.minimumHeight: 0
			Slider {
				id: sensitivitySlider
				Layout.minimumHeight: 0
				Layout.preferredHeight: 30 * root.compactScale
				Layout.fillWidth: true
				from: 1
				to: 10
				stepSize: 1
				snapMode: Slider.SnapAlways
				background: Rectangle {
					x: sensitivitySlider.leftPadding
					y: sensitivitySlider.topPadding + (sensitivitySlider.availableHeight - height) / 2
					width: sensitivitySlider.availableWidth
					height: 4
					radius: 2
					color: "#20242a"
					Rectangle {
						width: sensitivitySlider.visualPosition * parent.width
						height: parent.height
						radius: parent.radius
						color: "#f0f0f0"
					}
				}
				value: root.modelFromPy ? root.modelFromPy.turn_sensitivity : 5
				onMoved: if (root.modelFromPy) root.modelFromPy.turn_sensitivity = Math.round(value)
			}
			Text {
				text: Math.round(sensitivitySlider.value).toString()
				color: "white"
				font.bold: true
				font.pixelSize: 12
				Layout.minimumHeight: 0
				horizontalAlignment: Text.AlignRight
				Layout.preferredWidth: 28
			}
		}

		Text {
			text: "Hold the selected button + WASD/QE to control camera."
			color: Theme.colors.text
			Layout.minimumHeight: 0
			Layout.fillWidth: true
			wrapMode: Text.WordWrap
		}

		Text {
			text: "Flight speed step"
			color: Theme.colors.textBright
			font.bold: true
			Layout.minimumHeight: 0
			Layout.fillWidth: true
		}

		RowLayout {
			Layout.fillWidth: true
			Layout.minimumHeight: 0
			Slider {
				id: speedStepSlider
				Layout.minimumHeight: 0
				Layout.preferredHeight: 30 * root.compactScale
				Layout.fillWidth: true
				from: 1
				to: 10
				stepSize: 1
				snapMode: Slider.SnapAlways
				background: Rectangle {
					x: speedStepSlider.leftPadding
					y: speedStepSlider.topPadding + (speedStepSlider.availableHeight - height) / 2
					width: speedStepSlider.availableWidth
					height: 4
					radius: 2
					color: "#20242a"
					Rectangle {
						width: speedStepSlider.visualPosition * parent.width
						height: parent.height
						radius: parent.radius
						color: "#f0f0f0"
					}
				}
				value: root.modelFromPy ? root.modelFromPy.speed_step : 5
				onMoved: if (root.modelFromPy) root.modelFromPy.speed_step = Math.round(value)
			}
			Text {
				text: Math.round(speedStepSlider.value).toString()
				color: "white"
				font.bold: true
				font.pixelSize: 12
				Layout.minimumHeight: 0
				horizontalAlignment: Text.AlignRight
				Layout.preferredWidth: 28
			}
		}

		Text {
			text: "Hold the selected button and scroll to adjust flight speed."
			color: Theme.colors.text
			Layout.minimumHeight: 0
			wrapMode: Text.WordWrap
			Layout.fillWidth: true
		}

		Text {
			text: "Vertical speed scale"
			color: Theme.colors.textBright
			font.bold: true
			Layout.minimumHeight: 0
			Layout.fillWidth: true
		}

		RowLayout {
			Layout.fillWidth: true
			Layout.minimumHeight: 0
			Slider {
				id: verticalSpeedScaleSlider
				Layout.minimumHeight: 0
				Layout.preferredHeight: 30 * root.compactScale
				Layout.fillWidth: true
				from: 0.1
				to: 1.0
				stepSize: 0.1
				snapMode: Slider.SnapAlways
				background: Rectangle {
					x: verticalSpeedScaleSlider.leftPadding
					y: verticalSpeedScaleSlider.topPadding + (verticalSpeedScaleSlider.availableHeight - height) / 2
					width: verticalSpeedScaleSlider.availableWidth
					height: 4
					radius: 2
					color: "#20242a"
					Rectangle {
						width: verticalSpeedScaleSlider.visualPosition * parent.width
						height: parent.height
						radius: parent.radius
						color: "#f0f0f0"
					}
				}
				value: root.modelFromPy ? root.modelFromPy.vertical_speed_scale : 0.5
				onMoved: if (root.modelFromPy) root.modelFromPy.vertical_speed_scale = Math.round(value * 10) / 10
			}
			Text {
				text: Number(verticalSpeedScaleSlider.value).toFixed(1)
				color: "white"
				font.bold: true
				font.pixelSize: 12
				Layout.minimumHeight: 0
				horizontalAlignment: Text.AlignRight
				Layout.preferredWidth: 42
			}
		}

		RowLayout {
			Layout.fillWidth: true
			Layout.minimumHeight: 0
			CheckBox {
				id: cameraSpaceCheckBox
				Layout.minimumHeight: 0
				Layout.preferredHeight: 30 * root.compactScale
				text: ""
				checked: root.model ? root.model.camera_space_movement : false
				onToggled: if (root.model) root.model.camera_space_movement = checked
			}
			Text {
				text: "Camera Space Movement"
				color: Theme.colors.textBright
				font.bold: true
				Layout.minimumHeight: 0
				Layout.fillWidth: true
				verticalAlignment: Text.AlignVCenter
			}
		}

		Text {
			text: "Activation input"
			color: Theme.colors.textBright
			font.bold: true
			Layout.minimumHeight: 0
			Layout.fillWidth: true
		}

		ComboBox {
			Layout.fillWidth: true
			Layout.minimumHeight: 0
			Layout.preferredHeight: 36 * root.compactScale
			model: ["Left Mouse Button", "Right Mouse Button", "Middle Mouse Button", "Mouse 4", "Mouse 5", "Alt", "LShift", "LCtrl", "Space"]
			currentIndex: root.model ? root.model.activation_button : 1
			onActivated: if (root.model) root.model.activation_button = currentIndex
		}
	}
}

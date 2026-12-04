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
	implicitHeight: 430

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
		spacing: 10

		RowLayout {
			Layout.fillWidth: true
			CheckBox {
				id: enabledCheckBox
				text: ""
				checked: root.model ? root.model.enabled : false
				onToggled: if (root.model) root.model.enabled = checked
			}
			Text {
				text: "Enabled"
				color: root.model && root.model.enabled ? "green" : "red"
				Layout.fillWidth: true
				verticalAlignment: Text.AlignVCenter
			}
		}

		Text {
			text: "Camera rotation sensitivity"
			color: Theme.colors.textBright
			font.bold: true
			Layout.fillWidth: true
		}

		RowLayout {
			Layout.fillWidth: true
			Slider {
				id: sensitivitySlider
				Layout.fillWidth: true
				from: 1
				to: 10
				stepSize: 1
				snapMode: Slider.SnapAlways
				value: root.modelFromPy ? root.modelFromPy.turn_sensitivity : 5
				onMoved: if (root.modelFromPy) root.modelFromPy.turn_sensitivity = Math.round(value)
			}
			Text {
				text: Math.round(sensitivitySlider.value).toString()
				color: "white"
				font.bold: true
				font.pixelSize: 12
				horizontalAlignment: Text.AlignRight
				Layout.preferredWidth: 28
			}
		}

		Text {
			text: "Hold RMB + WASD/QE to control camera."
			color: Theme.colors.text
			Layout.fillWidth: true
			elide: Text.ElideRight
		}

		Text {
			text: "Flight speed step"
			color: Theme.colors.textBright
			font.bold: true
			Layout.fillWidth: true
		}

		RowLayout {
			Layout.fillWidth: true
			Slider {
				id: speedStepSlider
				Layout.fillWidth: true
				from: 1
				to: 10
				stepSize: 1
				snapMode: Slider.SnapAlways
				value: root.modelFromPy ? root.modelFromPy.speed_step : 5
				onMoved: if (root.modelFromPy) root.modelFromPy.speed_step = Math.round(value)
			}
			Text {
				text: Math.round(speedStepSlider.value).toString()
				color: "white"
				font.bold: true
				font.pixelSize: 12
				horizontalAlignment: Text.AlignRight
				Layout.preferredWidth: 28
			}
		}

		Text {
			text: "Hold RMB and scroll to adjust flight speed."
			color: Theme.colors.text
			wrapMode: Text.WordWrap
			Layout.fillWidth: true
		}

		Text {
			text: "Vertical speed scale"
			color: Theme.colors.textBright
			font.bold: true
			Layout.fillWidth: true
		}

		RowLayout {
			Layout.fillWidth: true
			Slider {
				id: verticalSpeedScaleSlider
				Layout.fillWidth: true
				from: 0.1
				to: 1.0
				stepSize: 0.1
				snapMode: Slider.SnapAlways
				value: root.modelFromPy ? root.modelFromPy.vertical_speed_scale : 0.5
				onMoved: if (root.modelFromPy) root.modelFromPy.vertical_speed_scale = Math.round(value * 10) / 10
			}
			Text {
				text: Number(verticalSpeedScaleSlider.value).toFixed(1)
				color: "white"
				font.bold: true
				font.pixelSize: 12
				horizontalAlignment: Text.AlignRight
				Layout.preferredWidth: 42
			}
		}

		RowLayout {
			Layout.fillWidth: true
			CheckBox {
				id: cameraSpaceCheckBox
				text: ""
				checked: root.model ? root.model.camera_space_movement : false
				onToggled: if (root.model) root.model.camera_space_movement = checked
			}
			Text {
				text: "Camera Space Movement"
				color: Theme.colors.textBright
				font.bold: true
				Layout.fillWidth: true
				verticalAlignment: Text.AlignVCenter
			}
		}
	}
}

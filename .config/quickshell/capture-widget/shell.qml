import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root

    property var colors: ({
        background: "#1e1e2e",
        foreground: "#cdd6f4",
        color0:  "#45475a",
        color1:  "#f38ba8",
        color4:  "#89b4fa",
        color8:  "#585b70"
    })

    FileView {
        id: walFile
        path: Quickshell.env("HOME") + "/.cache/wal/colors.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try {
                const data = JSON.parse(text())
                root.colors = {
                    background: data.special.background,
                    foreground: data.special.foreground,
                    color0: data.colors.color0,
                    color1: data.colors.color1,
                    color4: data.colors.color4,
                    color8: data.colors.color8
                }
            } catch (e) {}
        }
    }

    property bool recording: false

    function checkRecording() {
        checkProc.running = true
    }

    Process {
        id: checkProc
        command: ["test", "-f", "/tmp/gsr-record.pid"]
        onExited: exitCode => { root.recording = (exitCode === 0) }
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: root.checkRecording()
    }

    PanelWindow {
        id: win
        implicitWidth: 420
        implicitHeight: 320
        color: "transparent"
        anchors { bottom: true }
        margins { bottom: 1 }
        exclusiveZone: 0

        Rectangle {
            anchors.fill: parent
            color: root.colors.background
            border.color: root.recording ? root.colors.color1 : root.colors.color8
            border.width: 2

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 10

                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    color: root.colors.color0
                    clip: true

                    ScreencopyView {
                        anchors.fill: parent
                        live: true
                        captureSource: Quickshell.screens[0]
                    }

                    Text {
                        anchors.centerIn: parent
                        visible: !parent.children[0].hasContent
                        text: "no preview available"
                        color: root.colors.color8
                        font.family: "GeistMono Nerd Font"
                        font.pointSize: 9
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 28

                    ColumnLayout {
                        spacing: 4
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: ""
                            font.family: "GeistMono Nerd Font"
                            font.pointSize: 20
                            color: root.colors.color4
                            MouseArea {
                                anchors.fill: parent
                                onClicked: Quickshell.execDetached(["/home/isaak/.local/bin/capture-clipboard.sh"])
                            }
                        }
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: "Screenshot"
                            color: root.colors.foreground
                            font.family: "GeistMono Nerd Font"
                            font.pointSize: 8
                        }
                    }

                    ColumnLayout {
                        spacing: 4
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: root.recording ? "" : ""
                            font.family: "GeistMono Nerd Font"
                            font.pointSize: 20
                            color: root.recording ? root.colors.color1 : root.colors.color4
                            MouseArea {
                                anchors.fill: parent
                                onClicked: Quickshell.execDetached(["/home/isaak/.local/bin/capture-clipboard.sh", "video"])
                            }
                        }
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: root.recording ? "Stop recording" : "Record"
                            color: root.colors.foreground
                            font.family: "GeistMono Nerd Font"
                            font.pointSize: 8
                        }
                    }
                }
            }
        }
    }
}

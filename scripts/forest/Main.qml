import QtQuick

Rectangle {
    id: root
    color: "@bg@"
    property date now: new Date()
    property bool busy: false
    property string errorText: ""
    property int session: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
    Timer { interval: 1000; running: true; repeat: true; onTriggered: root.now = new Date() }
    FontLoader { id: regular; source: "regular.ttf" }
    FontLoader { id: bold; source: "bold.ttf" }
    Image { anchors.fill: parent; source: "wall.jpg"; fillMode: Image.PreserveAspectCrop }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: "#61@base@" }
            GradientStop { position: 1; color: "#ad@base@" }
        }
    }
    component Caption: Text {
        font.family: regular.name
        font.pointSize: 13
        color: "@fg@"
        textFormat: Text.PlainText
    }
    component Action: Rectangle {
        property alias label: title.text
        signal chosen()
        width: title.width + 20
        height: 44
        color: hover.containsMouse || activeFocus ? "@bg@" : "@surface@"
        border.color: "@accent@"
        activeFocusOnTab: true
        Keys.onReturnPressed: chosen()
        Keys.onSpacePressed: chosen()
        Caption { id: title; anchors.centerIn: parent }
        MouseArea { id: hover; anchors.fill: parent; hoverEnabled: true; onClicked: parent.chosen() }
    }
    function submit() {
        if (busy || !account.text || session < 0 || session >= sessions.count) return
        busy = true
        errorText = ""
        reveal.shown = false
        sddm.login(account.text, password.text, session)
        password.clear()
    }
    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false
            root.errorText = "Sign-in failed. Try again."
            password.forceActiveFocus()
        }
    }
    Column {
        anchors.centerIn: parent
        spacing: 6
        enabled: !root.busy
        Caption {
            anchors.horizontalCenter: parent.horizontalCenter
            font.family: bold.name
            font.bold: true
            font.pointSize: 56
            text: Qt.formatTime(root.now, "HH:mm")
        }
        Caption {
            anchors.horizontalCenter: parent.horizontalCenter
            color: "@accent@"
            text: Qt.formatDate(root.now, "dddd, dd MMMM")
        }
        Row {
            spacing: 6
            Caption { text: "Password:"; anchors.verticalCenter: parent.verticalCenter }
            Rectangle {
                width: Math.min(340, root.width - 140)
                height: 46
                color: "@surface@"
                border.color: "@accent@"
                TextInput {
                    id: password
                    anchors.fill: parent
                    anchors.margins: 9
                    anchors.rightMargin: 42
                    verticalAlignment: TextInput.AlignVCenter
                    clip: true
                    font.family: regular.name
                    font.pointSize: 13
                    color: "@fg@"
                    echoMode: reveal.shown ? TextInput.Normal : TextInput.Password
                    focus: true
                    onAccepted: root.submit()
                    Keys.onEscapePressed: { clear(); reveal.shown = false }
                }
                MouseArea {
                    id: reveal
                    property bool shown: false
                    anchors.right: parent.right
                    width: 40
                    height: parent.height
                    onClicked: { shown = !shown; password.forceActiveFocus() }
                    Rectangle {
                        anchors.centerIn: parent
                        width: 18; height: 12; radius: 6
                        color: "transparent"; border.color: "@fg@"
                        Rectangle { anchors.centerIn: parent; width: 6; height: 6; radius: 3; color: reveal.shown ? "@accent@" : "@fg@" }
                    }
                }
            }
        }
        Action {
            anchors.right: parent.right
            label: root.busy ? "Signing in…" : "Unlock"
            onChosen: root.submit()
            Caption { anchors.right: parent.left; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; text: root.errorText }
        }
    }
    Row {
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 16
        spacing: 12
        enabled: !root.busy
        Caption { text: "User"; anchors.verticalCenter: parent.verticalCenter }
        TextInput {
            id: account
            width: 140; height: 44; clip: true
            verticalAlignment: TextInput.AlignVCenter
            text: "@user@"
            font.family: regular.name; font.pointSize: 13; color: "@fg@"
            onAccepted: password.forceActiveFocus()
            onTextChanged: { if (password) password.clear() }
            onActiveFocusChanged: if (activeFocus) selectAll()
        }
        Repeater {
            id: sessions
            model: sessionModel
            delegate: Action {
                label: model.name
                visible: index === root.session
                onChosen: {
                    root.session = (root.session + 1) % sessions.count
                    password.forceActiveFocus()
                }
                Component.onCompleted: if (model.file === "sway.desktop" && sessionModel.lastIndex < 0) root.session = index
            }
        }
    }
}

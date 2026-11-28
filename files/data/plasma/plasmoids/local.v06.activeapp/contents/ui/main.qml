import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    id: root
    preferredRepresentation: fullRepresentation
    Layout.minimumWidth: 190
    Layout.preferredWidth: 190
    Layout.maximumWidth: 190

    TaskManager.TasksModel {
        id: tasks
        groupMode: TaskManager.TasksModel.GroupDisabled
    }

    fullRepresentation: PlasmaComponents.Label {
        leftPadding: 8
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
        font.bold: true
        font.pointSize: 10
        text: tasks.activeTask.valid
            ? (tasks.data(tasks.activeTask, TaskManager.AbstractTasksModel.AppName) || "")
            : ""
    }
}

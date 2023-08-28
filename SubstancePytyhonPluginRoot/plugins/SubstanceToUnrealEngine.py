import os.path
import pathlib
import remote_execution
import importlib
import substance_painter.ui
import substance_painter.export
import substance_painter.project
import substance_painter.textureset
from PySide2 import QtWidgets

plugin_widgets = []

def export_textures():
    if not substance_painter.project.is_open():
        return

    stack = substance_painter.textureset.get_active_stack()
    material = stack.material()

    export_preset = substance_painter.resource.ResourceID(
        context="starter_assets",
        name="PBR Metallic Roughness"
    )

    print("Preset:")
    print(export_preset.url())

    resolution = material.get_resolution()
    Path = substance_painter.project.file_path()
    Path = os.path.dirname(Path) + '/'
    print(Path)
    print(str(stack))
    # Build the Configuration
    config = {
        "exportShaderParams": False,
        "exportPath": Path,
        "exportList": [{"rootPath": str(stack)}],
        "exportPresets": [{"name": "default", "maps": []}],
        "defaultExportPreset": export_preset.url(),
        "exportParameters": [
            {
                "parameters": {"paddingAlgorithm": "infinite"}
            }
        ]
    }

    substance_painter.export.export_project_textures(config)

def SetupUnreal():
    print('hello')

def ping_unreal():
    unrealCmdFilePath = f'{pathlib.Path(__file__).parent.parent.resolve()}\\modules\\UnrealRemoteExecuteFile.py'
    print(unrealCmdFilePath)

    remoteExecution = remote_execution.RemoteExecution()
    remoteExecution.start()
    remoteExecution.open_command_connection(remoteExecution.remote_nodes)
    remoteExecution.run_command(command=unrealCmdFilePath, exec_mode=remote_execution.MODE_EXEC_FILE)
    remoteExecution.stop()


def start_plugin():
    # Create a text widget for a menu
    Action = QtWidgets.QAction("Custom Python Export", triggered=ping_unreal)

    # Add this widget to the existing File menu of the application
    substance_painter.ui.add_action(
        substance_painter.ui.ApplicationMenu.File,
        Action)

    # Store the widget for proper cleanup later when stopping the plugin
    plugin_widgets.append(Action)


def close_plugin():
    # Remove all widgets that have been added to the UI
    for widget in plugin_widgets:
        substance_painter.ui.delete_ui_element(widget)

    plugin_widgets.clear()


if __name__ == "__main__":
    start_plugin()
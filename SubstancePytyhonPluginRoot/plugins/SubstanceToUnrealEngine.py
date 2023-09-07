import os.path
import pathlib
import remote_execution
import shutil

import substance_painter.ui
import substance_painter.export
import substance_painter.project
import substance_painter.textureset

from PySide2 import QtWidgets

# globals:
plugin_widgets = []
unrealCmdFilePath = f'{pathlib.Path(__file__).parent.parent.resolve()}\\modules\\UnrealRemoteExecuteFile.py'


def export_textures():
    if not substance_painter.project.is_open():
        return

    exportPath = substance_painter.project.file_path()  # this is the path of the project file and we need to change it to a directory in the next line
    exportPath = os.path.dirname(exportPath) + '/' + substance_painter.project.name()
    if os.path.exists(exportPath):
        shutil.rmtree(exportPath)

    os.makedirs(exportPath, mode=0o777, exist_ok=True)
    stacks = substance_painter.textureset.all_texture_sets()
    exportList = []

    for stack in stacks:
        exportList.append({"rootPath": str(stack)})

    # material = stack.material()

    exportPreset = substance_painter.resource.ResourceID(
        context='starter_assets',
        name='Unreal Engine 4 (Packed)'
    )

    exportConfig = {
        "exportShaderParams": False,
        "exportPath": exportPath,
        "defaultExportPreset": exportPreset.url(),
        "exportList": exportList,
        "exportParameters":
            [
                {
                    "parameters":
                        {
                            "fileFormat": "tga",
                            "bitDepth": "8",
                            "dithering": True,
                            "paddingAlgorithm": "infinite"
                        }
                }
            ]
    }

    # Display the list of textures that should be exported, according to the
    # configuration:
    exportListNames = substance_painter.export.list_project_textures(exportConfig)
    for k, v in exportListNames.items():
        print(f"Stack {k}")
        for toExport in v:
            print(toExport)

    # Actural export operation
    exportResult = substance_painter.export.export_project_textures(exportConfig)

    if exportResult.status != substance_painter.export.ExportStatus.Success:
        print(exportResult.message)

    return exportPath


def configUnrealCommand(path):
    with open(unrealCmdFilePath, 'r') as unrealCmdFile:
        lines = unrealCmdFile.readlines()

    if len(lines) > 0:
        lines[0] = f'assetPath=\'{path}\'\n'

    with open(unrealCmdFilePath, 'w') as unrealComFile:
        unrealComFile.writelines(lines)


def buildUnrealMaterials():
    remoteExecution = remote_execution.RemoteExecution()
    remoteExecution.start()
    remoteExecution.open_command_connection(remoteExecution.remote_nodes)
    remoteExecution.run_command(command=unrealCmdFilePath, exec_mode=remote_execution.MODE_EXEC_FILE)
    remoteExecution.stop()


def CopyMeshTo(destinationPath):
    meshPath = substance_painter.project.last_imported_mesh_path()
    shutil.copy(meshPath, destinationPath)

def execCmd():
    path = export_textures()
    CopyMeshTo(path)
    configUnrealCommand(path)
    buildUnrealMaterials()


def start_plugin():
    # Create a text widget for a menu
    Action = QtWidgets.QAction("Send To Unreal Engine", triggered=execCmd)

    # Add this widget to the existing File menu of the application
    substance_painter.ui.add_action(substance_painter.ui.ApplicationMenu.File, Action)

    # Store the widget for proper cleanup later when stopping the plugin
    plugin_widgets.append(Action)


def close_plugin():
    # Remove all widgets that have been added to the UI
    for widget in plugin_widgets:
        substance_painter.ui.delete_ui_element(widget)

    plugin_widgets.clear()


if __name__ == "__main__":
    start_plugin()

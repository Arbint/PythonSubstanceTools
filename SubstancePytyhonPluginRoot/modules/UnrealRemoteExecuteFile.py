assetPath='D:/snake/snake'
print(f'loading from substance temp folder: {assetPath}')

import unreal
import os

def ImportAssetsInPath(path:str):
    tasks = []
    destinationPath = '/Game/' + assetPath.split('/')[-1] + '/'

    #set up fbx import
    fbxImportOptions = unreal.FbxImportUI()
    fbxImportOptions.import_mesh = True
    fbxImportOptions.import_as_skeletal = False
    fbxImportOptions.static_mesh_import_data.combine_meshes = True
    fbxImportOptions.import_materials = False

    for item in os.listdir(path):
        itemPath = path + '/' + item
        task = unreal.AssetImportTask()
        task.automated = True
        task.filename = itemPath
        task.destination_path = destinationPath
        task.destination_name = item.split('.')[0]
        task.save = True
        task.replace_existing = True
        task.options = fbxImportOptions

        tasks.append(task)

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    unreal.EditorAssetLibrary.delete_directory(destinationPath+'/Materials')

    return tasks


def saveDirector(directory):
    unreal.EditorAssetLibrary.save_directory(directory, only_if_is_dirty=True, recursive=True)


def getPackageFromPath(path):
    return unreal.load_package(path)


def getAllDirtyPackages():
    packages = unreal.Array(unreal.Package)
    for x in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages():
        packages.append(x)

    for x in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        packages.append(x)

    return packages

def saveAllDirtyPackages(show_dialog=False):
    if show_dialog:
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages_with_dialog(save_content_packages=True, save_map_packages=True)
    else:
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(save_map_packages=True, save_content_package=True)


def savePackages(packages=[], show_dialog=False):
    if show_dialog:
        unreal.EditorLoadingAndSavingUtils.save_packages_with_dialog(packages, only_dirty=False)
    else:
        unreal.EditorLoadingAndSavingUtils.save_packages(packages, only_dirty=False)


def getSelectedAssets():
    return unreal.EditorUtilityLibrary.get_selected_assets()


def createSubstanceBaseMaterial():
    # get the asset tool instance
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

    # Define the material paramater
    material_name = "M_SubstanceMaster"
    package_path = "/Game/Substance/"
    material_path = f"{package_path}/{material_name}"

    if unreal.EditorAssetLibrary.does_asset_exist(material_path):
        return unreal.EditorAssetLibrary.load_asset(material_path)

    # create a new material
    new_material = asset_tools.create_asset(asset_name=material_name, package_path=package_path, asset_class=unreal.Material, factory=unreal.MaterialFactoryNew())

    # create the base color param
    base_color_param = unreal.MaterialEditingLibrary.create_material_expression(new_material, unreal.MaterialExpressionTextureSampleParameter2D, -800, 0)
    base_color_param.set_editor_property('parameter_name', "BaseColor")

    unreal.MaterialEditingLibrary.connect_material_property(base_color_param, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    # create the normal param
    normal_param = unreal.MaterialEditingLibrary.create_material_expression(new_material, unreal.MaterialExpressionTextureSampleParameter2D, -800, 400)
    normal_param.set_editor_property('parameter_name', "Normal")

    # need to assign the default normal map to get it set to normal sampler correctly TODO: maybe make it load the selected normal map.
    defaultNrm = unreal.EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultNormal")
    normal_param.set_editor_property('texture', defaultNrm)

    unreal.MaterialEditingLibrary.connect_material_property(normal_param, "RGB", unreal.MaterialProperty.MP_NORMAL)

    # create the AO Roughness Metalic param
    ORM_param = unreal.MaterialEditingLibrary.create_material_expression(new_material, unreal.MaterialExpressionTextureSampleParameter2D, -800, 800)
    ORM_param.set_editor_property('parameter_name', "OcculutionRoughnessMetalic")

    unreal.MaterialEditingLibrary.connect_material_property(ORM_param, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    unreal.MaterialEditingLibrary.connect_material_property(ORM_param, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    unreal.MaterialEditingLibrary.connect_material_property(ORM_param, "B", unreal.MaterialProperty.MP_METALLIC)

    unreal.EditorAssetLibrary.save_asset(new_material.get_path_name())
    return new_material



def createSubstanceMaterialForSelection():
    selection = getSelectedAssets()
    mesh = selection[0]
    name = 'MInst_' + mesh.get_name()
    textures = selection[1:]
    path = mesh.get_package().get_outermost().get_outermost().get_path_name()
    mat = createSubstanceMaterial(textures, name, path)

    materialName = findMaterialSlotNameFromSubstanceTexture(textures[0])
    index = findMaterialSlotIndex(materialName, mesh)

    mesh.set_material(index, mat)


def findMaterialSlotNameFromSubstanceTexture(texture):
    return texture.get_name().split('_')[-2]


def findMaterialSlotIndex(name, mesh):
    materials = mesh.static_materials
    for i in range(len(materials)):
        staticMat = materials[i]
        if staticMat.material_slot_name == name:
            return i

    return 0


def createSubstanceMaterial(textures, name, path):
    baseMaterial = createSubstanceBaseMaterial()
    if not baseMaterial:
        unreal.log_error("Can't create base material for substance painter")

    assetName = 'MInst_' + name
    assetPath = path + '/' + assetName

    materialInst = None
    if unreal.EditorAssetLibrary.does_asset_exist(assetPath): # if material exists already, no need to make a new one.
        materialInst = unreal.EditorAssetLibrary.load_asset(assetPath)
    else:
        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
        materialInst = asset_tools.create_asset(asset_name=assetName, package_path=path, asset_class=unreal.MaterialInstanceConstant, factory=unreal.MaterialInstanceConstantFactoryNew())

    materialInst.set_editor_property('parent', baseMaterial)

    baseColorTextureParam = unreal.TextureParameterValue(unreal.MaterialParameterInfo(name="BaseColor"), parameter_value=textures[0])
    normalTextureParam = unreal.TextureParameterValue(unreal.MaterialParameterInfo(name="Normal"), parameter_value=textures[1])
    ORMTextureParam = unreal.TextureParameterValue(unreal.MaterialParameterInfo(name="OcculutionRoughnessMetalic"), parameter_value=textures[2])

    materialInst.set_editor_property('texture_parameter_values', [baseColorTextureParam, normalTextureParam, ORMTextureParam])

    return materialInst

def GetTexturesAndMeshesFromImportTask(tasks):
    textures = []
    meshes = []
    for task in tasks:
        importedObj = task.get_objects()[0]  # TODO: we only import one in a task, The only situation may have multiple ones is un-combined fbx meshes
        if type(importedObj) is unreal.StaticMesh:
            meshes.append(importedObj)
        if type(importedObj) is unreal.Texture2D:
            textures.append(importedObj)

    return textures, meshes

def GenerateMaterialSetForMesh(mesh, textures, log=False):
    materailSets = {}
    materials = mesh.static_materials
    for mat in materials:
        matSlotName = mat.material_slot_name
        matSlotName = unreal.StringLibrary.conv_name_to_string(matSlotName)
        setTextures = []

        for texture in textures:
            textureName = texture.get_name()
            if matSlotName in textureName:
                setTextures.append(texture)

        materailSets[matSlotName] = setTextures

    #create folders and move texture to the new folder.
    meshPath = unreal.Paths.get_path(mesh.get_path_name())
    for setName, setTextureArr in materailSets.items():
        textureSetPath = meshPath + '/Materials/' + setName
        unreal.EditorAssetLibrary.make_directory(textureSetPath)
        for texture in setTextureArr:
            texturePath = texture.get_path_name()
            unreal.EditorAssetLibrary.rename_asset(texturePath, textureSetPath + '/' + texture.get_name())

    if log:
        for setName, setTextureArr in materailSets.items():
            print(f'find material slot {setName}')
            for setTexture in setTextureArr:
                print(f'\t{setTexture.get_name()}')
            print('-----------------------------')

    return materailSets

def CreateMaterialsForMesh(mesh:unreal.StaticMesh, textureSetDictionary:dict):
    for slotName, textures in textureSetDictionary.items():
        path = unreal.Paths.get_path(textures[0].get_path_name())
        mat = createSubstanceMaterial(textures, slotName, path)
        index = findMaterialSlotIndex(slotName, mesh)

        mesh.set_material(index, mat)



def ExecuteTask():
    importTasks = ImportAssetsInPath(assetPath)
    textures, meshes = GetTexturesAndMeshesFromImportTask(importTasks)
    mesh = meshes[0] # TODO: only one mesh supported at the moment

    materailSets = GenerateMaterialSetForMesh(mesh, textures, True)
    CreateMaterialsForMesh(mesh, materailSets)

    unreal.EditorAssetLibrary.save_directory(unreal.Paths.get_path(mesh.get_path_name()), only_if_is_dirty=True, recursive=True)

ExecuteTask()

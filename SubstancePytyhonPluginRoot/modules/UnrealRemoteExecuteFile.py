assetPath='D:/Project_In_Progress/Tuts/Stylized_TIffa/Tiffa/sourceimages/SP/Texturing'
print(f'loading from substance temp folder: {assetPath}')

import unreal
import os

class UEMaterialDefination:
    def __init__(self, mesh: unreal.StaticMesh, slotIndex: int, slotName: str, textureSet: list[unreal.Texture2D]):
        self.mesh = mesh
        self.slotIndex = slotIndex
        self.textureSet = textureSet
        self.slotName = slotName
class SubstanceToUnreal:
    def __init__(self):
        self.destinationPath = str()
        self.materialPath = str()

    def BuildFromSelection(self):
        pass

    def BuildFromAssetPath(self, path):
        self.ConfigurePath('/game/' + path.split('/')[-1] + '/')
        mesh, textures = self.ImportAssetInSrcPath(path)

        #clean up previous materials before moving on.
        unreal.EditorAssetLibrary.delete_directory(self.materialPath)

        self.Build(mesh, textures)

    def ConfigurePath(self, rootPath):
        self.destinationPath = rootPath
        self.materialPath = rootPath + '/Material/'

    def Build(self, mesh: unreal.StaticMesh, textures: list[unreal.Texture2D]):
        for matIndex, mat in enumerate(mesh.static_materials):
            materialSlotNameStr = unreal.StringLibrary.conv_name_to_string(mat.material_slot_name)

            #find textures for the material slot.
            matTextures = []
            for texture in textures:
                if materialSlotNameStr in texture.get_name():
                    matTextures.append(texture)

            self.ConfigureMaterial(UEMaterialDefination(mesh, matIndex, materialSlotNameStr, matTextures))

        unreal.EditorAssetLibrary.save_directory(self.destinationPath)

    def ImportAssetInSrcPath(self, srcPath: str) -> [unreal.StaticMesh, list[unreal.Texture2D]]:
        fbxImportOption = self.GenerateFBXImportOption()
        importedMesh = None
        importedTextures = []
        for item in os.listdir(srcPath):
            itemPath = srcPath + '/' + item
            task = unreal.AssetImportTask()
            task.automated = True
            task.filename = itemPath
            task.destination_path = self.destinationPath
            task.destination_name = item.split('.')[0]
            task.save = True
            task.replace_existing = True
            task.options = fbxImportOption
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            objects = task.get_objects()

            print(f'importing {item}')
            if '.fbx' in item:
                importedMesh = objects[0]
            else:
                importedTextures.append(objects[0])

        return importedMesh, importedTextures

    @staticmethod
    def GenerateFBXImportOption() -> unreal.FbxImportUI:
        fbxImportOptions = unreal.FbxImportUI()
        fbxImportOptions.import_mesh = True
        fbxImportOptions.import_as_skeletal = False
        fbxImportOptions.static_mesh_import_data.combine_meshes = True
        fbxImportOptions.import_materials = False
        return fbxImportOptions

    @staticmethod
    def CreateSubstanceBaseMaterial() -> unreal.Material:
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

    def ConfigureMaterial(self, materialDef: UEMaterialDefination):
        baseMaterial = self.CreateSubstanceBaseMaterial()
        assetName = 'MInst_' + materialDef.slotName
        path = self.materialPath + materialDef.slotName

        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
        materialInst = asset_tools.create_asset(asset_name=assetName, package_path=path, asset_class=unreal.MaterialInstanceConstant, factory=unreal.MaterialInstanceConstantFactoryNew())

        materialInst.set_editor_property('parent', baseMaterial)

        baseColorTextureParam = unreal.TextureParameterValue(unreal.MaterialParameterInfo(name="BaseColor"), parameter_value=materialDef.textureSet[0])
        normalTextureParam = unreal.TextureParameterValue(unreal.MaterialParameterInfo(name="Normal"), parameter_value=materialDef.textureSet[1])
        ORMTextureParam = unreal.TextureParameterValue(unreal.MaterialParameterInfo(name="OcculutionRoughnessMetalic"), parameter_value=materialDef.textureSet[2])

        materialInst.set_editor_property('texture_parameter_values', [baseColorTextureParam, normalTextureParam, ORMTextureParam])
        materialDef.mesh.set_material(materialDef.slotIndex, materialInst)

        #move textures to the material folder
        for texture in materialDef.textureSet:
            texturePath = texture.get_path_name()
            unreal.EditorAssetLibrary.rename_asset(texturePath.split('.')[0], path + '/' + texture.get_name())

substanceToUnreal = SubstanceToUnreal()
substanceToUnreal.BuildFromAssetPath(assetPath)
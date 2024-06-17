assetPath='E:/Dev/modeling/texturing/platform_texturing'
print(f'loading from substance temp folder: {assetPath}')

import unreal
import os

class UEMaterialDefination:
    def __init__(self, mesh: unreal.StaticMesh, slotIndex: int, slotName: str, textureMap):
        self.mesh = mesh
        self.slotIndex = slotIndex
        self.textureMap = textureMap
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

        print(f"======= found {mesh}, and textures: {textures}")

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
            matTextures = {}
            for texture in textures:
                if not materialSlotNameStr in texture.get_name():
                    continue
                
                if SubstanceToUnreal.GetBaseColorMapParamName() in texture.get_name():
                    matTextures[substanceToUnreal.GetBaseColorMapParamName()] = texture

                if SubstanceToUnreal.GetNormalMapParamName() in texture.get_name():
                    matTextures[substanceToUnreal.GetNormalMapParamName()] = texture

                if SubstanceToUnreal.GetORMMapParamName() in texture.get_name():
                    matTextures[substanceToUnreal.GetORMMapParamName()] = texture

                if SubstanceToUnreal.GetEmssiveMapParamName() in texture.get_name():
                    matTextures[substanceToUnreal.GetEmssiveMapParamName()] = texture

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
        base_color_param.set_editor_property('parameter_name', SubstanceToUnreal.GetBaseColorMapParamName())

        unreal.MaterialEditingLibrary.connect_material_property(base_color_param, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

        # create the normal param
        normal_param = unreal.MaterialEditingLibrary.create_material_expression(new_material, unreal.MaterialExpressionTextureSampleParameter2D, -800, 400)
        normal_param.set_editor_property('parameter_name', SubstanceToUnreal.GetNormalMapParamName())

        # need to assign the default normal map to get it set to normal sampler correctly TODO: maybe make it load the selected normal map.
        defaultNrm = unreal.EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultNormal")
        normal_param.set_editor_property('texture', defaultNrm)

        unreal.MaterialEditingLibrary.connect_material_property(normal_param, "RGB", unreal.MaterialProperty.MP_NORMAL)

        # create the AO Roughness Metalic param
        ORM_param = unreal.MaterialEditingLibrary.create_material_expression(new_material, unreal.MaterialExpressionTextureSampleParameter2D, -800, 800)
        ORM_param.set_editor_property('parameter_name', SubstanceToUnreal.GetORMMapParamName())

        unreal.MaterialEditingLibrary.connect_material_property(ORM_param, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
        unreal.MaterialEditingLibrary.connect_material_property(ORM_param, "G", unreal.MaterialProperty.MP_ROUGHNESS)
        unreal.MaterialEditingLibrary.connect_material_property(ORM_param, "B", unreal.MaterialProperty.MP_METALLIC)

        # create the emissive param
        Emissive_param = unreal.MaterialEditingLibrary.create_material_expression(new_material, unreal.MaterialExpressionTextureSampleParameter2D, -800, 1200)
        Emissive_param.set_editor_property('parameter_name', SubstanceToUnreal.GetEmssiveMapParamName())

        # create the emssive mult param
        Emissive_Mult_param = unreal.MaterialEditingLibrary.create_material_expression(new_material, unreal.MaterialExpressionScalarParameter, -800, 1400)
        Emissive_Mult_param.set_editor_property('default_value', 0)
        Emissive_Mult_param.set_editor_property('parameter_name', "Emissive_mult")

        # create the mult node
        Emssive_Mult_Node = unreal.MaterialEditingLibrary.create_material_expression(new_material, unreal.MaterialExpressionMultiply, -500, 1300)
        
        # connect the emssive texture and the mult param to the mult node
        unreal.MaterialEditingLibrary.connect_material_expressions(Emissive_param, "RGB", Emssive_Mult_Node, "A")
        unreal.MaterialEditingLibrary.connect_material_expressions(Emissive_Mult_param, "", Emssive_Mult_Node, "B")

        # conenct the mult node to the emissivle color
        unreal.MaterialEditingLibrary.connect_material_property(Emssive_Mult_Node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

        unreal.EditorAssetLibrary.save_asset(new_material.get_path_name())
        return new_material

    def ConfigureMaterial(self, materialDef: UEMaterialDefination):
        baseMaterial = self.CreateSubstanceBaseMaterial()
        assetName = 'MInst_' + materialDef.slotName
        path = self.materialPath + materialDef.slotName

        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
        materialInst = asset_tools.create_asset(asset_name=assetName, package_path=path, asset_class=unreal.MaterialInstanceConstant, factory=unreal.MaterialInstanceConstantFactoryNew())

        materialInst.set_editor_property('parent', baseMaterial)

        editorProperties = []
        SubstanceToUnreal.CollectMapParamValue(substanceToUnreal.GetBaseColorMapParamName(), materialDef.textureMap, editorProperties)
        SubstanceToUnreal.CollectMapParamValue(SubstanceToUnreal.GetNormalMapParamName(), materialDef.textureMap, editorProperties)
        substanceToUnreal.CollectMapParamValue(SubstanceToUnreal.GetORMMapParamName(), materialDef.textureMap, editorProperties) 
        substanceToUnreal.CollectMapParamValue(SubstanceToUnreal.GetEmssiveMapParamName(), materialDef.textureMap, editorProperties) 

        materialInst.set_editor_property('texture_parameter_values', editorProperties)
        materialDef.mesh.set_material(materialDef.slotIndex, materialInst)

        #move textures to the material folder
        for _, texture in materialDef.textureMap.items():
            texturePath = texture.get_path_name()
            unreal.EditorAssetLibrary.rename_asset(texturePath.split('.')[0], path + '/' + texture.get_name())

    @staticmethod
    def CollectMapParamValue(paramName, textureMap, editorProperties):
        if paramName in textureMap:
            TextureParam = unreal.TextureParameterValue(unreal.MaterialParameterInfo(name=paramName), parameter_value=textureMap[paramName])
            editorProperties.append(TextureParam)

    @staticmethod
    def GetBaseColorMapParamName():
        return "BaseColor"

    @staticmethod
    def GetNormalMapParamName():
        return "Normal"

    @staticmethod
    def GetORMMapParamName():
        return "OcclusionRoughnessMetallic"

    @staticmethod
    def GetEmssiveMapParamName():
        return "Emissive" 

    @staticmethod
    def GetEmissiveMultParamName():
        return "EmissiveIntensity"

substanceToUnreal = SubstanceToUnreal()
substanceToUnreal.BuildFromAssetPath(assetPath)
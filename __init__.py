bl_info = {
    "name": "Physical Weather FX Pro",
    "author": "Lazy3D",
    "version": (1, 0, 0),
    "blender": (4, 3, 0),
    "location": "View3D > Sidebar > Physical Weather FX",
    "description": "Create realistic weather effects, such as rain, snow, fog, and more, with ease. Customize atmospheric conditions and integrate them into your scenes with just a few clicks.",
    "category": "Object",
    "doc_url": "https://blendermarket.com/products/physical-weather-master/docs",
    
    
}

import bpy
import bpy.utils.previews
import os
import math
import subprocess
import mathutils


from bpy.app.translations import contexts as i18n_contexts
from math import pi, radians, degrees
from bpy.props import FloatProperty, PointerProperty, EnumProperty, BoolProperty
from bpy.types import PropertyGroup, Panel, Operator


# Переменная версии
f_version = "1.0"
# Переменная для проверки, запущен ли таймер
last_temperature = None
last_precipitation = None
last_wetness = None
last_snow = None
last_mist = None
optimized = False
custom_icons = None
wfx_domainer = []
ground_obj_weather_fx = []
object_obj_weather_fx = []
weather_fx_problems = []

ui_scale_wfx=1.4

# Collection for previews
weather_presets_collection = {}
weather_cold_collection = {}
weather_warm_collection = {}

def generate_weather_warm_previews(self, context):
    directory = os.path.join(os.path.dirname(__file__), "weather_presets", 'warm')
    pcoll = weather_warm_collection["main"]
    if directory == pcoll.images_location:
        return pcoll.weather_warm_previews
    # Generate the thumbnails
    enum_items = []
    for i, image in enumerate(sorted(os.listdir(directory))):
        if image.endswith(".png"):
            icon = pcoll.get(image)
            if not icon:
                filepath = os.path.join(directory, image)
                thumb = pcoll.load(image, filepath, 'IMAGE')
            else:
                thumb = pcoll[image]
            enum_items.append((image[:-4], image[:-4], "", thumb.icon_id, i))
    pcoll.weather_warm_previews = enum_items
    pcoll.images_location = directory
    bpy.context.window_manager['weather_warm_previews'] = 0
    return enum_items

class weather_warmSettings(bpy.types.PropertyGroup):
    category: bpy.props.EnumProperty(
        name="Category",
        items=[
            ("weather_warm", "weather_warm", "weather_warm Assets", '', 0)
        ],
        update=lambda self, context: generate_weather_warm_previews(context)
    )
def generate_weather_cold_previews(self, context):
    directory = os.path.join(os.path.dirname(__file__), "weather_presets", 'cold')
    pcoll = weather_cold_collection["main"]
    if directory == pcoll.images_location:
        return pcoll.weather_cold_previews
    # Generate the thumbnails
    enum_items = []
    for i, image in enumerate(sorted(os.listdir(directory))):
        if image.endswith(".png"):
            icon = pcoll.get(image)
            if not icon:
                filepath = os.path.join(directory, image)
                thumb = pcoll.load(image, filepath, 'IMAGE')
            else:
                thumb = pcoll[image]
            enum_items.append((image[:-4], image[:-4], "", thumb.icon_id, i))
    pcoll.weather_cold_previews = enum_items
    pcoll.images_location = directory
    bpy.context.window_manager['weather_cold_previews'] = 0
    return enum_items

class weather_coldSettings(bpy.types.PropertyGroup):
    category: bpy.props.EnumProperty(
        name="Category",
        items=[
            ("weather_cold", "weather_cold", "weather_cold Assets", '', 0)
        ],
        update=lambda self, context: generate_weather_cold_previews(context)
    )

def generate_weather_presets_previews(self, context):
    directory = os.path.join(os.path.dirname(__file__), "weather_presets")
    pcoll = weather_presets_collection["main"]
    if directory == pcoll.images_location:
        return pcoll.weather_presets_previews
    # Generate the thumbnails
    enum_items = []
    for i, image in enumerate(sorted(os.listdir(directory))):
        if image.endswith(".png"):
            icon = pcoll.get(image)
            if not icon:
                filepath = os.path.join(directory, image)
                thumb = pcoll.load(image, filepath, 'IMAGE')
               
            else:
                thumb = pcoll[image]
            enum_items.append((image[:-4], image[:-4], "", thumb.icon_id, i))
    pcoll.weather_presets_previews = enum_items
    pcoll.images_location = directory
    bpy.context.window_manager['weather_presets_previews'] = 0
    return enum_items

class weather_presetsSettings(bpy.types.PropertyGroup):
    category: bpy.props.EnumProperty(
        name="Category",
        items=[
            ("weather_presets", "weather_presets", "weather_presets Assets", '', 0)
        ],
        update=lambda self, context: generate_weather_presets_previews(context)
    )
    
# Основная панель аддона
def get_rain_object():
    for obj in bpy.data.objects:
        if "Rain+ _weather_fx" in obj.name:
            return obj
    return None

def get_rain_modifier(obj):
    if obj:
        for mod in obj.modifiers:
            if "Rain+" in mod.name and mod.type == 'NODES':
                return mod
    return None
def get_rain_socket_2(modifier):
    if modifier and "Socket_2" in modifier.keys():
        return modifier["Socket_2"]
    return None
col_1: bpy.types.Collection = None
col_2: bpy.types.Collection = None
class PHYSICAL_WEATHER_PT_StartUp_Panel(bpy.types.Panel):
    bl_label = f"Scene Setup {f_version}"
    bl_idname = "PHYSICAL_WEATHER_PT_starup_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "🌦️Physical Weather FX"
    bl_order = 1 

    def draw(self, context):
        layout=self.layout
        # Проверяем, есть ли плоскость, созданная для домена
        scene = context.scene
        row=layout.row()
        row.alignment = 'CENTER'
        row.label(text = 'Physical Weather FX')
        row.prop(context.scene, "show_help", text="", icon = 'QUESTION')
        
       # Проверяем наличие коллекции Physical Weather FX Collection
        physical_fx_collection = next(
            (col for col in bpy.data.collections if "Physical Weather FX Collection" in col.name),
            None
        )

        if not physical_fx_collection:

            col = layout.column()
            col.scale_y = 1.7
            col_box = col.box()
            col_box.label(text='Scene Domain Objects', icon='MOD_WIREFRAME')
            col_box_row = col_box.row(align=True)
            col_box_row.operator("object.save_selection", text="Save Selected Objects")
            col_box_row.operator("object.remove_from_wfx_domainer", text="", icon ='TRASH')
            #col_box_row.operator("object.show_wfx_domainer_list", text="", icon='PRESET')

            if scene.show_help:
                col_box.label(text="📝Help text: Assign the scene domain where weather FX will be applied.")
                col_box.label(text="📝This option will determine the scale for the rain area, fog area, etc.")

            col_box = col.box()
            col_box.label(text='Colliders For Rain/Snow', icon='MOD_PHYSICS')
            col_box.prop(scene, "col_2", text="", icon='COLLECTION_COLOR_08')
            if scene.show_help:
                col_box.label(text="📝Help text: This Collection will be used as collider for rain/snow")

            col_box = col.box()
            col_box.label(text='Weather FX Sky System', icon='WORLD')
            col_box.prop(scene.weather_fx_settings, "use_weather_fx_sky_system", text="Use Weather FX Sky System", icon='WORLD')

            col_box = col.box()
            col_box.operator("object.execute_pipeline", text="❗ Create Weather FX Master ❗", icon='IMPORT')
        else:
            # Отображаем кнопку Clear All, если коллекция существует
            col= layout.column()
            col.scale_y = ui_scale_wfx
            col.operator("object.clear_all_weather_fx", text="❗ Delete Weather FX ❗", icon='TRASH')

        col_box = col.box()
        col_box.label(text='Weather FX Material', icon='MATERIAL')
        col_box_sub = col_box.box()
        col_box_sub.label(text='Ground Materials', icon='FILE_VOLUME')
        col_box_sub_row = col_box_sub.row(align=True)
        col_box_sub_row.operator("weather_fx.save_selected_as_ground", text="Assign Selected")
        col_box_sub_row.operator("weather_fx.remove_from_ground", text="", icon = 'TRASH')
        col_box_sub_row.operator("weather_fx.highlight_ground", text="Show")
       # col_box_sub_row = col_box_sub.row(align=True)
        #col_box_sub_row.prop(scene, "fx_mode", expand=True)  # Procedural / FPS+
        col_box_sub = col_box.box()
        col_box_sub.label(text='Objects Materials', icon='MESH_MONKEY')
        col_box_sub_row = col_box_sub.row(align=True)
        col_box_sub_row.operator("weather_fx.save_selected_as_objects", text="Assign Selected")
        col_box_sub_row.operator("weather_fx.remove_from_objects", text="", icon = 'TRASH')
        col_box_sub_row.operator("weather_fx.highlight_objects", text="Show")
        col_box.operator("object.run_weather_fx_pipeline", text="❗ Set Materials ❗", icon='MATSHADERBALL')
        
        col_box = col.box()
        col_box.operator("object.restore_all_weather_fx", text="Remove Materials", icon = 'TRASH')


class PHYSICAL_WEATHER_PT_PresetsPanel(bpy.types.Panel):
    bl_label = f"Weather FX Presets {f_version}"
    bl_idname = "PHYSICAL_WEATHER_PT_presets_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "🌦️Physical Weather FX"
    bl_order = 2
  #  @classmethod
#    def poll(cls, context):
 #       # Проверяем наличие хотя бы одного объекта, содержащего 'weather_fx' в имени
  #      return any("weather_fx" in obj.name for obj in bpy.context.scene.objects)
    def draw(self, context):
        layout=self.layout
        weather_fx_exists = any("weather_fx" in obj.name.lower() for obj in bpy.context.scene.objects)
        if weather_fx_exists:
            row=layout.row()
            row.alignment = 'CENTER'
            row.label(text = '☁︎Weather Master')
            wm=context.window_manager
            # **Кнопки Warm и Cold**
            row = layout.row(align=True)
            row.prop(wm, "weather_preset_filter", text = 'Categories', expand=False)  # Создает переключаемые кнопки
            col = layout.column()
            col.scale_y=ui_scale_wfx
            # **Переключение между Warm и Cold пресетами**
            if wm.weather_preset_filter == "ALL":
                col.template_icon_view(wm, "weather_presets_previews", show_labels=True, scale=7)
            elif wm.weather_preset_filter == "WARM":
                col.template_icon_view(wm, "weather_warm_previews", show_labels=True, scale=7)
            elif wm.weather_preset_filter == "COLD":
                col.template_icon_view(wm, "weather_cold_previews", show_labels=True, scale=7)
            
            '''
            col.template_icon_view(wm, "weather_presets_previews", show_labels=True, scale=4)
            col.template_icon_view(wm, "weather_cold_previews", show_labels=True, scale=4)
            '''
            col.operator("weather_presets.add", text = 'Set This Weather!')
            
            # Заголовок и тело панели для сворачиваемых элементов
            panel_header, panel_body = col.panel("weather_info_panel", default_closed=True)
            panel_header.label(text="Weather Info", icon='INFO')
            if panel_header and panel_body:
                # Содержимое панели
                panel_body.label(text='The overall appearance of the weather')
                panel_body.label(text='may differ from the photo.')
                panel_body.label(text='Elements such as rain, snow, fog density,')
                panel_body.label(text='and horizon mist directly depend on the scene size.')
                panel_body.label(text='Therefore, adjust these values after applying the preset.')
            

                
                # Заголовок панели
        else:
            row=layout.row()
            row.alignment = 'CENTER'
            row.label(text = '☁︎Create Weather FX')
            row=layout.row()
            row.alignment = 'CENTER'
            row.label(text = 'From Setup Panel')
        

class PHYSICAL_WEATHER_PT_MainPanel(bpy.types.Panel):
    bl_label = f"Physical Weather FX {f_version}"
    bl_idname = "PHYSICAL_WEATHER_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "🌦️Physical Weather FX"
    bl_order = 3
  #  @classmethod
  #  def poll(cls, context):
        # Проверяем наличие хотя бы одного объекта, содержащего 'weather_fx' в имени
  #      return any("weather_fx" in obj.name for obj in bpy.context.scene.objects)
    def draw(self, context):
        weather_fx_exists = any("weather_fx" in obj.name.lower() for obj in bpy.context.scene.objects)
        layout=self.layout
        # CONDITIONS AND PROPERTIES FOR PANEL
        obj = context.active_object
        rain_obj = get_rain_object()
        rain_mod = get_rain_modifier(rain_obj)
        #if obj and obj.type == 'MESH':
        if context.scene.temperature_unit == 'CELSIUS':
            is_freezing = context.scene.temperature < 0
        elif context.scene.temperature_unit == 'FAHRENHEIT':
            is_freezing = context.scene.temperature < 32
        else:
            is_freezing = False  # Подстраховка, если будут добавлены новые единицы измерения
        is_enabled = False
        for obj in context.scene.objects:
            if "_weather_fx" in obj.name:
                for modifier in obj.modifiers:
                    if modifier.type == 'NODES' and modifier.node_group:
                        for node in modifier.node_group.nodes:
                            if node.label == "delete_on_hit_snow_fx" and node.type == 'VALUE':
                                if node.outputs[0].default_value == 1.0:
                                    is_enabled = True
                                    break
                    if is_enabled:
                        break
            if is_enabled:
                break
            

    
        if weather_fx_exists:
            # UI PANEL    
            ### START OF TEMPERATURE
            row = layout.row(align=True)  # Создаем строку с выравниванием
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            row.label(text="🌡TEMPERATURE")  # Добавляем метку
            box=layout.box()
            col=box.column()
            col.scale_y=ui_scale_wfx
            col.prop(context.scene, "temperature_unit", text="Unit")
            col.prop(context.scene, "temperature", text="Temperature")
            # Кнопка для включения/выключения temperature switch
            col_box=col.box()
            col_box.label(text='Edit Rainy/Snowy Shaders', icon = 'MATERIAL')
            #col_box.operator("object.unlock_temperature_nodes_switch", text="Manual Shader Switch [+FPS]", icon="NODE_MATERIAL")
            # Получаем текущее состояние переключателя
            

            button_text = "Enable Shader Switch" if not context.scene.get("temperature_nodes_unlocked", False) else "Disable Shader Switch"
            button_icon = "UNLOCKED" if context.scene.get("temperature_nodes_unlocked", False) else "LOCKED"
            col_box.operator("object.unlock_temperature_nodes_switch", text=button_text, icon=button_icon)
            # Отображаем кнопки "Cold" и "Warm" только если temperature_switch отключен
            if context.scene.get("temperature_nodes_unlocked", False):
                col_box_row = col_box.row()
                col_box_row.operator("object.set_temperature_cold", text="Is Cold")
                col_box_row.operator("object.set_temperature_warm", text="Is Warm")
            
            ### END OF TEMPERATURE
            
            ### START OF WETNESS
            row = layout.row(align=True)  # Создаем строку с выравниванием
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            if is_freezing:
                row.label(text="FREEZED PUDDLES AND SNOW")
            else:
                row.label(text="🕳PUDDLES") 
            box=layout.box()
            row = box.row(align=True)
            row.scale_y=ui_scale_wfx
        
            # Настройка ширины для каждого элемента
            row.scale_x = 0.85  # 3/4 для первого элемента
            if is_freezing:
                row.prop(context.scene, "wetness", text="Iciness")
            else:       
                row.prop(context.scene, "wetness", text="Wetness")
            row.scale_x = 0.25  # 1/4 для второго элемента
            row.prop(context.scene, "seed_wetness", text="")
            row.scale_x = 1    
            if not context.scene.unlock_domain_scale:    
                row.prop(context.scene, "unlock_domain_scale", text="", icon = 'LOCKED')
            if context.scene.unlock_domain_scale:    
                row.prop(context.scene, "unlock_domain_scale", text="", icon = 'DECORATE_UNLOCKED')
            
            if context.scene.unlock_domain_scale:
                row = box.row(align=True)
                row.scale_y=ui_scale_wfx/1.3
                
                row.scale_x = 0.65
                if is_freezing:
                #    row.prop(context.scene, "wetness_intensity", text="Snowy Intensity")
                    row.label(text="")
                else:
                    row.prop(context.scene, "wetness_intensity", text="Wetness Intensity")
                row = box.row(align=True)
                row.scale_y=ui_scale_wfx/1.3
                
                row.scale_x = 0.65
                row.prop(context.scene, "master_scale_shader", text="Master Scale")
                row.prop(context.scene, "bump_master_wfx", text="Master Bump")
              
            if is_freezing:
                row = box.row(align=True)
                row.scale_y=ui_scale_wfx
                row.prop(context.scene, "snow", text="Snow")
                
            ### END OF WETNESS
            rain_obj = None
            for obj in bpy.context.scene.objects:
                if "Rain+ _weather_fx" in obj.name:
                    rain_obj = obj
                    break
            if rain_obj:
                # Определяем иконку для видимости в вьюпорте
                viewport_icon = 'HIDE_ON' if rain_obj.hide_viewport else 'HIDE_OFF'
                # Определяем иконку для видимости в рендере
                render_icon = 'RESTRICT_RENDER_ON' if rain_obj.hide_render else 'RESTRICT_RENDER_OFF'
            
            ### START OF PRECIPATION
            row = layout.row(align=True)  # Создаем строку с выравниванием
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            if is_freezing:
                row.label(text="❆SNOW")
                row.operator("object.hide_rain_viewport", text="", icon=viewport_icon)
                row.operator("object.hide_rain_render", text="", icon=render_icon)
            else:
                row.label(text="☂︎RAIN") 
                row.operator("object.hide_rain_viewport", text="", icon=viewport_icon)
                row.operator("object.hide_rain_render", text="", icon=render_icon)
            box=layout.box()
            row=box.row(align = True)
            row.scale_y = ui_scale_wfx
            row.prop(context.scene, "precipitation", text="Precipitation")
            
            
            if context.scene.unlock_rain_pos == 0:
                row.operator("object.toggle_unlock_rain_pos", text="", icon='PINNED') 
            if context.scene.unlock_rain_pos == 1:
                row.operator("object.toggle_unlock_rain_pos", text="", icon='UNPINNED') 
            row.operator("object.precipitation_adjustments", text="", icon='COLLAPSEMENU') 
            row=box.row(align = True)
            row.scale_y = 1.5
            row.prop(context.scene, "show_rain_domain_toggle", text="Show Rain Domain")
            row.prop(context.scene,     "show_rain_wind_arrow_toggle", text="Show Rain Wind Arrow")
            
                
            if context.scene.unlock_rain_pos == 1:
                if is_freezing:
                    row=box.row(align = True)
                    row.scale_y = 1.2
                    if context.scene.windy >= 1:
                        row.label (text = '', icon = 'ERROR')
                    row.prop(context.scene, "snow_weight", text="Snow Weight")
                    row.scale_x = 0.6
                    row.prop(context.scene, "snow_age", text="Age")
                    row=box.row(align = True)
                    row.prop(context.scene, "snow_size", text="Size")
                    row=box.row(align = True)
                    row.prop(context.scene, "reduce_gravity_snow", text="Reduce Gravity")
                    row.prop(context.scene, "snow_turbulence", text="Turbulence")
                   
                if not is_freezing:
                    row=box.row(align = False)
                    row.scale_y = 1.2
                    if context.scene.windy >= 1:
                        row.label (text = '', icon = 'ERROR')
                    row.prop(context.scene, "rain_weight", text="Rain Weight")
                    row=box.row(align = True)
                    row.prop(context.scene, "reduce_gravity", text="Reduce Gravity")
                   
    
                    row=box.row(align = True)
                    row.scale_y = 1.2
                    row.prop(context.scene, "rain_age", text="Rain Age")
                    row=box.row(align = True)
                    row.scale_y = 1.2
                    row.prop(context.scene, "rain_scale", text="Rain Scale")
                    row.prop(context.scene, "rain_length", text="Rain Length")
                rain_obj = next((obj for obj in bpy.data.objects if "Rain+ _weather_fx" in obj.name), None)
                if rain_obj:
                    rain_modifier = next((mod for mod in rain_obj.modifiers if "Rain+" in mod.name), None)
                    if rain_modifier:
                        row = box.row(align=True)
                        row.scale_y = 1.2
                        row.prop_search(rain_modifier, '["Socket_4"]', bpy.data, "collections", text="Collision", icon = 'OUTLINER_COLLECTION')
                rain_splash_obj = next((obj for obj in bpy.data.objects if "Hit_weather_splashes" in obj.name), None)
                if rain_splash_obj:
                    if rain_splash_obj.hide_viewport == False:
                        rain_splash_modifier = next((mod for mod in rain_splash_obj.modifiers if "Rain+ Hit" in mod.name), None)
                        if rain_splash_modifier:
                            row = box.row(align=True)
                            row.scale_y = 1.2
                            row.prop_search(rain_splash_modifier, '["Socket_2"]', bpy.data, "collections", text="Splashes Collision", icon = 'OUTLINER_COLLECTION')
                        
               # row=box.row(align = True)
                #row.scale_y = 1.5
                #row.operator("object.bake_all_simulation_nodeswfx", text="Bake All Simulations", icon="FILE_TICK")
                #row.operator("object.delete_visible_simulation_nodes_cachewfx", text="", icon="TRASH")
            
            
            row=box.row(align = True)
            row.scale_y = ui_scale_wfx
            if context.scene.enable_additional_precipitation == 1:
                row.operator('object.toggle_additional_precipitation', text = 'Disable Additional Precipitation')
                col=box.column()
                col.scale_y = ui_scale_wfx/1.4
                col.prop(context.scene, 'additional_precipitation_density', text = 'Density')
                col.prop(context.scene, 'additional_precip_weight_multiplier', text = 'Weight')
                col.prop(context.scene, 'wind_strength_multiplier', text = 'Wind Multiplier')
                col.prop(context.scene, 'emissive_rain_add_precip', text = 'Emissive Strength')
                col.prop(context.scene, 'additional_precip_size', text = 'Size')
                # Поиск объекта с именем "Additional Precipitation Layer"
                additional_precip_obj = next((obj for obj in bpy.data.objects if "Additional Precipitation Layer" in obj.name), None)

                if additional_precip_obj:
                    # Поиск модификатора геонодов, содержащего "Additional Precipitation Layer"
                    additional_precip_modifier = next(
                        (mod for mod in additional_precip_obj.modifiers if "Additional Precipitation Layer" in mod.name), None
                    )

                    if additional_precip_modifier:
                        # Отображение пропа выбора коллекции для Socket_3
                        #col.label(text="")
                        col.prop_search(
                            additional_precip_modifier, 
                            '["Socket_3"]', 
                            bpy.data, 
                            "collections",
                            text="Collision", icon = 'OUTLINER_COLLECTION'
                        )
                    else:
                        col.label(text="No valid modifier found", icon='ERROR')
            else:
                row.operator('object.toggle_additional_precipitation', text = 'Enable Additional Precipitation')    
                
                
                
            #if context.scene.enable_additional_precipitation == 1:
                
            

        # row температуры в Цельсий, если нужно
            # Выбор иконки
            '''
            icon = 'FREEZE' if is_freezing else 'MOD_FLUIDSIM'
            row.prop(context.scene, "precipitation_controls_wetness", text="", icon = icon)
            weather_fx_objects = [obj for obj in context.scene.objects if "_weather_fx" in obj.name]
            if weather_fx_objects:
                # Проверка, скрыты ли все объекты
                all_hidden = all(obj.hide_viewport for obj in weather_fx_objects)
                # Проверка, видимы ли все объекты
                all_visible = all(not obj.hide_viewport for obj in weather_fx_objects)

                if all_hidden:
                    icon = 'RESTRICT_VIEW_OFF'  # Иконка для отображения объектов
                elif all_visible:
                    icon = 'RESTRICT_VIEW_ON'   # Иконка для скрытия объектов
                else:
                    # Если некоторые объекты скрыты, а некоторые видимы
                    icon = 'RESTRICT_SELECT_OFF'  # Или выберите подходящую иконку
            else:
                # Иконка по умолчанию, если объекты не найдены
                icon = 'QUESTION'
            if is_enabled:
                row.operator("object.disable_delete_on_hit_snow_fx", text="", icon_value=custom_icons["delete_on_hit_on"].icon_id)
            else:
                row.operator("object.enable_delete_on_hit_snow_fx", text="", icon_value=custom_icons["delete_on_hit_off"].icon_id)
            # Добавление кнопки оператора с динамической иконкой
            row.operator(
                "object.toggle_weather_fx_visibility",
                text="",  # Пустой текст
                icon=icon
            )
            # Toggle button for weather_splashes_fx
            splashes_fx_objects = [obj for obj in context.scene.objects if "weather_splashes_fx" in obj.name]
            if splashes_fx_objects:
                first_obj = splashes_fx_objects[0]
                currently_hidden = first_obj.hide_viewport
                icon_name = "icon_hidden" if currently_hidden else "icon_visible"
            row.operator("object.toggle_weather_splashes_fx_visibility", text="", icon_value=custom_icons[icon_name].icon_id)
          # row.operator("object.toggle_weather_fx_visibility", text="", icon = 'RESTRICT_VIEW_OFF')
            row.prop(context.scene, "show_domain_scale", text="", icon="LOCKED" if context.scene.show_domain_scale else "UNLOCKED")
            
            # Отображение свойства domain_scale, если переключатель активен
            if context.scene.show_domain_scale:
                col=box.column()
                col.scale_y=ui_scale_wfx
                col.prop(context.scene, "domain_scale", text="Domain Scale", icon ='OBJECT_ORIGIN')
            
            if is_freezing:
                col=box.column(align = True)
                col.scale_y = 2
                col.prop(context.scene, "snow_weight", text="Snow Weight")
            if not is_freezing:
                col=box.column(align = True)
                col.scale_y = 2
                col.prop(context.scene, "rain_weight", text="Rain Weight")
            ### END OF PRECIPATION
            '''
            row = layout.row(align=True)  # Создаем строку с выравниванием
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            row.label(text="WIND", icon = 'FORCE_WIND')  # Добавляем метку
            
            ### START OF WINDY
            col = layout.column()
            col_box = col.box()
            col_box.scale_y=ui_scale_wfx
            col_box_row = col_box.row(align=True)
            #col_box_row.prop(context.scene, "windy", text="Windy")
            # 2) Если включили галочку — показываем domain_scale
            
            col_box_row.prop(context.scene, "windy", text="Wind Strength", icon = 'FORCE_WIND')
           # col_box_row.operator("object.bake_all_simulation_nodeswfx", text="", icon="FILE_TICK")
           # col_box_row.operator("object.delete_visible_simulation_nodes_cachewfx", text="", icon="TRASH")
           # col_box_row.operator("object.wind_settings_popup", text="", icon='COLLAPSEMENU')  # Выберите любую иконку
            if context.scene.windy != 0:
                col_box = col.box()
                col_box.scale_y=ui_scale_wfx
                col_box_row = col_box.row(align=False)
                
                if context.scene.lock_clouds_pos == 0:
                    col_box_row.operator("object.toggle_lock_clouds", text="Clouds Unlocked", icon_value=custom_icons["clouds"].icon_id)
                if context.scene.lock_clouds_pos == 1:
                    col_box_row.operator("object.toggle_lock_clouds", text="Clouds Locked", icon_value=custom_icons["clouds_lock"].icon_id)
            if context.scene.windy != 0:
                row=col_box.row()
                row.scale_y=0.7
                # Кнопка, которая вызывает оператор ToggleLockClouds
                row=col_box.row()
                row.scale_y=1
                #row.prop(context.scene, "windy", text="Wind")
                row.prop(context.scene, "precipitation_angle_wfx", text="Wind Angle")
            
            if context.scene.enable_windy_particles == 1:    
                col_box.operator('object.toggle_windy_particles', text = 'Disable Windy Particles')
                presets = [
                ("Leaves and Sticks", 0),
                ("Sand Storm", 1),
                ("Sand Storm with Leaves", 2),
                ("Sand Storm with Dust", 3),
                ("Snow Storm", 4),
                ("Dust", 5)
            ]

                col = col_box.column()
                for i in range(0, len(presets), 2):  # Шаг 2 для двух колонок
                    row = col.row()
                    row.scale_y = 1.2  # Немного увеличиваем высоту кнопок
                    row.operator("object.set_windy_preset", text=presets[i][0]).preset_value = presets[i][1]
                    
                    if i + 1 < len(presets):  # Проверяем, есть ли вторая кнопка в строке
                        row.operator("object.set_windy_preset", text=presets[i+1][0]).preset_value = presets[i+1][1]
                col_box.prop(context.scene, 'windy_particles_density', text = 'Density')
                col_box.prop(context.scene, 'windy_particles_weight', text = 'Weight')
                col_box.prop(context.scene, 'wind_strength_multiplier', text = 'Wind Multiplier')
                col_box.prop(context.scene, 'emissive_rain_add_precip', text = 'Emissive Strength')
                col_box.prop(context.scene, 'windy_particles_size', text = 'Size')
                            # Поиск объекта с именем "Additional Precipitation Layer"
                additional_precip_obj = next((obj for obj in bpy.data.objects if "Additional Precipitation Layer" in obj.name), None)

                if additional_precip_obj:
                    # Поиск модификатора геонодов, содержащего "Additional Precipitation Layer"
                    additional_precip_modifier = next(
                        (mod for mod in additional_precip_obj.modifiers if "Additional Precipitation Layer" in mod.name), None
                    )

                    if additional_precip_modifier:
                        # Отображение пропа выбора коллекции для Socket_3
                       # col.label(text="Collision")
                        col_box.prop_search(
                            additional_precip_modifier, 
                            '["Socket_3"]', 
                            bpy.data, 
                            "collections",
                            text="Collision", icon = 'OUTLINER_COLLECTION'
                        )
                    else:
                        col_box.label(text="No valid modifier found", icon='ERROR')
            else:
                col_box.operator('object.toggle_windy_particles', text = 'Enable Windy Particles')   
                   # row.prop(context.scene, "lock_clouds_pos", text="lock_clouds_pos", icon_value=custom_icons["clouds"].icon_id)
                


            ### END OF WINDY
            
            
            row = layout.row(align=True)  # Создаем строку с выравниванием
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            row.label(text="SKY SETTINGS", icon = 'MAT_SPHERE_SKY')
            props = context.scene.my_props
            row = layout.row(align=True)
            row.scale_y = 2
            row.operator("object.use_custom_sky", text="Use Custom Sky", icon='WORLD_DATA')
            row.operator("object.use_builtin_sky", text="Use Built-in Sky System", icon='WORLD')

            # Если включён режим кастомного неба
            if props.use_custom_sky:
                box = layout.box()
                box.label(text="Select a World")
                col = box.column(align=True)
                # Выбираем любой World
                col.prop(props, "sky_world", text="")
                # Кнопка создания нового World
                col_row=col.row(align = True)
                col_row.operator("object.apply_selected_sky_world", text="Apply Selected World", icon='FILE_TICK')
                col_row.operator("world.new", text="", icon='FILE_BLANK')
            if not props.use_custom_sky:

                #box.label(text="Select a World")
                # Создаём строку для размещения двух колонок
                box=layout.box()
                row = box.row(align=True)
                panel_header, panel_body = row.panel("world_settings", default_closed=True)
                panel_header.label(text="Sky Settings", icon = 'LIGHT_SUN')
                if panel_body:
                    
                    row = box.row()
                    row.scale_y=1.5


                    # Первая колонка: Sun Elevation и Sun Rotation
                    col1 = row.column()
                    col1.prop(context.scene, "sun_pos", text="Sun Elevation")
                    col1.prop(context.scene, "sun_rot", text="Sun Rotation")
                    # Вторая колонка: Отображение текущего времени
                    col2 = row.column()
                    current_time = compute_time_from_sun_pos(context.scene.sun_pos)
                    col2.alignment = 'RIGHT'
                    col2.label(text=f"Current Time:")
                    col2.label(text=f"{current_time}", icon = 'TIME')
                    col=box.column()
                    col.scale_y=1.6
                    col.prop(context.scene, "sun_size", text="Sun Size")
                    col.prop(context.scene, "sun_intensity", text="Sun Strength")
                    col.prop(context.scene, "ozone_wfx", text="Sky Ozone")
                   # col.prop(context.scene, "overcast_is_controlled_by_rain", text="overcast_is_controlled_by_rain Strength")
                    if context.scene.overcast_is_controlled_by_rain == 0.0:
                        button_label = "Make Sky Affected By Precipitation"
                    else:
                        button_label = "Control Overcast Manually"
                    col.operator("scene.toggle_overcast", text=button_label)
                    if context.scene.overcast_is_controlled_by_rain == 0.0:
                        col.prop(context.scene, "overcast_sky_manual", text="Overcast Sky")
                # Выбираем любой World
              
            
            ### START OF CLOUDY
            row = layout.row(align=True)  # Создаем строку с выравниванием
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            row.label(text="☁︎CLOUDS")
            col = layout.column()
            col_box = col.box()
            col_box.scale_y = 1.3
            col_box_row = col_box.row(align = True)
            col_box_row.prop(context.scene, "cloudy", text="3D Clouds Amount [heavy]")
            col_box_row.scale_x = 0.3
            col_box_row.prop(context.scene, "wfx_3d_clouds_seed", text="Seed")
            # Define a toggle button
            #col_box_row.prop(context.scene, "camera_culling_toggle", text="Enable Camera Culling Clouds")
            
            col_box_row.scale_x = 1
            col_box_row.operator("object.fast_clouds_popup", text="", icon='COLLAPSEMENU')  # Выберите любую иконку
            
            
            #col_box_row.label(text='', icon_value=custom_icons["lighting"].icon_id)
            #col_box_row.prop(context.scene, "lighting", text="Lightings")
           # col_box_row.scale_x=2
           # col_box_row.prop(context.scene, "lighting_scale", text="Scale")
           
      
            #col_box_row.scale_x=1
            #col_box_row.prop(context.scene, "lighting_seed", text="")
            if context.scene.cloudy !=0:
              #  col_box_row.label(text='')
                col_box_row=col_box.row(align=False)
                col_box_row.prop(context.scene, "clouds_weight", text="Clouds Humidity")
                col_box_row=col_box.row(align=False)
                col_box_row.prop(context.scene, "clouds_scale", text="Clouds Scale")
            
            # Свойство Clouds 1 Layer
            '''
            layout.prop(context.scene, "clouds_1_layer", text="Clouds 1 Layer")
            layout.prop(context.scene, "clouds_2_layer", text="Clouds 2 Layer")
            '''
            
             # Другие секции панели (CLOUDS, MIST и т.д.)
            scene=context.scene
            ### Секция Additional Clouds Layers
            col=layout.column()
            col.scale_y=ui_scale_wfx
            col.operator("scene.toggle_clouds_mode", text="★ Set To PRO Additional Clouds ★" if scene.clouds_mode == 'FAST' else "☆ Set To FAST Additional Clouds ☆")

            if scene.clouds_mode == 'FAST':
                panel_header, panel_body = layout.split().column().box().panel("clouds_layers", default_closed=True)
                panel_header.label(text=f"Additional Clouds Layers [{scene.clouds_mode.capitalize()}]")
                if panel_body:
                    col = layout.column()  # Внутренняя колонка для пропов
                    col.scale_y = 1.1
                    col_box = col.box()
                    # Первая часть: Toggle для слоев облаков
                    col_box.template_icon(icon_value=custom_icons["fast_clouds_1_layer"].icon_id, scale=9)
                    col_box.prop(context.scene, "clouds_1_layer_toggle", text="Enable Clouds 1 Layer")
                    if context.scene.clouds_1_layer_toggle:
                        col_box.prop(context.scene, "cloudy_light", text="Density")
                    col_box.template_icon(icon_value=custom_icons["fast_clouds_2_layer"].icon_id, scale=9)
                    col_box.prop(context.scene, "clouds_2_layer_toggle", text="Enable Clouds 2 Layer")
                    if context.scene.clouds_2_layer_toggle:
                        col_box.prop(context.scene, "cloudy_light_2", text="Density")
                    col_box.prop(context.scene, "seed_master_clouds", text="Seed For Clouds")
                    col_box = col_box.row()
                    col_box.alignment = 'RIGHT'
                    col_box.scale_y=1
                    col_box.operator("scene.fix_black_artifacts", text="Black Artifacts", icon = 'QUESTION')
                    if context.scene.show_black_artifacts_msg:
                        # Непосредственно выводим prop для transparent_max_bounces
                        col_box.label(text="Increase It -->")
                        col_box.prop(context.scene.cycles, "transparent_max_bounces", text="")
            if scene.clouds_mode == 'PRO':
                panel_header, panel_body = layout.split().column().box().panel("clouds_layers_pro", default_closed=True)
                panel_header.label(text=f"Additional Clouds Layers [PRO]")
                if panel_body:
                    col = layout.column()  # Внутренняя колонка для пропов
                    col.scale_y = 1.1
                    icon_scale = 8
                    col_box = col.box()
                    # Вместо шести строк подряд внутри col_box делаем так:
                    row = col_box.row()

                    # Первая колонка
                    col1 = row.column(align=True)

                    r = col1.column(align=True)
                    r.template_icon(icon_value=custom_icons["detailed_sky"].icon_id, scale=9)
                    r.operator("scene.set_detailed_sky", text="Detailed Sky")

                    r = col1.column(align=True)
                    r.template_icon(icon_value=custom_icons["small_clouds"].icon_id, scale=9)
                    r.operator("scene.set_small_clouds", text="Small Clouds")

                    r = col1.column(align=True)
                    r.template_icon(icon_value=custom_icons["stormy_clouds"].icon_id, scale=9)
                    r.operator("scene.set_stormy_clouds", text="Stormy Clouds")

                    r = col1.column(align=True)
                    r.template_icon(icon_value=custom_icons["overcast_heavy"].icon_id, scale=9)
                    r.operator("scene.set_overcast_heavy", text="Overcast Heavy")
                    
                    r = col1.column(align=True)
                    r.template_icon(icon_value=custom_icons["fluffy_clouds"].icon_id, scale=9)
                    r.operator("scene.set_fluffy_clouds", text="Fluffy Clouds")
                    
                    r = col1.column(align=True)
                    r.template_icon(icon_value=custom_icons["dark_overcast_clouds"].icon_id, scale=9)
                    r.operator("scene.set_dark_overcast_clouds", text="Dark Overcast")
                    
                    # Вторая колонка
                    col2 = row.column(align=True)

                    r = col2.column(align=True)
                    r.template_icon(icon_value=custom_icons["simple_clouds"].icon_id, scale=9)
                    r.operator("scene.set_simple_clouds", text="Simple Clouds")

                    r = col2.column(align=True)
                    r.template_icon(icon_value=custom_icons["gravity_waves"].icon_id, scale=9)
                    r.operator("scene.set_gravity_waves", text="Gravity Waves")

                    r = col2.column(align=True)
                    r.template_icon(icon_value=custom_icons["airplane_trails"].icon_id, scale=9)
                    r.operator("scene.set_airplane_trails", text="Airplane Trails")
                    
                    r = col2.column(align=True)
                    r.template_icon(icon_value=custom_icons["light_big_clouds"].icon_id, scale=9)
                    r.operator("scene.set_light_big_clouds", text="Big Light Clouds")
                    
                    r = col2.column(align=True)
                    r.template_icon(icon_value=custom_icons["dark_heavy_clouds"].icon_id, scale=9)
                    r.operator("scene.set_dark_heavy_clouds", text="Dark Heavy")
                    
                    r = col2.column(align=True)
                    r.template_icon(icon_value=custom_icons["dusty_smog"].icon_id, scale=9)
                    r.operator("scene.set_dusty_smog", text="Dusty Smog")                   

            
            ### END OF CLOUDY
            row = layout.row(align=True)  # Создаем строку с выравниванием
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            row.label(text="⚡ LIGHTINGS")
            box=layout.box()
            row = box.row(align=True)
            row.scale_y = ui_scale_wfx
            row.operator("object.add_lighting", text="Default")
            row.operator("object.add_lighting_no_branches", text="No Branches")
            row.operator("object.add_lighting_long", text="Big Branches")
            row.prop(context.scene, "show_help", text="", icon = 'INFO')
            if context.scene.show_help == True:
                row = box.row(align=True)
                row.template_icon(icon_value=custom_icons["lighting_single"].icon_id, scale=9)
                row.template_icon(icon_value=custom_icons["lighting_no_branches"].icon_id, scale=9)
                row.template_icon(icon_value=custom_icons["lighting_long_branches"].icon_id, scale=9)
            row = box.row(align=True)
            row.scale_y = ui_scale_wfx
            row.operator("object.activate_lighting_at_frame", text="HIT!")
            
            ### START OF MIST
            row = layout.row(align=True)  # Создаем строку с выравниванием
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            row.label(text="🌁 MIST")
            box=layout.box()
            row = box.row(align=True)
            row.scale_y = 2
            row.prop(context.scene, "mist", text="Mist")
            row.prop(context.scene, "mist_color_main", text="")
            row.prop(context.scene, "emissive_mist", text="",icon = 'OUTLINER_OB_LIGHT')
            row = box.row(align=True)
            row.scale_y = 2
            row.prop(context.scene, "noise_mist", text="Noisy Mist")
            row.prop(context.scene, "mist_color", text="")
            
            row.operator("object.select_noisy_fog_domain", 
                     text="", icon = 'FULLSCREEN_ENTER', 
                     depress=scene.noisy_fog_toggled)
            
            row.prop(context.scene, "emissive_noisy_mist", text="", icon = 'OUTLINER_OB_LIGHT')
            row.operator("object.mist_turbulence", text="", icon='COLLAPSEMENU')  # Выберите любую иконку
             # Выберите любую иконку
            
            ### END OF MIST
            row=layout.row()
            # Highlight the active bake mode
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            row.label(text="🌫️ ATMOSPHERIC FOG")
            box=layout.box()
            row = box.row(align=True)
            row.scale_y = 2
            
            row.prop(context.scene, "horizon_distance", text="Atmospheric Distance")
            row.prop(context.scene, "emissive_horizon", text="",icon = 'OUTLINER_OB_LIGHT')
            row = box.row(align=True)
            row.scale_y = 2
            row.prop(context.scene, "horizon_density", text="Density")
            row.prop(context.scene, "horizon_height", text="Height")
            
            row = layout.row(align=True)  # Создаем строку с выравниванием
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            row.label(text="⚙️TOOLS")
            box=layout.box()
            row = box.row(align=True)
            row.scale_y = 2
            row.operator('weather_vfx.split_scenes', text = '🎥 Split Render')
            # Отображаем элементы, если коллекция отсутствует
            row = box.row(align=True)
            row.scale_y = 2
            icon = OBJECT_OT_ToggleSelectionForCollection.get_icon()
            row.operator("object.toggle_selection_for_collection", text="Unlock Weather In Viewport", icon=icon)
            row = box.row(align=True)
            row.scale_y = 2
            # Change the button text and appearance based on if_render_problems
            if context.scene.if_render_problems == 1.0:
                button_label = "Render Problems: is ON"
                icon = 'MODIFIER'
            else:
                button_label = "Render Problems: is OFF"
                icon = 'MODIFIER'
            row.operator("object.toggle_render_problems", text=button_label, icon=icon)
            
         
            
            
            
            
            
            
            row = box.row(align=True)
            row.scale_y = 2
            row.alignment = 'CENTER'     # Центрируем содержимое строки
            row.label(text="🧁BAKERY")
            row = box.row(align=True)
            row.alignment = 'CENTER'
            row = box.row(align=True)
            row.operator("object.pick_clouds_to_bake", text="☁️ Pick Clouds To Bake")
            row = box.row(align=True)
            row.operator("object.pick_splashes_to_bake", text="💦 Pick Splashes To Bake")
            row = box.row(align=True)
            row.operator("object.pick_rain_to_bake", text="🌧️ Pick Rain/Snow To Bake")
            # Отображаем сообщение, если оно есть
            if "bake_message" in scene:
                row = box.row(align=True)
                row.label(text=scene["bake_message"], icon='INFO')

            # Определяем, есть ли среди выбранных объектов нужный
            valid_selection = any(
                obj for obj in context.selected_editable_objects
                if any(keyword in obj.name for keyword in ["Hit_weather_splashes_fx", "Rain+ _weather_fx", "3D Clouds_Physical_Weather"])
            )

            # Определяем тексты кнопок в зависимости от количества выбранных объектов
            if len(context.selected_editable_objects) > 1:
                calc_text = "Calculate Selected to Frame"
                bake_text = "Bake Selected"
            else:
                calc_text = "Calculate to Frame"
                bake_text = "Bake"

            # Кнопка "Calculate to Frame"
            row = box.row(align=True)
            if valid_selection:
                emboss = True
                enabled = False
            row.operator(
                "object.simulation_nodes_cache_calculate_to_frame",
                text=calc_text, translate=False
            ).selected = True
          #  row.enabled = valid_selection  # Отключаем, если нет валидного объекта
           # row.emboss = NORMAL  # Убираем обводку, если нет валидного объекта

            # Кнопки "Bake" и "Delete"
            row = box.row(align=True)
            op = row.operator("object.simulation_nodes_cache_bake", text=bake_text, translate=False)
            op.selected = True
            if valid_selection:
                emboss = True
                enabled = False
           # row.enabled = valid_selection
           # row.emboss = valid_selection

            op = row.operator("object.simulation_nodes_cache_delete", text="", icon='TRASH')
            op.selected = True
            if valid_selection:
                emboss = True
                enabled = False
            #row.enabled = valid_selection
           # row.emboss = valid_selection

            # Свойства кеша
            row = box.row(align=True)
            row.use_property_split = True
            row.use_property_decorate = False
            ob = context.object
            if ob:
                row.prop(ob, "use_simulation_cache", text="Cache", text_ctxt=i18n_contexts.id_simulation)
            if valid_selection:
                emboss = False
                enabled = False
           # row.enabled = valid_selection
           # row.emboss = valid_selection
            
            

            
        
        else:
            row=layout.row()
            row.alignment = 'CENTER'
            row.label(text = '☁︎Create Weather FX')
            row=layout.row()
            row.alignment = 'CENTER'
            row.label(text = 'From Setup Panel')            
 
#SECONDARY PANEL
class OBJECT_OT_FastCloudsPopup(bpy.types.Operator):
    bl_idname = "object.fast_clouds_popup"
    bl_label = "Fast Clouds Popup"

    # Этот метод вызывается при нажатии на кнопку в панели
    def invoke(self, context, event):
        # Вызываем всплывающую панель
        return context.window_manager.invoke_popup(self, width=500)

    def execute(self, context):
        # Можно что-то делать при нажатии ОК (если была бы кнопка)
        return {'FINISHED'}

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # Здесь размещаем ваши элементы:
        box = layout.box()
        box = box.box()
        box = box.box()
        box = box.box()
        box.scale_y=ui_scale_wfx
        box_row=box.row()
        box_row.alignment = 'CENTER'
        box_row.label(text='Clouds Properties', icon_value=custom_icons["clouds"].icon_id)
        # toggle_fast_clouds == 1 -> Disable, иначе Enable
        if scene.toggle_fast_clouds == 1:
            box.operator("object.toggle_fast_clouds", text="Disable Fast Clouds")
            box.label(text="Fast Clouds Mode Is Active", icon = 'INFO')
            '''
            if scene.disable_realize == 0:
                box.operator("object.disable_realize", text="Faster Edit", icon = 'MODIFIER')
                box.label(text="Faster Edit Is Active", icon = 'INFO')
            else:
                box.operator("object.disable_realize", text="Better Look", icon = 'SCENE')
                box.label(text="Better Look Is Active", icon = 'INFO')
            '''
        else:
            box.operator("object.toggle_fast_clouds", text="Enable Fast Clouds")
            box.label(text="Volumetric Clouds Mode Is Active", icon = 'INFO')
       # box_row=box.row()
       # box_row.alignment = 'CENTER'
        button_text = "Enable Camera Culling" if not context.scene.camera_culling_toggle else "Disable Camera Culling"
        button_icon = 'OUTLINER_DATA_CAMERA' if context.scene.camera_culling_toggle else 'HIDE_OFF'
        box.operator("object.toggle_camera_culling", text=button_text, icon=button_icon)  # Выберите любую иконку
class OBJECT_OT_precipitation_adjustments(bpy.types.Operator):
    bl_idname = "object.precipitation_adjustments"
    bl_label = "More"

    # Этот метод вызывается при нажатии на кнопку в панели
    def invoke(self, context, event):
        # Вызываем всплывающую панель
        return context.window_manager.invoke_popup(self, width=500)

    def execute(self, context):
        # Можно что-то делать при нажатии ОК (если была бы кнопка)
        return {'FINISHED'}

    def draw(self, context):
        obj = context.active_object
        #if obj and obj.type == 'MESH':
        if context.scene.temperature_unit == 'CELSIUS':
            is_freezing = context.scene.temperature < 0
        elif context.scene.temperature_unit == 'FAHRENHEIT':
            is_freezing = context.scene.temperature < 32
        else:
            is_freezing = False  # Подстраховка, если будут добавлены новые единицы измерения
        is_enabled = False
        for obj in context.scene.objects:
            if "_weather_fx" in obj.name:
                for modifier in obj.modifiers:
                    if modifier.type == 'NODES' and modifier.node_group:
                        for node in modifier.node_group.nodes:
                            if node.label == "delete_on_hit_snow_fx" and node.type == 'VALUE':
                                if node.outputs[0].default_value == 1.0:
                                    is_enabled = True
                                    break
                    if is_enabled:
                        break
            if is_enabled:
                break
        layout = self.layout
        scene = context.scene

       
        # Здесь размещаем ваши элементы:
        box = layout.box()
        box = box.box()
        box = box.box()
        box = box.box()
        #box.scale_y=ui_scale_wfx
        box_row=box.row()
        box_row.alignment = 'CENTER'
        box_row.label(text='Precipitation Additional Settings')
      
        row=layout.row()
        # Выбор иконки
        icon = 'FREEZE' if is_freezing else 'MOD_FLUIDSIM'
     
        col=row.column()
        col.scale_y=1.4
        col.prop(context.scene, "precipitation_controls_wetness", text="Precipitation Controls Wetness", icon = icon)
        # Toggle button for weather_splashes_fx
        splashes_fx_objects = [obj for obj in context.scene.objects if "weather_splashes_fx" in obj.name]
        if splashes_fx_objects:
            first_obj = splashes_fx_objects[0]
            currently_hidden = first_obj.hide_viewport
            icon_name = "icon_hidden" if currently_hidden else "icon_visible"
        col.operator("object.toggle_weather_splashes_fx_visibility", text="Show Splashes", icon_value=custom_icons[icon_name].icon_id)
      # row.operator("object.toggle_weather_fx_visibility", text="", icon = 'RESTRICT_VIEW_OFF')
       # col.prop(context.scene, "show_domain_scale", text="Edit Emitter Scale", icon="LOCKED" if context.scene.show_domain_scale else "UNLOCKED")
        weather_fx_objects = [obj for obj in context.scene.objects if "_weather_fx" in obj.name]
        if weather_fx_objects:
            # Проверка, скрыты ли все объекты
            all_hidden = all(obj.hide_viewport for obj in weather_fx_objects)
            # Проверка, видимы ли все объекты
            all_visible = all(not obj.hide_viewport for obj in weather_fx_objects)

            if all_hidden:
                icon = 'RESTRICT_VIEW_OFF'  # Иконка для отображения объектов
            elif all_visible:
                icon = 'RESTRICT_VIEW_ON'   # Иконка для скрытия объектов
            else:
                # Если некоторые объекты скрыты, а некоторые видимы
                icon = 'RESTRICT_SELECT_OFF'  # Или выберите подходящую иконку
        else:
            # Иконка по умолчанию, если объекты не найдены
            icon = 'QUESTION'
        # Кнопка для оператора ToggleStableSplashesOperator
        
        col.operator("scene.toggle_stable_splashes", text="Splashes Type: {}".format(
            "Generated" if scene.stable_splashes_toggle == 1.0 else "Simulated [Experimental]"))
        if is_enabled:
            col.operator("object.disable_delete_on_hit_snow_fx", text="Delete On Hit", icon_value=custom_icons["delete_on_hit_on"].icon_id)
        else:
            col.operator("object.enable_delete_on_hit_snow_fx", text="Dont Delete On Hit", icon_value=custom_icons["delete_on_hit_off"].icon_id)
        # Добавление кнопки оператора с динамической иконкой
        col.operator(
            "object.toggle_weather_fx_visibility",
            text="Hide Rain Objects",  # Пустой текст
            icon=icon
        )
        
        # Отображение свойства domain_scale, если переключатель активен
        if context.scene.show_domain_scale:

            col.prop(context.scene, "domain_scale", text="Domain Scale", icon ='OBJECT_ORIGIN')
        button_text = "Enable Camera Culling" if not context.scene.precipitation_camera_culling_toggle else "Disable Camera Culling"
        button_icon = 'OUTLINER_DATA_CAMERA' if context.scene.precipitation_camera_culling_toggle else 'HIDE_OFF'
        col.operator("object.precipitation_camera_culling", text=button_text, icon=button_icon)  # Выберите любую иконку


        

class OBJECT_OT_WindSettingsPopup(bpy.types.Operator):
    bl_idname = "object.wind_settings_popup"
    bl_label = "Wind Settings Popup"
    # Этот метод вызывается при нажатии на кнопку в панели
    def invoke(self, context, event):
        # Вызываем всплывающую панель
        return context.window_manager.invoke_popup(self, width=500)

    def execute(self, context):
        # Можно что-то делать при нажатии ОК (если была бы кнопка)
        return {'FINISHED'}
    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # Здесь размещаем ваши элементы:
        box = layout.box()
        box = box.box()
        box = box.box()
        box = box.box()
        box.scale_y=ui_scale_wfx
        box_row=box.row()
        box_row.alignment = 'CENTER'
        box_row.label(text='Wind Additional Settings', icon = 'FORCE_WIND')
        box_col=box_row.column()
        box.prop(context.scene, "show_rain_domain_toggle", text="Show Rain Domain")
        box.prop(context.scene, "show_rain_wind_arrow_toggle", text="Show Rain arrow")

class OBJECT_OT_NoisyMistTurbulence(bpy.types.Operator):
    bl_idname = "object.mist_turbulence"
    bl_label = "Mist Turbulence"

    # Этот метод вызывается при нажатии на кнопку в панели
    def invoke(self, context, event):
        # Вызываем всплывающую панель
        return context.window_manager.invoke_popup(self, width=500)

    def execute(self, context):
        # Можно что-то делать при нажатии ОК (если была бы кнопка)
        return {'FINISHED'}

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        col=layout.column()
        col.scale_y=ui_scale_wfx
        col.prop(context.scene, "mist_turbulence", text="Mist Turbulence Speed")
        col.prop(context.scene, "mist_height", text="Mist Height")
        
       # col.prop(context.scene, "mist_color", text="Color")
      #  col.prop(context.scene, "mist_color_main", text="Color Main")

# Функция для поиска и изменения значения ноды по метке
def update_all_nodes_by_label(label, value):
    
    # --- 1. Обновляем ноды в Geometry Nodes ---
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':  # Проверяем, что объект является мешем
            for modifier in obj.modifiers:
                if modifier.type == 'NODES' and modifier.node_group:
                    for node in modifier.node_group.nodes:
                        if node.type == 'VALUE' and node.label == label:
                            node.outputs[0].default_value = value

    # --- 2. Обновляем ноды в шейдерах (Shader Editor) ---
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':
            for mat in obj.data.materials:
                if mat and mat.use_nodes:                    
                    for node in mat.node_tree.nodes:
                        if node.type == 'VALUE' and node.label == label:
                            node.outputs[0].default_value = value
                            
    world = bpy.context.scene.world
    if world and world.use_nodes:
        for node in world.node_tree.nodes:
            if node.type == 'VALUE' and node.label == label:
                node.outputs[0].default_value = value
def update_mist_in_shader(label, value):
   
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':  # Проверяем, что объект является мешем
            for mat in obj.data.materials:  # Перебираем материалы объекта
                if mat and mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == 'VALUE' and node.label == label:
                            node.outputs[0].default_value = value
def update_emissive_mist(self, context):
   
    value = 1.0 if context.scene.emissive_mist else 0.0  # True -> 1.0, False -> 0.0
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':  # Проверяем, что объект является мешем
            for mat in obj.data.materials:
                if mat and mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == 'VALUE' and node.label == "emissive":
                            node.outputs[0].default_value = value
def update_emissive_horizon(self, context):
   
    value = 1.0 if context.scene.emissive_horizon else 0.0  # True -> 1.0, False -> 0.0
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':  # Проверяем, что объект является мешем
            for mat in obj.data.materials:
                if mat and mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == 'VALUE' and node.label == "emissive_horizon":
                            node.outputs[0].default_value = value
#emissive_noisy_mist
def update_emissive_noisy_mist(self, context):
   
    value = 1.0 if context.scene.emissive_noisy_mist else 0.0  # True -> 1.0, False -> 0.0
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':  # Проверяем, что объект является мешем
            for mat in obj.data.materials:
                if mat and mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == 'VALUE' and node.label == "emissive_noisy_mist":
                            node.outputs[0].default_value = value
def update_temperature_nodes(label, value):
    
    # 1. Обновление нод в Geometry Nodes
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':
            for modifier in obj.modifiers:
                if modifier.type == 'NODES' and modifier.node_group:
                    for node in modifier.node_group.nodes:
                        if node.type == 'VALUE' and node.label == label:
                            node.outputs[0].default_value = value

    # 2. Обновление нод в материалах (Shader Editor)
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':
            for mat in obj.data.materials:
                if mat and mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == 'VALUE' and node.label == label:
                            node.outputs[0].default_value = value
def update_temperature(self, context):
   
    unit = context.scene.temperature_unit
    current_temp = context.scene.temperature

    # Конвертируем температуру в Цельсии, если нужно
    if unit == 'FAHRENHEIT':
        value = convert_temperature(current_temp, 'CELSIUS')
    else:
        value = current_temp

    update_all_nodes_by_label("temperature", value)
    update_temperature_nodes("temperature", value)

    # Получаем предыдущее значение температуры
    previous_temp = context.scene.previous_temperature

    # Проверяем изменения температуры
    if previous_temp >= 0 and value < 0:
        context.scene.optimize_message = "Optimize"
    elif previous_temp < 0 and value < 0:
        context.scene.optimize_message = "Instructions will appear here."
    else:
        # Можно добавить дополнительные условия при необходимости
        context.scene.optimize_message = "Instructions will appear here."

    # Добавляем отладочные сообщения
    print(f"[DEBUG] Previous Temperature: {previous_temp}")
    print(f"[DEBUG] Current Temperature: {value}")

    # Сохраняем текущее значение температуры как предыдущее для будущих проверок
    context.scene.previous_temperature = value

    # Обновляем погодные ноды после изменения температуры
    bpy.ops.weather.update_weather_nodes()  
# Проверка условий и обновление значений
def check_conditions(context):
  
    precipitation = context.scene.precipitation
    temperature = context.scene.temperature
    controls_wetness = context.scene.precipitation_controls_wetness

    if not controls_wetness:
        # Если переключатель выключен, обнуляем wetness и snow
        context.scene.wetness = context.scene.wetness
        context.scene.snow = context.scene.snow
        return

    # Если переключатель включен, проверяем температуру
    if temperature > 0:
        # Влияет на wetness
        if precipitation > 0:
            context.scene.wetness = precipitation * 0.1
        else:
            context.scene.wetness = 0
        context.scene.snow = context.scene.snow  # Обнуляем snow
    else:
        # Влияет на snow
        if precipitation > 0:
            context.scene.snow = precipitation * 0.2
        else:
            context.scene.snow = 0
        context.scene.wetness = context.scene.wetness  # Обнуляем wetness
class WEATHER_OT_UpdateSnowToggle(bpy.types.Operator):
   
    bl_idname = "weather.update_snow_toggle"
    bl_label = "Update Snow Toggle"

    def execute(self, context):
        
        update_weather_nodes
        
        return {'FINISHED'}

class WEATHER_OT_UpdateWeatherNodes(bpy.types.Operator):
   
    bl_idname = "weather.update_weather_nodes"
    bl_label = "Update Weather Nodes"

    def execute(self, context):
        # Текущие значения свойств
        temperature = context.scene.temperature
        precipitation = context.scene.precipitation
        wetness = context.scene.wetness

        # Проверяем температуру для snow_toggle
        if context.scene.temperature_unit == 'CELSIUS':
            is_freezing = temperature < 0
        elif context.scene.temperature_unit == 'FAHRENHEIT':
            is_freezing = temperature < 32
        else:
            is_freezing = False

        # Проверяем precipitation для precipitation_toggle
        has_precipitation = precipitation > 0

        for obj in bpy.context.scene.objects:
            if obj.type == 'MESH' and obj.data.materials:
                for mat in obj.data.materials:
                    if mat and mat.use_nodes:
                        for node in mat.node_tree.nodes:
                            if node.type == 'GROUP' and node.label == "Weather_FX" and node.node_tree:
                                for sub_node in node.node_tree.nodes:
                                    # Обрабатываем snow_toggle
                                    if sub_node.label == "snow_toggle" and hasattr(sub_node, "mute"):
                                        sub_node.mute = not is_freezing
                                        print(f"[DEBUG] Node {sub_node.name} mute set to {not is_freezing}")

                                    # Обрабатываем precipitation_toggle_warm
                                    if sub_node.label == "precipitation_toggle_warm" and hasattr(sub_node, "mute"):
                                        if is_freezing:
                                            sub_node.mute = True
                                            print(f"[DEBUG] Node {sub_node.name} mute set to True (freezing)")
                                        else:
                                            sub_node.mute = not has_precipitation
                                            print(f"[DEBUG] Node {sub_node.name} mute set to {not has_precipitation}")

                                    # Обрабатываем is_cold_toggle
                                    if sub_node.label == "is_cold_toggle" and hasattr(sub_node, "mute"):
                                        sub_node.mute = is_freezing
                                        print(f"[DEBUG] Node {sub_node.name} mute set to {is_freezing}")

                                    # Обрабатываем ripples_toggle
                                    if sub_node.label == "ripples_toggle" and hasattr(sub_node, "mute"):
                                        if wetness == 0 or is_freezing:
                                            sub_node.mute = True
                                            print(f"[DEBUG] Node {sub_node.name} mute set to True (wetness = 0 or freezing)")
                                        else:
                                            sub_node.mute = False
                                            print(f"[DEBUG] Node {sub_node.name} mute set to False")
        
        context.scene.optimize_message = "Instructions will appear here."
        self.report({'INFO'}, "Weather nodes updated successfully!")
        

        return {'FINISHED'}

def update_weather_nodes():
    
    context = bpy.context

    # Текущие значения свойств
    temperature = context.scene.temperature
    precipitation = context.scene.precipitation
    wetness = context.scene.wetness
    # Проверяем температуру для snow_toggle
    if context.scene.temperature_unit == 'CELSIUS':
        is_freezing = temperature < 0
    elif context.scene.temperature_unit == 'FAHRENHEIT':
        is_freezing = temperature < 32
    else:
        is_freezing = False

    # Проверяем precipitation для precipitation_toggle
    has_precipitation = precipitation > 0
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH' and obj.data.materials:
            for mat in obj.data.materials:
                if mat and mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == 'GROUP' and node.label == "Weather_FX" and node.node_tree:
                            for sub_node in node.node_tree.nodes:
                                # Обрабатываем snow_toggle
                                if sub_node.label == "snow_toggle" and hasattr(sub_node, "mute"):
                                    sub_node.mute = not is_freezing
                                    print(f"[DEBUG] Node {sub_node.name} mute set to {not is_freezing}")

                                # Обрабатываем precipitation_toggle_warm
                                if sub_node.label == "precipitation_toggle_warm" and hasattr(sub_node, "mute"):
                                    if is_freezing:
                                        sub_node.mute = True
                                        print(f"[DEBUG] Node {sub_node.name} mute set to True (freezing)")
                                    else:
                                        sub_node.mute = not has_precipitation
                                        print(f"[DEBUG] Node {sub_node.name} mute set to {not has_precipitation}")

                                # Обрабатываем is_cold_toggle
                                if sub_node.label == "is_cold_toggle" and hasattr(sub_node, "mute"):
                                    sub_node.mute = is_freezing
                                    print(f"[DEBUG] Node {sub_node.name} mute set to {is_freezing}")

                                # Обрабатываем ripples_toggle
                                if sub_node.label == "ripples_toggle" and hasattr(sub_node, "mute"):
                                    if wetness == 0 or is_freezing:
                                        sub_node.mute = True
                                        print(f"[DEBUG] Node {sub_node.name} mute set to True (wetness = 0 or freezing)")
                                    else:
                                        sub_node.mute = False
                                        print(f"[DEBUG] Node {sub_node.name} mute set to False")

# Функция для автоматического обновления погодных нод
@bpy.app.handlers.persistent
def auto_update_weather_nodes(scene):
   
    try:
        temperature = scene.temperature
        precipitation = scene.precipitation
        wetness = scene.wetness

        if scene.temperature_unit == 'CELSIUS':
            is_freezing = temperature < 0
        elif scene.temperature_unit == 'FAHRENHEIT':
            is_freezing = temperature < 32
        else:
            is_freezing = False

        has_precipitation = precipitation > 0

        for obj in scene.objects:
            if obj.type == 'MESH' and obj.data.materials:
                for mat in obj.data.materials:
                    if mat and mat.use_nodes:
                        for node in mat.node_tree.nodes:
                            if node.type == 'GROUP' and node.label == "Weather_FX" and node.node_tree:
                                for sub_node in node.node_tree.nodes:
                                    # Обрабатываем snow_toggle
                                    if sub_node.label == "snow_toggle" and hasattr(sub_node, "mute"):
                                        sub_node.mute = not is_freezing

                                    # Обрабатываем precipitation_toggle_warm
                                    if sub_node.label == "precipitation_toggle_warm" and hasattr(sub_node, "mute"):
                                        if is_freezing:
                                            sub_node.mute = True
                                        else:
                                            sub_node.mute = not has_precipitation

                                    # Обрабатываем is_cold_toggle
                                    if sub_node.label == "is_cold_toggle" and hasattr(sub_node, "mute"):
                                        sub_node.mute = is_freezing

                                    # Обрабатываем ripples_toggle
                                    if sub_node.label == "ripples_toggle" and hasattr(sub_node, "mute"):
                                        if wetness == 0 or is_freezing:
                                            sub_node.mute = True
                                        else:
                                            sub_node.mute = False

    except Exception as e:
        print(f"[DEBUG] Error during auto-update: {e}")
def windy_particles_density(self, context):
    update_all_nodes_by_label("windy_particles_density", context.scene.windy_particles_density)
def additional_precip_weight_multiplier(self, context):
    update_all_nodes_by_label("additional_precip_weight_multiplier", context.scene.additional_precip_weight_multiplier)    
def additional_precipitation_density(self, context):
    update_all_nodes_by_label("additional_precipitation_density", context.scene.additional_precipitation_density)
def enable_additional_precipitation(self, context):
    update_all_nodes_by_label("enable_additional_precipitation", context.scene.enable_additional_precipitation)    
def active_windy_preset(self, context):
    update_all_nodes_by_label("active_windy_preset", context.scene.active_windy_preset)    
def enable_windy_particles(self, context):
    update_all_nodes_by_label("enable_windy_particles", context.scene.enable_windy_particles)
def windy_particles_weight(self, context):
    update_all_nodes_by_label("windy_particles_weight", context.scene.windy_particles_weight)    
def additional_precip_size(self, context):
    update_all_nodes_by_label("additional_precip_size", context.scene.additional_precip_size)        
def windy_particles_size(self, context):
    update_all_nodes_by_label("windy_particles_size", context.scene.windy_particles_size)                
def update_wetness(self, context):
    update_all_nodes_by_label("wetness", context.scene.wetness)
def wetness_intensity(self, context):
    update_all_nodes_by_label("wetness_intensity", context.scene.wetness_intensity)
def bump_master_wfx(self, context):
    update_all_nodes_by_label("bump_master_wfx", context.scene.bump_master_wfx)
def lighting_seed(self, context):
    update_all_nodes_by_label("lighting_seed", context.scene.lighting_seed)
def lighting_scale(self, context):
    update_all_nodes_by_label("lighting_scale", context.scene.lighting_scale)

def update_snow(self, context):
    update_all_nodes_by_label("snow", context.scene.snow)
def wfx_3d_clouds_seed(self, context):
    update_all_nodes_by_label("wfx_3d_clouds_seed", context.scene.wfx_3d_clouds_seed)

def rain_scale(self, context):
    update_all_nodes_by_label("rain_scale", context.scene.rain_scale)
def rain_length(self, context):
    update_all_nodes_by_label("rain_length", context.scene.rain_length)
def if_render_problems(self, context):
    update_all_nodes_by_label("if_render_problems", context.scene.if_render_problems)    
def update_temperature(self, context):
   
    unit = context.scene.temperature_unit
    current_temp = context.scene.temperature

    # Конвертируем температуру в Цельсии, если нужно
    if unit == 'FAHRENHEIT':
        value = convert_temperature(current_temp, 'CELSIUS')
    else:
        value = current_temp

    update_all_nodes_by_label("temperature", value)

    # Получаем предыдущее значение температуры
    previous_temp = context.scene.previous_temperature

    # Проверяем изменения температуры
    if previous_temp >= 0 and value < 0:
        context.scene.optimize_message = "Optimize"
    elif previous_temp < 0 and value < 0:
        context.scene.optimize_message = "Instructions will appear here."
    else:
        # Можно добавить дополнительные условия при необходимости
        context.scene.optimize_message = "Instructions will appear here."

    # Добавляем отладочные сообщения
    print(f"[DEBUG] Previous Temperature: {previous_temp}")
    print(f"[DEBUG] Current Temperature: {value}")

    # Сохраняем текущее значение температуры как предыдущее для будущих проверок
    context.scene.previous_temperature = value

    # Обновляем погодные ноды после изменения температуры
    bpy.ops.weather.update_weather_nodes()
def update_temperature_unit(self, context):
    
    current_value = context.scene.temperature
    new_unit = context.scene.temperature_unit
    if new_unit == 'FAHRENHEIT':
        context.scene.temperature = convert_temperature(current_value, 'FAHRENHEIT')
    elif new_unit == 'CELSIUS':
        context.scene.temperature = convert_temperature(current_value, 'CELSIUS')
    update_temperature(self, context)
def update_precipitation(self, context):
    check_conditions(context)  # Проверяем зависимости
    update_all_nodes_by_label("precipitation", context.scene.precipitation)
def update_domain_scale(self, context):
   
    update_all_nodes_by_label("domain_scale", context.scene.domain_scale)
def update_windy(self, context):
    update_all_nodes_by_label("windy", context.scene.windy)
def update_wind_x(self, context):
    update_all_nodes_by_label("wind_x", context.scene.wind_x)
def update_wind_z(self, context):
    update_all_nodes_by_label("wind_z", context.scene.wind_z)        

def update_cloudy(self, context):
    update_all_nodes_by_label("cloudy", context.scene.cloudy)
def update_mist(self, context):
    update_mist_in_shader("mist", context.scene.mist)
def emissive_rain_add_precip(self, context):
    update_mist_in_shader("emissive_rain_add_precip", context.scene.emissive_rain_add_precip)


def reduce_gravity_snow(self, context):
    update_all_nodes_by_label("reduce_gravity_snow", context.scene.reduce_gravity_snow)    
def snow_turbulence(self, context):
    update_all_nodes_by_label("snow_turbulence", context.scene.snow_turbulence)    
def reduce_gravity(self, context):
    update_all_nodes_by_label("reduce_gravity", context.scene.reduce_gravity)    

def stable_splashes_toggle(self, context):
    update_all_nodes_by_label("stable_splashes_toggle", context.scene.stable_splashes_toggle)    
def update_noise_seed(self, context):
   
    
    update_all_nodes_by_label("seed_wetness", context.scene.seed_wetness)   
    '''
    seed = context.scene.seed_wetness

    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH' and obj.data.materials:
            for mat in obj.data.materials:
                if mat and mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        # Проверяем группу Weather_FX
                        if node.type == 'GROUP' and node.label == "Weather_FX" and node.node_tree:
                            for sub_node in node.node_tree.nodes:
                                # Ищем Noise Texture с меткой noise_master_texture_weather_wet
                                if sub_node.type == 'TEX_NOISE' and sub_node.label == "noise_master_texture_weather_wet":
                                    # Устанавливаем значение W (inputs[1])
                                    if len(sub_node.inputs) > 1 and hasattr(sub_node.inputs[1], "default_value"):
                                        sub_node.inputs[1].default_value = seed
                                        print(f"[DEBUG] Updated seed (W) for node {sub_node.name} in material {mat.name} to {seed}")
    '''
# Функция для пересчета температуры
def convert_temperature(value, unit):
   
    if unit == 'FAHRENHEIT':
        return value * 1.8 + 32
    elif unit == 'CELSIUS':
        return (value - 32) / 1.8
    return value

class OBJECT_OT_ToggleWeatherFXVisibility(bpy.types.Operator):
    """Toggle visibility of all objects containing '_weather_fx' in their name"""
    bl_idname = "object.toggle_weather_fx_visibility"
    bl_label = "Toggle Weather FX Visibility"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Поиск всех объектов с '_weather_fx' в названии
        weather_fx_objects = [obj for obj in context.scene.objects if "_weather_fx" in obj.name]

        if not weather_fx_objects:
            self.report({'WARNING'}, "No objects with '_weather_fx' found.")
            return {'CANCELLED'}

        # Определение текущего состояния на основе первого найденного объекта
        first_obj = weather_fx_objects[0]
        currently_hidden = first_obj.hide_viewport

        # Новое состояние видимости
        new_visibility = not currently_hidden

        # Переключение видимости для всех найденных объектов
        for obj in weather_fx_objects:
            obj.hide_viewport = new_visibility

        # Отчет об изменении
        state = "hidden" if new_visibility else "visible"
        self.report({'INFO'}, f"Weather FX objects are now {state}.")

        return {'FINISHED'}

class OBJECT_OT_ToggleWeatherSplashesFXVisibility(bpy.types.Operator):
    """Toggle visibility of all objects containing 'weather_splashes_fx' in their name"""
    bl_idname = "object.toggle_weather_splashes_fx_visibility"
    bl_label = "Toggle Weather Splashes FX Visibility"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Find all objects with 'weather_splashes_fx' in their name
        splashes_fx_objects = [obj for obj in context.scene.objects if "weather_splashes_fx" in obj.name]

        if not splashes_fx_objects:
            self.report({'WARNING'}, "No objects with 'weather_splashes_fx' found.")
            return {'CANCELLED'}

        # Determine current visibility state based on the first object
        first_obj = splashes_fx_objects[0]
        currently_hidden = first_obj.hide_viewport

        # Toggle visibility
        new_visibility = not currently_hidden

        for obj in splashes_fx_objects:
            obj.hide_viewport = new_visibility
            obj.hide_render = new_visibility

        # Report state
        state = "hidden" if new_visibility else "visible"
        self.report({'INFO'}, f"Weather splashes FX objects are now {state}.")

        return {'FINISHED'}

def handle_delete_on_hit_snow_fx(scene):
    """Handles toggling of boolean nodes labeled 'delete_on_hit_snow_fx'."""
    if scene.delete_on_hit_snow_fx:
        for obj in scene.objects:
            if "_weather_fx" in obj.name:
                for modifier in obj.modifiers:
                    if modifier.type == 'NODES' and modifier.node_group:
                        for node in modifier.node_group.nodes:
                            if node.label == "delete_on_hit_snow_fx" and node.type == 'BOOLEAN':
                                node.boolean = False
                                print(f"Updated 'Boolean' node on object: {obj.name}")



def update_boolean_nodes_by_label(label, value):
   
    for obj in bpy.context.scene.objects:
        if "_weather_fx" in obj.name:  # Проверяем, что имя объекта содержит '_weather_fx'
            for modifier in obj.modifiers:
                if modifier.type == 'NODES' and modifier.node_group:
                    for node in modifier.node_group.nodes:
                        if node.type == 'BOOLEAN' and node.label == label:  # Ищем ноды с меткой
                            node.boolean = value
                            print(f"Updated 'Boolean' node '{node.name}' in object '{obj.name}' to {value}")

def snow_age(self, context):
    # Текущее значение свойства
    value = context.scene.snow_age
    # Вызываем универсальную функцию
    update_all_nodes_by_label("snow_age", value)
def rain_age(self, context):
    # Текущее значение свойства
    value = context.scene.rain_age
    # Вызываем универсальную функцию
    update_all_nodes_by_label("rain_age", value)    
def snow_size(self, context):
    # Текущее значение свойства
    value = context.scene.snow_size
    # Вызываем универсальную функцию
    update_all_nodes_by_label("snow_size", value)
def update_domain_scale(self, context):
    # Текущее значение свойства
    value = context.scene.domain_scale
    # Вызываем универсальную функцию
    update_all_nodes_by_label("domain_scale", value)
def update_snow_weight(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.snow_weight
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("snow_weight", value)
def update_lighting(self, context):
    # Берём текущее значение lighting
    value = context.scene.lighting
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("lighting", value)    
def update_clouds_weight(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.clouds_weight
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("clouds_weight", value)
def update_lock_clouds_pos(self, context):
    value = context.scene.lock_clouds_pos
    update_all_nodes_by_label("lock_clouds_pos", value)    
def update_toggle_fast_clouds(self, context):
    value = context.scene.toggle_fast_clouds
    update_all_nodes_by_label("is_fast_clouds", value)    
def update_disable_realize(self, context):
    value = context.scene.disable_realize
    update_all_nodes_by_label("disable_realize", value)    
def update_clouds_1_layer(self, context):
    
    value = context.scene.clouds_1_layer  # Текущее значение FloatProperty
    update_all_nodes_by_label("clouds_1_layer", value)
def update_clouds_1_layer_toggle(self, context):
    
    context.scene.clouds_1_layer = 1.0 if context.scene.clouds_1_layer_toggle else 0.0
    update_clouds_1_layer(self, context)  # Вызываем обновление    
def update_clouds_2_layer(self, context):
    
    value = context.scene.clouds_2_layer  # Текущее значение FloatProperty
    update_all_nodes_by_label("clouds_2_layer", value)
def update_clouds_2_layer_toggle(self, context):
    
    context.scene.clouds_2_layer = 1.0 if context.scene.clouds_2_layer_toggle else 0.0
    update_clouds_2_layer(self, context)  # Вызываем обновление        

def update_precipitation_angle_wfx(self, context):
    
    value = context.scene.precipitation_angle_wfx  # Текущее значение FloatProperty
    update_all_nodes_by_label("precipitation_angle_wfx", value)



def update_show_rain_domain(self, context):
    
    value = context.scene.show_rain_domain  # Текущее значение FloatProperty
    update_all_nodes_by_label("show_rain_domain", value)
def update_show_rain_domain_toggle(self, context):
    
    context.scene.show_rain_domain = 0.0 if context.scene.show_rain_domain else 1.0
    update_show_rain_domain(self, context)  # Вызываем обновление   

#show_rain_wind_arrow_toggle
def update_show_rain_wind_arrow(self, context):
    
    value = context.scene.show_rain_wind_arrow  # Текущее значение FloatProperty
    update_all_nodes_by_label("show_rain_wind_arrow", value)

def update_show_rain_wind_arrow_toggle(self, context):
    
    context.scene.show_rain_wind_arrow = 0.0 if context.scene.show_rain_wind_arrow else 1.0
    update_show_rain_wind_arrow(self, context)  # Вызываем обновление   
    
#noise_mist

def update_noise_mist(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.noise_mist
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("noise_mist", value)

#mist_turbulence

def mist_turbulence(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.mist_turbulence
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("mist_turbulence", value)
#mist_height
def mist_height(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.mist_height
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("mist_height", value)

#emissive_noisy_mist
def emissive_noisy_mist(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.emissive_noisy_mist
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("emissive_noisy_mist", value)    
def cloudy_light(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.cloudy_light
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("cloudy_light", value)  
def cloudy_light_2(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.cloudy_light_2
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("cloudy_light_2", value)   
#sun_pos
def sun_pos(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.sun_pos
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("sun_pos", value)   
#sun_rot    
def sun_rot(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.sun_rot
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("sun_rot", value)  
def sun_size(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.sun_size
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("sun_size", value)  
def sun_intensity(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.sun_intensity
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("sun_intensity", value)  
def ozone_wfx(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.ozone_wfx
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("ozone_wfx", value)      
def wind_strength_multiplier(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.wind_strength_multiplier
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("wind_strength_multiplier", value) 
    #unlock_rain_pos
#def unlock_rain_pos(self, context):
    # Берём текущее значение snow_weight
    #value = context.scene.unlock_rain_pos
    # Вызываем нашу универсальную функцию
    #update_all_nodes_by_label("unlock_rain_pos", value)  
class OBJECT_OT_EnableDeleteOnHitSnowFX(bpy.types.Operator):
    """Enable 'Float' nodes with label 'delete_on_hit_snow_fx' (set value to 1.0)"""
    bl_idname = "object.enable_delete_on_hit_snow_fx"
    bl_label = "Enable Delete On Hit Snow FX"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        updated = False
        for obj in context.scene.objects:
            if "_weather_fx" in obj.name:  # Проверяем имя объекта
                for modifier in obj.modifiers:
                    if modifier.type == 'NODES' and modifier.node_group:
                        for node in modifier.node_group.nodes:
                            if node.label == "delete_on_hit_snow_fx" and node.type == 'VALUE':  # Ищем нужную ноду
                                node.outputs[0].default_value = 1.0  # Устанавливаем значение
                                updated = True
                                self.report({'INFO'}, f"Enabled Float node in object: {obj.name}")
        if not updated:
            self.report({'WARNING'}, "No matching nodes found.")
        return {'FINISHED'}
def update_camera_culling_clouds(self, context):
    value = context.scene.camera_culling_clouds
    # Call your universal function to update all nodes with the label "camera_culling_clouds"
    update_all_nodes_by_label("camera_culling_clouds", value)
#rain_weight
def clouds_scale(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.clouds_scale
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("clouds_scale", value)    
def rain_weight(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.rain_weight
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("rain_weight", value)  
#seed_master_clouds    
def seed_master_clouds(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.seed_master_clouds
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("seed_master_clouds", value) 
def master_scale_shader(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.master_scale_shader
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("master_scale_shader", value) 


def horizon_height(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.horizon_height
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("horizon_height", value) 
    
def horizon_density(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.horizon_density
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("horizon_density", value) 
def horizon_distance(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.horizon_distance
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("horizon_distance", value) 



class OBJECT_OT_DisableDeleteOnHitSnowFX(bpy.types.Operator):
    """Disable 'Float' nodes with label 'delete_on_hit_snow_fx' (set value to 0.0)"""
    bl_idname = "object.disable_delete_on_hit_snow_fx"
    bl_label = "Disable Delete On Hit Snow FX"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        updated = False
        for obj in context.scene.objects:
            if "_weather_fx" in obj.name:  # Проверяем имя объекта
                for modifier in obj.modifiers:
                    if modifier.type == 'NODES' and modifier.node_group:
                        for node in modifier.node_group.nodes:
                            if node.label == "delete_on_hit_snow_fx" and node.type == 'VALUE':  # Ищем нужную ноду
                                node.outputs[0].default_value = 0.0  # Устанавливаем значение
                                updated = True
                                self.report({'INFO'}, f"Disabled Float node in object: {obj.name}")
        if not updated:
            self.report({'WARNING'}, "No matching nodes found.")
        return {'FINISHED'}
class OBJECT_OT_ToggleWind(bpy.types.Operator):
    """Toggle the Wind value between 0.0 and 1.0"""
    bl_idname = "object.toggle_wind"
    bl_label = "Enable/Disable Wind"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        if context.scene.windy == 0.0:
            context.scene.windy = 1.0
            self.report({'INFO'}, "Wind Enabled")
        else:
            context.scene.windy = 0.0
            self.report({'INFO'}, "Wind Disabled")

        return {'FINISHED'}
class OBJECT_OT_ToggleFastClouds(bpy.types.Operator):
    """Toggle the Toggle Fast Clouds value between 0.0 and 1.0"""
    bl_idname = "object.toggle_fast_clouds"
    bl_label = "Enable/Disable Fast Clouds"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        if context.scene.toggle_fast_clouds == 0.0:
            context.scene.toggle_fast_clouds = 1.0
            self.report({'INFO'}, "Fast Clouds Enabled")
        else:
            context.scene.toggle_fast_clouds = 0.0
            self.report({'INFO'}, "Fast Clouds Disabled")

        return {'FINISHED'}        
class OBJECT_OT_ToggleDisableRealize(bpy.types.Operator):
    """Toggle the Toggle disable_realize value between 0.0 and 1.0"""
    bl_idname = "object.disable_realize"
    bl_label = "Enable/Disable Fast Clouds"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        if context.scene.disable_realize == 0.0:
            context.scene.disable_realize = 1.0
            self.report({'INFO'}, "disable_realize Enabled")
        else:
            context.scene.disable_realize = 0.0
            self.report({'INFO'}, "disable_realize Disabled")

        return {'FINISHED'} 
class OBJECT_OT_Toggle_Lock_Clouds(bpy.types.Operator):
    """Toggle the Wind value between 0.0 and 1.0"""
    bl_idname = "object.toggle_lock_clouds"
    bl_label = "Enable/Disable Clouds Lock"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        if context.scene.lock_clouds_pos == 0.0:
            context.scene.lock_clouds_pos = 1.0
            self.report({'INFO'}, "Lock Enabled")
        else:
            context.scene.lock_clouds_pos = 0.0
            self.report({'INFO'}, "Lock Disabled")

        return {'FINISHED'}
class OBJECT_OT_BakeClouds(bpy.types.Operator):
    """Bake Clouds on the object with '3D Clouds_Physical_Weather' in its name 
       and geometry nodes modifier containing 'Clouds_Physical_Weather'."""
    bl_idname = "object.bake_clouds"
    bl_label = "Bake Clouds"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        found_obj = None
        found_mod = None
        
        # Ищем объект с "3D Clouds_Physical_Weather" в имени
        for obj in bpy.context.scene.objects:
            if "3D Clouds_Physical_Weather" in obj.name:
                # Среди его модификаторов ищем геонод-модификатор, содержащий "Clouds_Physical_Weather"
                for mod in obj.modifiers:
                    if mod.type == 'NODES' and ("Clouds_Physical_Weather" in mod.name):
                        found_obj = obj
                        found_mod = mod
                        break
                if found_obj and found_mod:
                    break

        if not found_obj or not found_mod:
            self.report(
                {'WARNING'}, 
                "No '3D Clouds_Physical_Weather' Or modifier."
            )
            return {'CANCELLED'}

        # Делаем найденный объект активным
        bpy.context.view_layer.objects.active = found_obj

        # Вызываем оператор bake. 
        # Обратите внимание, что 'modifier_name' передаём то, что реально совпадает с именем модификатора.
        # Если всегда нужно использовать конкретно "GeometryNodes", то укажите modifier_name="GeometryNodes"
        # Но в примере используем found_mod.name
        bpy.ops.object.geometry_node_bake_single(
            session_uid=344, 
            modifier_name=found_mod.name,
            bake_id=1161189638
        )

        self.report({'INFO'}, f"Baked Clouds for {found_obj.name}, modifier '{found_mod.name}'")
        return {'FINISHED'}
class OBJECT_OT_DeleteBakeClouds(bpy.types.Operator):
    """Delete Bake for Clouds on the object with '3D Clouds_Physical_Weather' in its name."""
    bl_idname = "object.delete_bake_clouds"
    bl_label = "Delete Bake Clouds"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        found_obj = None
        found_mod = None
        
        # Ищем объект с "3D Clouds_Physical_Weather" в имени
        for obj in bpy.context.scene.objects:
            if "3D Clouds_Physical_Weather" in obj.name:
                # Среди его модификаторов ищем геонод-модификатор, содержащий "Clouds_Physical_Weather"
                for mod in obj.modifiers:
                    if mod.type == 'NODES' and ("Clouds_Physical_Weather" in mod.name):
                        found_obj = obj
                        found_mod = mod
                        break
                if found_obj and found_mod:
                    break

        if not found_obj or not found_mod:
            self.report(
                {'WARNING'}, 
                "No '3D Clouds_Physical_Weather' or modifier 'Clouds_Physical_Weather'."
            )
            return {'CANCELLED'}

        # Делаем найденный объект активным
        bpy.context.view_layer.objects.active = found_obj

        # Вызываем оператор delete bake.
        bpy.ops.object.geometry_node_bake_delete_single(
            session_uid=344,
            modifier_name=found_mod.name,
            bake_id=1161189638
        )

        self.report({'INFO'}, f"Deleted Bake Clouds for {found_obj.name}, modifier '{found_mod.name}'")
        return {'FINISHED'}
def update_all_rgb_nodes_by_label(label, color):
    
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':
            # --- Geometry Nodes (модификаторы) ---
            for modifier in obj.modifiers:
                if modifier.type == 'NODES' and modifier.node_group:
                    for node in modifier.node_group.nodes:
                        if node.type == 'RGB' and node.label == label:
                            # node.outputs[0].default_value это (r, g, b, 1)
                            node.outputs[0].default_value = (color[0], color[1], color[2], 1.0)

            # --- Shader Nodes (материалы) ---
            for mat in obj.data.materials:
                if mat and mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == 'RGB' and node.label == label:
                            node.outputs[0].default_value = (color[0], color[1], color[2], 1.0)

def update_mist_color(self, context):
  
    color = context.scene.mist_color
    update_all_rgb_nodes_by_label("mist_color", color)   
def update_mist_color_main(self, context):
 
    color = context.scene.mist_color_main
    update_all_rgb_nodes_by_label("mist_color_main", color)      



class OBJECT_OT_SetBakeModeAnimation_clouds(bpy.types.Operator):
    """Set the bake mode to Animation"""
    bl_idname = "object.set_bake_mode_animation_clouds"
    bl_label = "Set Bake Mode: Animation"

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.modifiers.get("py_cable_gen_self_obj") is not None

    def execute(self, context):
        obj = context.object
        modifier = obj.modifiers.get("py_cable_gen_self_obj")

        if modifier:
            for bake in modifier.bakes:
                if bake.node.label == "py_baker":
                    bake.bake_mode = 'ANIMATION'
                    self.report({'INFO'}, "Bake mode set to Animation")
                    break
            else:
                self.report({'ERROR'}, "py_baker node not found")
                return {'CANCELLED'}
        else:
            self.report({'ERROR'}, "Modifier 'py_cable_gen_self_obj' not found")
            return {'CANCELLED'}

        return {'FINISHED'}

class OBJECT_OT_SetBakeModeStill_clouds(bpy.types.Operator):
    """Set the bake mode to Still"""
    bl_idname = "object.set_bake_mode_still_clouds"
    bl_label = "Set Bake Mode: Still"

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.modifiers.get("py_cable_gen_self_obj") is not None

    def execute(self, context):
        obj = context.object
        modifier = obj.modifiers.get("py_cable_gen_self_obj")

        if modifier:
            for bake in modifier.bakes:
                if bake.node.label == "py_baker":
                    bake.bake_mode = 'STILL'
                    self.report({'INFO'}, "Bake mode set to Still")
                    break
            else:
                self.report({'ERROR'}, "py_baker node not found")
                return {'CANCELLED'}
        else:
            self.report({'ERROR'}, "Modifier 'py_cable_gen_self_obj' not found")
            return {'CANCELLED'}

        return {'FINISHED'}

class OBJECT_OT_ShowBakingStatus_clouds(bpy.types.Operator):
    """Display Baking Status"""
    bl_idname = "object.show_baking_status_clouds"
    bl_label = "Baking"

    def execute(self, context):
        wm = context.window_manager
        wm.progress_begin(0, 100)
        wm.progress_update(50)  # Just to simulate some progress
        self.report({'INFO'}, "Baking...")

        # Create a modal timer to delay the closing of the popup
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type in {'ESC', 'RIGHTMOUSE'}:  # Handle cancellation
            self.cancel(context)
            return {'CANCELLED'}
        if context.scene.get('bake_complete'):  # Check if baking is complete
            self.finish_baking(context)
            return {'FINISHED'}
        return {'PASS_THROUGH'}

    def finish_baking(self, context):
        wm = context.window_manager
        wm.progress_end()
        self.report({'INFO'}, "Baking Completed")
        context.scene['bake_complete'] = False

    def cancel(self, context):
        wm = context.window_manager
        wm.progress_end()
        self.report({'INFO'}, "Baking Cancelled")

def show_baking_status():
    bpy.ops.object.show_baking_status()

# Integration with baking operator
class OBJECT_OT_BakeCableSimulation_clouds(bpy.types.Operator):
    """Bake the simulation for the cable"""
    bl_idname = "object.bake_cable_simulation_clouds"
    bl_label = "Bake Cable Simulation"

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.modifiers.get("py_cable_gen_self_obj") is not None

    def execute(self, context):
        obj = context.object
        modifier = obj.modifiers.get("py_cable_gen_self_obj")

        # Поиск ноды запекания (Bake Node)
        bake_node = None
        for b in modifier.bakes:
            if b.node.name == "Bake":
                bake_node = b
                break

        if bake_node:
            show_baking_status()  # Show baking status window
            # Выполнение запекания
            bpy.ops.object.geometry_node_bake_single(
                session_uid=bake_node.id_data.session_uid,
                modifier_name="py_cable_gen_self_obj",
                bake_id=bake_node.bake_id
            )
            context.scene['bake_complete'] = True  # Mark baking as complete
            self.report({'INFO'}, "Baking completed successfully.")
        else:
            self.report({'ERROR'}, "Bake node not found.")
            return {'CANCELLED'}

        return {'FINISHED'}

class OBJECT_OT_DeleteCableBake_clouds(bpy.types.Operator):
    """Delete the bake for the cable"""
    bl_idname = "object.delete_cable_bake_clouds"
    bl_label = "Delete Cable Bake"

    @classmethod
    def poll(cls, context):
        return context.object is not None and context.object.modifiers.get("py_cable_gen_self_obj") is not None

    def execute(self, context):
        obj = context.object
        modifier = obj.modifiers.get("py_cable_gen_self_obj")

        # Поиск ноды запекания (Bake Node)
        bake_node = None
        for b in modifier.bakes:
            if b.node.name == "Bake":
                bake_node = b
                break

        if bake_node:
            # Выполнение удаления запекания
            bpy.ops.object.geometry_node_bake_delete_single(
                session_uid=bake_node.id_data.session_uid,
                modifier_name="py_cable_gen_self_obj",
                bake_id=bake_node.bake_id
            )
            self.report({'INFO'}, "Bake deleted successfully.")
        else:
            self.report({'ERROR'}, "Bake node not found.")
            return {'CANCELLED'}

        return {'FINISHED'}

def update_sky_world(self, context):
   
    scene = context.scene
    if scene.sky_world:
        scene.world = scene.sky_world

def update_use_custom_sky(self, context):
    
    if self.use_custom_sky:
        print("Use Custom Sky = True")
    else:
        print("Use Custom Sky = False")

class SceneProperties(bpy.types.PropertyGroup):
    use_custom_sky: bpy.props.BoolProperty(
        name="Use Custom Sky",
        description="Use a custom world sky setup",
        default=False,
        update=update_use_custom_sky
    )
    sky_world: bpy.props.PointerProperty(
        name="Sky World",
        description="Select a World to use as sky",
        type=bpy.types.World,
        update=update_sky_world
    )
class OBJECT_OT_UseCustomSky(bpy.types.Operator):
   
    bl_idname = "object.use_custom_sky"
    bl_label = "Use Custom Sky"

    def execute(self, context):
        context.scene.my_props.use_custom_sky = True
        return {'FINISHED'}

class OBJECT_OT_UseBuiltInSky(bpy.types.Operator):
   
    bl_idname = "object.use_builtin_sky"
    bl_label = "Use Built-in Sky System"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        world_name = "weather_fx_world_basic"
        world = bpy.data.worlds.get(world_name)

        # Если мир отсутствует, загружаем его из source.blend
        if not world:
            addon_directory = os.path.dirname(__file__)
            source_blend_path = os.path.join(addon_directory, "source.blend")

            if not os.path.exists(source_blend_path):
                self.report({'ERROR'}, f"File '{source_blend_path}' not found.")
                return {'CANCELLED'}

            with bpy.data.libraries.load(source_blend_path, link=False) as (data_from, data_to):
                if world_name in data_from.worlds:
                    data_to.worlds.append(world_name)
                else:
                    self.report({'ERROR'}, f"'{world_name}' not found in source.blend.")
                    return {'CANCELLED'}

            # Проверяем, добавился ли мир
            world = bpy.data.worlds.get(world_name)
            if not world:
                self.report({'ERROR'}, "Failed to import the Built-in Sky System.")
                return {'CANCELLED'}

        # Применяем мир к сцене
        context.scene.world = world

        # Выключаем кастомное небо
        if hasattr(context.scene, "my_props"):
            context.scene.my_props.use_custom_sky = False  

        self.report({'INFO'}, f"Applied Built-in Sky System: '{world_name}'")
        print(f"Applied Built-in Sky System: '{world_name}'")

        return {'FINISHED'}

class OBJECT_OT_ApplySelectedSkyWorld(bpy.types.Operator):
    
    bl_idname = "object.apply_selected_sky_world"
    bl_label = "Apply Selected World"

    def execute(self, context):
        scene = context.scene
        props = scene.my_props

        if props.sky_world:
            scene.world = props.sky_world
            self.report({'INFO'}, f"Applied World: '{props.sky_world.name}' to the scene.")
        else:
            self.report({'WARNING'}, "No world selected.")
        return {'FINISHED'}
class SCENE_OT_toggle_overcast(bpy.types.Operator):
    """Toggle overcast_is_controlled_by_rain between 0 and 1"""
    bl_idname = "scene.toggle_overcast"
    bl_label = "Toggle Overcast"

    def execute(self, context):
        scene = context.scene
        current_value = scene.overcast_is_controlled_by_rain
        scene.overcast_is_controlled_by_rain = 1.0 if current_value == 0.0 else 0.0
        return {'FINISHED'}
class SCENE_OT_toggle_clouds_mode(bpy.types.Operator):
    bl_idname = "scene.toggle_clouds_mode"
    bl_label = "Toggle Clouds Mode"

    def execute(self, context):
        scene = context.scene

        # Пытаемся найти объект, в имени которого содержится "Additional Cloud Layer [PRO]"
        obj = None
        for ob in scene.objects:
            if "Additional Cloud Layer [PRO]" in ob.name:
                obj = ob
                break

        # Если сейчас FAST, переключаем на PRO
        if scene.clouds_mode == 'FAST':
            scene.clouds_mode = 'PRO'
            scene.clouds_1_layer_toggle = False  # Ранее было 0.0
            scene.clouds_2_layer_toggle = False  # Ранее было 0.0

            # Если объект найден — делаем его видимым во вьюпорте и рендере
            if obj:
                obj.hide_viewport = False
                obj.hide_render = False
        else:
            # Иначе переключаем обратно на FAST
            scene.clouds_mode = 'FAST'
            scene.clouds_1_layer_toggle = True   # Ранее было 1.0
            scene.clouds_2_layer_toggle = True   # Ранее было 1.0

            # Если объект найден — скрываем его во вьюпорте и рендере
            if obj:
                obj.hide_viewport = True
                obj.hide_render = True

        return {'FINISHED'}
def update_clouds_mode(context):
    
    scene = context.scene
    if scene.clouds_mode == 'PRO':
        # Устанавливаем облачные слои в 0.0 при переключении на Pro
        scene.clouds_1_layer_toggle = 0.0
        scene.clouds_2_layer_toggle = 0.0
def compute_time_from_sun_pos(sun_pos):
    """
    
    """
    # Преобразуем радианы в градусы
    sun_pos_deg = degrees(sun_pos)
    
    # Нормализуем угол до 0-360°
    sun_pos_deg = sun_pos_deg % 360.0
    
    # Рассчитываем время на основе угла
    # 0° соответствует 6:00 AM, каждые 15° добавляют 1 час
    # (360° / 24 часов) = 15° на час
    time_in_hours = 6 + (sun_pos_deg / 15.0)
    
    # Корректируем время в пределах 0-24
    time_in_hours = time_in_hours % 24.0
    
    # Разбиваем время на часы и минуты
    hours = int(time_in_hours)
    minutes = int((time_in_hours - hours) * 60)
    
    # Форматируем время в строку
    current_time = f"{hours:02}:{minutes:02}"
    
    return current_time
def overcast_is_controlled_by_rain(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.overcast_is_controlled_by_rain
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("overcast_is_controlled_by_rain", value) 
#overcast_sky_manual
def overcast_sky_manual(self, context):
    # Берём текущее значение snow_weight
    value = context.scene.overcast_sky_manual
    # Вызываем нашу универсальную функцию
    update_all_nodes_by_label("overcast_sky_manual", value)
def connect_clouds_volume(from_label: str) -> None:
    
    import bpy

    # 1) Находим объект
    obj = None
    for ob in bpy.context.scene.objects:
        if "Additional Cloud Layer [PRO]" in ob.name:
            obj = ob
            break
    if not obj:
        print("no object found 'Additional Cloud Layer [PRO]'.")
        return

    # 2) Берём материал (берём первый в списке, если он есть)
    if not obj.data.materials:
        print(f"Object '{obj.name}' has no MATERIAAALS!")
        return
    mat = obj.data.materials[0]
    if not mat.use_nodes or not mat.node_tree:
        print(f"Material '{mat.name}' doesnt have NOOOODES!")
        return

    node_tree = mat.node_tree

    # 3) Ищем ноду-цель (label = 'cloud_layers_target_weather')
    target_node = None
    for nd in node_tree.nodes:
        if nd.label == "cloud_layers_target_weather":
            target_node = nd
            break
    if not target_node:
        print("No node с label='cloud_layers_target_weather'.")
        return

    # 4) Ищем ноду-источник (label = from_label)
    source_node = None
    for nd in node_tree.nodes:
        if nd.label == from_label:
            source_node = nd
            break
    if not source_node:
        print(f"No Node label='{from_label}'.")
        return

    # 5) Проверяем, есть ли такие сокеты: source_node.outputs["Volume"], target_node.inputs["Volume"]
    if "Volume" not in source_node.outputs:
        print(f"'{source_node.name}' no Volume.")
        return
    if "Volume" not in target_node.inputs:
        print(f"'{target_node.name}' no Volume.")
        return

    # 6) Удаляем существующие линки из target_node.inputs["Volume"]
    links = node_tree.links
    volume_input = target_node.inputs["Volume"]
    while volume_input.links:
        link = volume_input.links[0]
        links.remove(link)

    # 7) Создаём новый линк
    links.new(source_node.outputs["Volume"], target_node.inputs["Volume"])
    print(f"Connected from '{source_node.label}' to '{target_node.label}'.")

    # 8) Ищем Value-ноду с label='cloud_layer_thickness' и задаём нужное значение
    thickness_node = None
    for nd in node_tree.nodes:
        if nd.type == 'VALUE' and nd.label == "cloud_layer_thickness":
            thickness_node = nd
            break
    if not thickness_node:
        print("Not Found Value-node w/ label='cloud_layer_thickness'.")
        return

    # Определяем значение в зависимости от from_label
    if from_label == "small_clouds":
        new_value = 10.0
    elif from_label == "stormy_clouds":
        new_value = 5.0
    elif from_label == "gravity_waves":
        new_value = 0.4
    elif from_label == "airplane_trails":
        new_value = 0.1
    
    elif from_label == "overcast_heavy":
        new_value = 0.49
    elif from_label == "fluffy_clouds":
        new_value = 1.06
    elif from_label == "dark_overcast_clouds":
        new_value = 2.1
        
    elif from_label == "dusty_smog":
        new_value = 2.1
    elif from_label == "dark_heavy_clouds":
        new_value = 2.1
    elif from_label == "light_big_clouds":
        new_value = 1.1    
    
    else:
        # во всех иных случаях
        new_value = 1.0

    # Устанавливаем значение
    thickness_node.outputs[0].default_value = new_value
    print(f"Set cloud_layer_thickness = {new_value} for '{from_label}'")
class SCENE_OT_Setovercast_heavy(bpy.types.Operator):
   
    bl_idname = "scene.set_overcast_heavy"
    bl_label = "Set overcast_heavy"

    def execute(self, context):
        connect_clouds_volume("overcast_heavy")
        return {'FINISHED'}
class SCENE_OT_Setfluffy_clouds(bpy.types.Operator):
   
    bl_idname = "scene.set_fluffy_clouds"
    bl_label = "Set fluffy_clouds"

    def execute(self, context):
        connect_clouds_volume("fluffy_clouds")
        return {'FINISHED'} 
class SCENE_OT_Setdark_overcast_clouds(bpy.types.Operator):
   
    bl_idname = "scene.set_dark_overcast_clouds"
    bl_label = "Set dark_overcast_clouds"

    def execute(self, context):
        connect_clouds_volume("dark_overcast_clouds")
        return {'FINISHED'}    
class SCENE_OT_Setdusty_smog(bpy.types.Operator):
    
    bl_idname = "scene.set_dusty_smog"
    bl_label = "Set dusty_smog"

    def execute(self, context):
        connect_clouds_volume("dusty_smog")
        return {'FINISHED'}    
class SCENE_OT_Setdark_heavy_clouds(bpy.types.Operator):
  
    bl_idname = "scene.set_dark_heavy_clouds"
    bl_label = "Set dark_heavy_clouds"

    def execute(self, context):
        connect_clouds_volume("dark_heavy_clouds")
        return {'FINISHED'}   
class SCENE_OT_Setlight_big_clouds(bpy.types.Operator):
  
    bl_idname = "scene.set_light_big_clouds"
    bl_label = "Set light_big_clouds"

    def execute(self, context):
        connect_clouds_volume("light_big_clouds")
        return {'FINISHED'}     
class SCENE_OT_SetDetailedSky(bpy.types.Operator):
    
    bl_idname = "scene.set_detailed_sky"
    bl_label = "Set Detailed Sky"

    def execute(self, context):
        connect_clouds_volume("detailed_sky")
        return {'FINISHED'}

class SCENE_OT_SetSmallClouds(bpy.types.Operator):
 
    bl_idname = "scene.set_small_clouds"
    bl_label = "Set Small Clouds"

    def execute(self, context):
        connect_clouds_volume("small_clouds")
        return {'FINISHED'}

class SCENE_OT_SetStormyClouds(bpy.types.Operator):
   
    bl_idname = "scene.set_stormy_clouds"
    bl_label = "Set Stormy Clouds"

    def execute(self, context):
        connect_clouds_volume("stormy_clouds")
        return {'FINISHED'}

class SCENE_OT_SetSimpleClouds(bpy.types.Operator):
   
    bl_idname = "scene.set_simple_clouds"
    bl_label = "Set Simple Clouds"

    def execute(self, context):
        connect_clouds_volume("simple_clouds")
        return {'FINISHED'}

class SCENE_OT_SetGravityWaves(bpy.types.Operator):
    
    bl_idname = "scene.set_gravity_waves"
    bl_label = "Set Gravity Waves"

    def execute(self, context):
        connect_clouds_volume("gravity_waves")
        return {'FINISHED'}

class SCENE_OT_SetAirplaneTrails(bpy.types.Operator):
   
    bl_idname = "scene.set_airplane_trails"
    bl_label = "Set Airplane Trails"

    def execute(self, context):
        connect_clouds_volume("airplane_trails")
        
        return {'FINISHED'}
class SCENE_OT_FixBlackArtifacts(bpy.types.Operator):
    """Toggle the display of Transparent Max Bounces setting to fix black artifacts"""
    bl_idname = "scene.fix_black_artifacts"
    bl_label = "Black Artifacts - how to fix?"

    def execute(self, context):
        scene = context.scene
        # Переключаем булевое свойство
        scene.show_black_artifacts_msg = not scene.show_black_artifacts_msg
        return {'FINISHED'}
class OBJECT_OT_ToggleUnlockRainPos(bpy.types.Operator):
    """Shows more settings for rain/snow"""
    bl_idname = "object.toggle_unlock_rain_pos"
    bl_label = "Show More Rain Settings"

    def execute(self, context):
        scene = context.scene
        # Если текущее значение 0, ставим 1. Если 1, ставим 0.
        scene.unlock_rain_pos = 1.0 if scene.unlock_rain_pos == 0.0 else 0.0
        return {'FINISHED'}
class OBJECT_OT_toggle_camera_culling(bpy.types.Operator):
    """Toggle Camera Culling Clouds"""
    bl_idname = "object.toggle_camera_culling"
    bl_label = "Toggle Camera Culling"

    def execute(self, context):
        scene = context.scene

        # Toggle the boolean property
        scene.camera_culling_toggle = not scene.camera_culling_toggle

        # Set the float property based on the toggle
        if scene.camera_culling_toggle:
            scene.camera_culling_clouds = 1.0
        else:
            scene.camera_culling_clouds = 0.0

        return {'FINISHED'}
class OBJECT_OT_hide_rain_viewport(bpy.types.Operator):
    bl_idname = "object.hide_rain_viewport"
    bl_label = "Hide Rain in Viewport"
    
    def execute(self, context):
        for obj in context.scene.objects:
            if "Rain+ _weather_fx" in obj.name:
                obj.hide_viewport = not obj.hide_viewport
        return {'FINISHED'}
    
    def draw(self, context):
        for obj in context.scene.objects:
            if "Rain+ _weather_fx" in obj.name:
                if obj.hide_viewport:
                    self.icon = 'HIDE_ON'
                else:
                    self.icon = 'HIDE_OFF'
                break
        else:
            self.icon = 'QUESTION'


class OBJECT_OT_hide_rain_render(bpy.types.Operator):
    bl_idname = "object.hide_rain_render"
    bl_label = "Hide Rain in Render"
    
    def execute(self, context):
        for obj in context.scene.objects:
            if "Rain+ _weather_fx" in obj.name:
                obj.hide_render = not obj.hide_render
        return {'FINISHED'}
    
    def draw(self, context):
        for obj in context.scene.objects:
            if "Rain+ _weather_fx" in obj.name:
                if obj.hide_render:
                    self.icon = 'RESTRICT_RENDER_ON'
                else:
                    self.icon = 'RESTRICT_RENDER_OFF'
                break
        else:
            self.icon = 'QUESTION'

############
class OBJECT_OT_toggle_precipitation_camera_culling(bpy.types.Operator):
    """Toggle Camera Culling Rain"""
    bl_idname = "object.precipitation_camera_culling"
    bl_label = "Toggle Camera Culling"

    def execute(self, context):
        scene = context.scene

        # Toggle the boolean property
        scene.precipitation_camera_culling_toggle = not scene.precipitation_camera_culling_toggle

        # Set the float property based on the toggle
        if scene.precipitation_camera_culling_toggle:
            scene.precipitation_camera_culling = 1.0
        else:
            scene.precipitation_camera_culling = 0.0

        return {'FINISHED'}


def precipitation_camera_culling(self, context):
    value = context.scene.precipitation_camera_culling
    # Call your universal function to update all nodes with the label "camera_culling_clouds"
    update_all_nodes_by_label("precipitation_camera_culling", value)
########
# Создание словаря для пресетов
weather_presets = {
    "windy": {
        "sun_rot": 1.0,
        "wetness": 1.0,
        "snow": 0.0,
        "mist": 0.0
    },
    "cloudy": {
        "sun_rot": 0.0,
        "wetness": 0.0,
        "snow": 1.0,
        "mist": 1.0
    },
    "rainy": {
        "sun_rot": 0.5,
        "wetness": 1.0,
        "snow": 0.0,
        "mist": 0.8
    },
    "sunny": {
        "sun_rot": 0.0,
        "wetness": 0.0,
        "snow": 0.0,
        "mist": 0.0
    },
    "hot": {
        "temperature": 50.0,
        "wetness": 0.0,
        "snow": 0.0,
        "mist": 0.0
    }

}
class weather_presets_OT_Add(bpy.types.Operator):
    bl_idname = "weather_presets.add"
    bl_label = "Apply Selected Weather"
    bl_description = "Append the selected Weather Preset"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        wm = context.window_manager
        # Определяем, какие пресеты используются: Warm или Cold
        if wm.weather_preset_filter == "ALL":
            selected = wm.weather_presets_previews
        if wm.weather_preset_filter == "WARM":
            selected = wm.weather_warm_previews
        elif wm.weather_preset_filter == "COLD":
            selected = wm.weather_cold_previews

        # Словарь с пресетами
        weather_presets = {
            '''
            "Wet Misty No Rain": {
                "wetness": 0.25,
                "wetness_intensity": 0.5,
                "master_scale_shader": -9,
                "temperature": 20,
                "mist": 0.39,
                "emissive_mist": 0,
                "sun_strength": 0.0,
                'overcast_is_controlled_by_rain': 0.0,
                "overcast_sky_manual": 10.0,
                "clouds_mode": "PRO"
            },
            "Dark Overcast Sky No Mist": { 
                "wetness": 0.25,
                "wetness_intensity": 0.5,
                "master_scale_shader": -9,
                "temperature": 20,
                "sun_strength": 0.0,
                'overcast_is_controlled_by_rain': 0.0,
                "overcast_sky_manual": 10.0,
                "clouds_mode": "PRO"
            },
            
            
            
            "Pro Sky Dusty Smog": {
                "wetness": 0.25,
                "wetness_intensity": 0.5,
                "master_scale": -9,
                "temperature": 20,
                "sun_strength": 0.0,
                "overcast_sky": 10.0,
                "clouds_mode": "PRO"
            },
            "Pro Sky Big Light Clouds": {
                "wetness": 0.05,
                "wetness_intensity": 0.5,
                "master_scale": -10,
                "temperature": 20,
                "sun_strength": 0.0,
                "overcast_sky": 1.36,
                "clouds_mode": "PRO"
            },
            "Ghostly Cold Mist": {
                "temperature": 5.0,
                "wetness": 0.05,
                "wetness_intensity": 0.5,
                "master_scale": -10,
                "mist": 4.26,
                "noisy_mist": 3.31,
                "emissive": True,
                "sun_strength": 1.0,
                "clouds_mode": "FAST",
                "sky_ozone": 10
            },
            "Cloudy After Rain Sunny": {
                "ozone": 3.3,
                "clouds_3d_layer": 0.5,
                "humidity": 1.0,
                "atmospheric_density": 12.0,
                "atmospheric_height": 0.3,
                "wetness": 0.35,
                "wetness_intensity": 0.5,
                "master_scale": -10,
                "sun_elevation": 12.0,
                "clouds_mode": "PRO"
            },
            "Heavy Rain Misty": {
                "precipitation": 10.0,
                "wetness": 2.0,
                "wetness_intensity": 0.5,
                "master_scale": -10,
                "wind_strength": 1.0,
                "wind_angle": 0.0,
                "sun_elevation": 12.0,
                "overcast_sky": 0.0,
                "mist": 0.2,
                "no_emissive": True,
                "ozone": 3.3,
                "clouds_mode": "PRO"
            },
            "DustStorm Hot": {
                "temperature": 50.0,
                "wind_strength": 0.1,
                "windy_particles": True,
                "sandstorm_with_dust": True,
                "density": 1.0,
                "wind_multiplier": 2.0,
                "emissive": 0.2,
                "size": 0.86,
                "sun_strength": 15.0,
                "ozone": 10.0,
                "mist": 0.045,
                "noisy_mist": 0.78,
                "sun_rotation": -76.0,
                "clouds_mode": "PRO"
            },
            "Bright Warm Day": {
                "sun_elevation": 60.0,
                "sun_rotation": -76.0,
                "current_time": "10:01",
                "sun_size": 1.0,
                "sun_strength": 0.3,
                "sky_ozone": 10.0,
                "clouds_mode": "PRO"
            },
            "Warm Sunny Summer Day": {
                "sun_elevation": 21.0,
                "sun_rotation": -71.0,
                "current_time": "07:24",
                "sun_size": 0.01,
                "sun_strength": 1.0,
                "sky_ozone": 10.0,
                "precipitation_controlled_by_weather": True,
                "overcast_sky": 0.0,
                "clouds_3d_layer": 0.15,
                "cloud_humidity": 1.0,
                "clouds_mode": "PRO"
            },
            "Misty Winter Morning": {
                "temperature": -20.0,
                "snow": 2.0,
                "sun_elevation": 21.0,
                "sun_rotation": -71.0,
                "current_time": "07:24",
                "sun_size": 0.01,
                "sun_strength": 1.0,
                "sky_ozone": 10.0,
                "mist": 1.0,
                "no_emissive": True,
                "clouds_mode": "PRO"
            },
            "Winter Snowy Night": {
                "temperature": -20.0,
                "snow": 1.0,
                "precipitation": 4.0,
                "additional_precipitation": True,
                "density": 1.0,
                "sun_elevation": -80.0,
                "sun_rotation": -71.0,
                "current_time": "07:24",
                "sun_size": 0.01,
                "sun_strength": 0.0,
                "sky_ozone": -5.0,
                "mist": 0.03,
                "no_emissive": True,
                "clouds_mode": "PRO"
            },
            "Snowstorm": {
                "temperature": -20.0,
                "precipitation": 9.0,
                "weight": -0.25,
                "additional_precipitation": True,
                "density": 1.0,
                "windy_particles": True,
                "density_size": [0.41, 0.84],
                "sun_elevation": 69.0,
                "ozone": -5.0,
                "mist": 0.18,
                "no_emissive": True,
                "clouds_mode": "PRO"
            }
            '''
        }

        # Стандартные значения для всех свойств
        default_values = {
            "noisy_fog_toggled": False,
            #"noisy_fog_show_instructions": True,
            "weather_presets_previews": 'windy',
            "precipitation_camera_culling": 0.0,
            "precipitation_camera_culling_toggle": False,
            #"unlock_rain_pos": 0.0,
            #"show_domain_scale": False,
           # "domain_scale": 0.0,
            "wind_x": 0.0,
            "wind_z": 0.0,
            "wetness": 0.0,
            "temperature": 20.0,
            #"temperature_unit": 'CELSIUS',
            "precipitation": 0.0,
            "windy": 0.0,
            "cloudy": 0.0,
            "mist": 0.0,
            "emissive_mist": False,
            "emissive_horizon": True,
            "emissive_noisy_mist": False,
            #"precipitation_controls_wetness": True,
            "snow": 0.0,
            "seed_wetness": 0.0,
            "delete_on_hit_snow_fx": False,
            "clouds_weight": 0.0,
            "clouds_scale": 1.0,
            "clouds_1_layer": 0.0,
            "clouds_1_layer_toggle": False,
            "clouds_2_layer": 0.0,
            "clouds_2_layer_toggle": False,
            "precipitation_angle_wfx": 0.0,
            #"show_rain_domain": 0.0,
            #"show_rain_domain_toggle": False,
            #"show_rain_wind_arrow": 0.0,
            #"show_rain_wind_arrow_toggle": False,
            "noise_mist": 0.0,
            "mist_turbulence": 1.0,
            "mist_height": 50.0,
            "mist_color": (1.0, 1.0, 1.0),
            "mist_color_main": (1.0, 1.0, 1.0),
            "rain_weight": -0.05,
            "cloudy_light": 0.04,
            "cloudy_light_2": 0.1,
            "seed_master_clouds": 1,
            "sun_pos": pi / 6,
            "sun_rot": 0.0,
            "sun_size": 0.008,
            "sun_intensity": 1.0,
            "overcast_is_controlled_by_rain": 0.0,
            "master_scale_shader": -8.0,
            "overcast_sky_manual": 0.0,
            "clouds_mode": 'FAST',
            #"show_black_artifacts_msg": False,
            "camera_culling_clouds": 0.0,
            #"camera_culling_toggle": True,
            #"fx_mode": 'PROCEDURAL',
            #"use_fps_plus": True,
            "wetness_intensity": 0.5,
            "bump_master_wfx": 0.0,
            "lighting_seed": 0.0,
            "lighting_scale": 1.0,
            "enable_additional_precipitation": 0.0,
            "enable_windy_particles": 0.0,
            "active_windy_preset": 0.0,
            "windy_particles_density": 0.0,
            "additional_precip_weight_multiplier": -1.0,
            "additional_precipitation_density": 0.0,
            "windy_particles_weight": -0.2,
            "additional_precip_size": 1.0,
            "windy_particles_size": 1.0,
            "ozone_wfx": 0.0,
            "wind_strength_multiplier": 1.0,
            "horizon_height": 0.3,
            "horizon_density": 3.0,
            "horizon_distance": 12.0,
            "wfx_3d_clouds_seed": 1,
            "emissive_rain_add_precip": 12.0
        }

        '''
        # Применяем значения из выбранного пресета с проверкой наличия ключей
        preset = weather_presets.get(selected)
        # Проверка для пресета "hot"
       
        if preset:
            # Сначала сбрасываем все свойства на их значения по умолчанию
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)

            # Теперь применяем только те свойства, которые есть в пресете
            for prop, value in preset.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, value)

            self.report({'INFO'}, f"Preset {selected} applied")
            return {'FINISHED'}
        '''
        # Найдем оба объекта по имени
        additional_cloud_layer_pro = bpy.data.objects.get("Additional Cloud Layer [PRO]")
        additional_cloud_layer_fast = bpy.data.objects.get("Additional Cloud Layer [Fast]")
       
        if selected == "Wet Misty No Rain":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            # Применяем значения для пресета
            context.scene.wetness = 0.25
            context.scene.wetness_intensity = 0.5
            context.scene.master_scale_shader = -9
            context.scene.temperature = 20
            context.scene.mist = 0.39
            context.scene.emissive_mist = 0
            context.scene.sun_intensity = 0.0
            context.scene.overcast_is_controlled_by_rain = 0.0
            context.scene.overcast_sky_manual = 10.0
            #bpy.ops.scene.toggle_clouds_mode()
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_overcast_heavy()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False   # Делаем видимым в рендере

            # Активируем heavy overcast
        if selected == "Dark Overcast Sky No Mist":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.wetness = 0.25
            context.scene.wetness_intensity = 0.5
            context.scene.master_scale_shader = -9
            context.scene.temperature = 20
            bpy.ops.scene.toggle_overcast()
            context.scene.overcast_is_controlled_by_rain = 0.0
            context.scene.overcast_sky_manual = 10.0
            context.scene.emissive_mist = 0
            context.scene.sun_intensity = 0.0
          #  bpy.ops.scene.toggle_clouds_mode()
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_dusty_smog()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False   # Делаем видимым в рендере
        
        if selected == "Overcast Wet No Rain":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.wetness = 0.05
            context.scene.temperature = 20
            context.scene.master_scale_shader = -10
            context.scene.sun_intensity = 0.0
            bpy.ops.scene.toggle_overcast()
            context.scene.overcast_is_controlled_by_rain = 0.0
            context.scene.overcast_sky_manual = 1.36
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_light_big_clouds()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False   # Делаем видимым в рендере
                
        if selected == "Ghostly Cold Mist":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.temperature = 5
            context.scene.wetness = 0.05
            context.scene.master_scale_shader = -10
            context.scene.clouds_mode = "FAST"
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = True  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = True   # Делаем видимым в рендере
            context.scene.mist = 4.26
            context.scene.noise_mist = 3.31
            context.scene.emissive_noisy_mist = 1
            context.scene.ozone_wfx = 10
            context.scene.sun_intensity = 1
        
        if selected == "Cloudy After Rain Sunny":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.temperature = 15
            context.scene.wetness = 0.35
            context.scene.master_scale_shader = -10
            context.scene.ozone_wfx = 10.0
            context.scene.cloudy = 0.5
            context.scene.clouds_weight = 1
            context.scene.horizon_density = 12
            context.scene.horizon_height = 0.3
            context.scene.sun_pos = 0.23928
            context.scene.sun_intensity = 0.7
        
        if selected == "Heavy Rain Misty":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.temperature = 20
            context.scene.wetness = 2.0                  
            context.scene.ozone_wfx = 10.0
            context.scene.master_scale_shader = -10
            context.scene.windy = 1
            context.scene.sun_pos = 0.23928
            context.scene.mist = 0.2
            context.scene.precipitation = 10.0
            context.scene.temperature = 15.0
        
        if selected == "DustStorm Hot":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.temperature = 50
            context.scene.windy = 0.1
            context.scene.sun_intensity = 15
            context.scene.ozone_wfx = 10
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_dusty_smog()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False   # Делаем видимым в рендере
            
            context.scene.mist = 0.045
            context.scene.mist_color_main = (0.205149, 0.111218, 0.018203)
            context.scene.noise_mist = 0.78
            context.scene.mist_color = (0.205149, 0.111218, 0.018203)

        if selected == "Bright Warm Day":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)    
            context.scene.sun_pos = 1.04
            context.scene.sun_intensity = 0.3
            context.scene.ozone_wfx = 10
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_light_big_clouds()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False   # Делаем видимым в рендере
            context.scene.horizon_density = 12        
        if selected == "Warm Sunny Summer Day":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)    
            context.scene.sun_pos = 0.36                   
            context.scene.sun_intensity = 1.0
            context.scene.ozone_wfx = 10
            context.scene.cloudy = 0.15
            context.scene.clouds_weight = 1
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_simple_clouds()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False   # Делаем видимым в рендере
            context.scene.horizon_density = 12 
        if selected == "Misty Winter Morning":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)  
            context.scene.temperature = -20
            context.scene.snow = 2
            context.scene.sun_pos = 0.36                   
            context.scene.sun_intensity = 1.0
            context.scene.ozone_wfx = 10
            context.scene.mist = 1
        if selected == "Winter Snowy Night":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.temperature = -20        
            context.scene.wetness = 2
            context.scene.snow = 1
            context.scene.precipitation = 4.0
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_dark_overcast_clouds()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
            
            context.scene.enable_additional_precipitation = 1
            context.scene.additional_precipitation_density = 1
            context.scene.sun_pos = -1.38                   
            context.scene.sun_intensity = 0.0
            context.scene.ozone_wfx = -5.0
            context.scene.mist = 0.03
            context.scene.horizon_density = 0   
            context.scene.master_scale_shader = -9   
        if selected == "Snow Storm":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.temperature = -20        
            context.scene.wetness = 2
            context.scene.snow = 1
            context.scene.master_scale_shader = -9  
            context.scene.precipitation = 9.0
            context.scene.snow_weight = -0.25
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_small_clouds()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
            context.scene.sun_pos = 1.2           
            context.scene.ozone_wfx = -5.0
            context.scene.mist = 0.18
            context.scene.horizon_density = 7
            context.scene.horizon_height = 1
            context.scene.enable_additional_precipitation = 1
            context.scene.additional_precipitation_density = 1
            context.scene.enable_windy_particles = 1
            context.scene.active_windy_preset = 4
            context.scene.windy_particles_density = 1
            context.scene.windy_particles_size = 0.84
            context.scene.emissive_rain_add_precip = 0.12
                
        if selected == "Blue Mist Dense":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.mist = 0.29
            context.scene.mist_color_main = (0.148662, 0.918399, 1)
            context.scene.horizon_distance =5.49
            context.scene.horizon_density =7.29
            context.scene.emissive_horizon = True
            context.scene.sun_intensity = 0.0
        if selected == "Sunny Noon":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.wetness_intensity = 0.82
            context.scene.sun_pos = 0.97
            context.scene.sun_rot = 1.39
            context.scene.sun_size = 0.1
            context.scene.sun_intensity = 1
            context.scene.ozone_wfx = 5
            
            context.scene.horizon_density = 5
            context.scene.horizon_distance = 12
            context.scene.emissive_horizon = False
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_simple_clouds()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
        if selected == "Silent Hill":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.wetness_intensity = 0.5
            context.scene.wetness = 0.5
            context.scene.master_scale_shader = -10.0  
            context.scene.overcast_sky_manual = 10.0  
            context.scene.mist = 2.53 
            context.scene.emissive_mist = True 
            context.scene.noise_mist = 5.0 
            context.scene.emissive_noisy_mist = True
            context.scene.horizon_density = 0.0
        if selected == "Medium Rain Wet Misty":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.mist = 0.01 
            context.scene.horizon_distance = 5.0 
            context.scene.horizon_density = 25.0
            context.scene.emissive_horizon = False
            context.scene.overcast_sky_manual = 6.0
            context.scene.precipitation = 4.0
            context.scene.wetness = 0.4
            context.scene.master_scale_shader = -11.0
        if selected == "Shower Rain Dense Overcast":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)     
            context.scene.horizon_distance = 5.0 
            context.scene.horizon_density = 25.0
            context.scene.emissive_horizon = False
            context.scene.precipitation = 9.0
            context.scene.windy = 1.0
            
            context.scene.overcast_sky_manual = 6.0  
            context.scene.wetness = 1.0
        if selected == "After Rain Clearing Wet":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.wetness = 0.4
            context.scene.sun_pos = 2.09
            context.scene.sun_intensity = 1.5
            context.scene.ozone_wfx = 3.0
            context.scene.cloudy = 1.0
            context.scene.clouds_weight = 1.0
            context.scene.clouds_scale = 1.2
            context.scene.horizon_distance = 8.97 
            context.scene.horizon_density = 12.0
            context.scene.emissive_horizon = True
        if selected == "Windy Day Clear":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value) 
            context.scene.wetness = 0.0
            context.scene.windy = 1.0
            context.scene.sun_pos = 2.79
            context.scene.ozone_wfx = 10.0
            context.scene.sun_intensity = 1.5
            context.scene.cloudy = 1.0
            context.scene.clouds_weight = 0.65
            context.scene.clouds_scale = 0.5
            context.scene.horizon_distance = 8.97 
            context.scene.horizon_density = 12.0
            context.scene.emissive_horizon = True
            context.scene.enable_windy_particles = 1
            context.scene.active_windy_preset = 0
            context.scene.windy_particles_density = 1
            context.scene.wind_strength_multiplier = 1
            context.scene.windy_particles_size = 0.5
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_gravity_waves()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
        
        if selected == "Winter Snowy Sunny Day":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)   
            context.scene.temperature = -21.0
            context.scene.wetness = 2.0
            context.scene.snow = 2.0
            context.scene.master_scale_shader = -10.0  
            context.scene.enable_additional_precipitation = 1.0
            context.scene.additional_precipitation_density = 1.0
            context.scene.additional_precip_size = 0.5
            context.scene.sun_pos = 0.61
            context.scene.sun_size = 0.15
            context.scene.ozone_wfx = -5.0
            context.scene.overcast_sky_manual = 0.2
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_simple_clouds()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
            context.scene.horizon_distance = 0.0 
            context.scene.mist = 0.24 
            context.scene.additional_precip_weight_multiplier = -0.09 
        
        if selected == "Snow Windy Day":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)   
            context.scene.temperature = -21.0
            context.scene.wetness = 2.0
            context.scene.snow = 2.0
            context.scene.precipitation = 10.0
            context.scene.master_scale_shader = -10.0  
            context.scene.enable_additional_precipitation = 1.0
            context.scene.additional_precipitation_density = 1.0
            context.scene.additional_precip_size = 0.5
            context.scene.sun_pos = 0.61
            context.scene.sun_intensity = 0.85
            
            context.scene.sun_size = 0.15
            context.scene.ozone_wfx = -5.0
            context.scene.overcast_sky_manual = 0.2
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_stormy_clouds()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
            context.scene.horizon_distance = 0.0 
            context.scene.mist = 0.24 
            context.scene.emissive_mist = True 
            context.scene.additional_precip_weight_multiplier = -0.06 
        
      
        if selected == "Dark SnowStorm":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)   
            context.scene.temperature = -21.0
            context.scene.wetness = 2.0
            context.scene.snow = 2.0
            context.scene.snow_weight = -0.13
            context.scene.precipitation = 10.0
            context.scene.master_scale_shader = -10.0  
            context.scene.enable_additional_precipitation = 1.0
            context.scene.additional_precipitation_density = 1.0
            context.scene.additional_precip_size = 0.5
            context.scene.sun_pos = 0.61
            context.scene.sun_intensity = 0.85
            
            context.scene.sun_size = 0.15
            context.scene.ozone_wfx = -5.0
            context.scene.overcast_sky_manual = 1.31
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_overcast_heavy()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
            context.scene.horizon_distance = 0.0 
            context.scene.mist = 0.34 
            context.scene.noise_mist = 6.0
            context.scene.mist_height = 12.0
            context.scene.emissive_noisy_mist = True
            context.scene.emissive_mist = True 
            context.scene.additional_precip_weight_multiplier = -0.06 
            
        if selected == "Overcast Winter Day With Snow":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)   
            context.scene.temperature = -30.0
            context.scene.wetness = 2.0
            context.scene.snow = 2.0
            context.scene.snow_weight = -0.13
            context.scene.precipitation = 1.0
            context.scene.master_scale_shader = -10.0  
            context.scene.enable_additional_precipitation = 1.0
            context.scene.additional_precipitation_density = 0.01
            context.scene.additional_precip_size = 0.5
            context.scene.sun_pos = 0.61
            context.scene.sun_intensity = 0.85
            
            context.scene.sun_size = 0.15
            context.scene.ozone_wfx = -5.0
            context.scene.overcast_sky_manual = 0.0
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_small_clouds()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
            context.scene.horizon_distance = 0.0 
            context.scene.mist = 0.0 
            context.scene.noise_mist = 0.0
            context.scene.mist_height = 12.0
            context.scene.emissive_noisy_mist = False
            context.scene.emissive_mist = False 
            context.scene.additional_precip_weight_multiplier = -0.06 
            context.scene.horizon_distance = 7.0 
            context.scene.horizon_density = 12.0 
            context.scene.emissive_horizon = True 
            context.scene.horizon_height = 0.41 
        if selected == "Frosty Winter Morning":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_gravity_waves()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
            context.scene.temperature = -30.0
            context.scene.wetness = 2.0
            context.scene.snow = 2.0
            context.scene.master_scale_shader = -10.0  
            context.scene.sun_pos = 0.0
            context.scene.sun_intensity = 1.0
            
            context.scene.sun_size = 0.1
            context.scene.ozone_wfx = 0.0
            context.scene.overcast_sky_manual = 0.0
            context.scene.horizon_distance = 12.0 
            context.scene.horizon_density = 15.0 
            context.scene.emissive_horizon = False 
            context.scene.horizon_height = 0.74 
            context.scene.noise_mist = 3.0
            context.scene.mist_height = 12.0
            context.scene.emissive_noisy_mist = False
        
        if selected == "Artic Cold":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_gravity_waves()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
            context.scene.temperature = -50.0
            context.scene.wetness = 2.0
            context.scene.snow = 2.0
            context.scene.master_scale_shader = -10.0  
            context.scene.sun_pos = 0.59
            context.scene.sun_intensity = 1.0
            
            context.scene.sun_size = 0.1
            context.scene.ozone_wfx = 10.0
            context.scene.overcast_sky_manual = 0.0
            context.scene.horizon_distance = 3.51 
            context.scene.horizon_density = 0.4 
            context.scene.emissive_horizon = False 
            context.scene.horizon_height = 0.74 
            context.scene.noise_mist = 0.0
            context.scene.mist = 0.05
            context.scene.emissive_mist = True
            context.scene.mist_height = 12.0
            context.scene.emissive_noisy_mist = False
            
        if selected == "Artic Misty":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.temperature = -50.0
            context.scene.wetness = 2.0
            context.scene.snow = 2.0
            context.scene.master_scale_shader = -10.0  
            context.scene.sun_pos = 0.59
            context.scene.sun_intensity = 1.0
            
            context.scene.sun_intensity = 0.6
            context.scene.cloudy = 0.12
            context.scene.clouds_weight = 1.0
            context.scene.sun_size = 0.1
            context.scene.ozone_wfx = 10.0
            context.scene.overcast_sky_manual = 0.0
            context.scene.horizon_distance = 6.51 
            context.scene.horizon_density = 0.7 
            context.scene.emissive_horizon = False 
            context.scene.horizon_height = 0.74 
            context.scene.noise_mist = 0.0
            context.scene.mist = 0.28
            context.scene.emissive_mist = True
            
        if selected == "Artic Night Snowy":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.temperature = -50.0
            context.scene.wetness = 2.0
            context.scene.snow = 2.0
            context.scene.master_scale_shader = -10.0  
            context.scene.sun_pos = -0.4
            context.scene.sun_intensity = 1.0
            
            context.scene.sun_intensity = 0.6
            context.scene.cloudy = 0.0
            context.scene.clouds_weight = 1.0
            context.scene.sun_size = 0.1
            context.scene.ozone_wfx = 10.0
            context.scene.overcast_sky_manual = 0.0
            context.scene.horizon_distance = 6.51 
            context.scene.horizon_density = 11.74 
            context.scene.emissive_horizon = True 
            context.scene.horizon_height = 0.74 
            context.scene.noise_mist = 0.0
            context.scene.mist = 2.17
            context.scene.emissive_mist = True
            context.scene.snow_weight = -0.13
            context.scene.precipitation = 10.0
            context.scene.master_scale_shader = -10.0  
            context.scene.enable_additional_precipitation = 1.0
            context.scene.additional_precipitation_density = 0.01
            context.scene.additional_precip_size = 0.5
            context.scene.windy = 1.0
            context.scene.emissive_mist = False
            
        if selected == "Foggy Rainy Night":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.temperature = 20.0
            context.scene.precipitation = 2.0
            context.scene.wetness = 0.1
            context.scene.master_scale_shader = -10.0
            context.scene.sun_pos = -0.2  
            context.scene.emissive_horizon = False 
            context.scene.horizon_distance = 4.0 
            context.scene.horizon_density = 19.0 
            context.scene.horizon_height = 1.0 
        if selected == "Freezing Evening":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.wetness = 0.24
            context.scene.master_scale_shader = -10.0
            context.scene.sun_pos = 3.03
            context.scene.sun_intensity = 0.28
            context.scene.ozone_wfx = 3.00
            context.scene.cloudy = 1.00
            context.scene.clouds_scale = 1.00
            context.scene.horizon_distance = 6.52
            context.scene.horizon_density = 16.03
            context.scene.horizon_height = 0.17
            context.scene.temperature = 5.0
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_gravity_waves()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
        if selected == "Before The Storm":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.wetness = 0.24
            context.scene.master_scale_shader = -10.0
            context.scene.sun_pos = 2.09
            context.scene.sun_intensity = 0.0
            context.scene.cloudy = 1.0
            context.scene.clouds_weight = 1.0
            context.scene.temperature = 14.0
            context.scene.ozone_wfx = -5.0
            context.scene.horizon_distance = 6.52
            context.scene.horizon_density = 16.03
            context.scene.horizon_height = 0.17
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_overcast_heavy()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False  
        if selected == "Stormy Dark":
            for prop, default_value in default_values.items():
                if hasattr(context.scene, prop):
                    setattr(context.scene, prop, default_value)
            context.scene.wetness = 0.24
            context.scene.master_scale_shader = -10.0
            context.scene.sun_pos = 2.09
            context.scene.sun_intensity = 0.0
            context.scene.cloudy = 1.0
            context.scene.clouds_weight = 1.0
            context.scene.windy = 1.0
            context.scene.precipitation = 7.0
            context.scene.temperature = 14.0
            context.scene.ozone_wfx = -5.0
            context.scene.horizon_distance = 6.52
            context.scene.horizon_density = 16.03
            context.scene.horizon_height = 0.17
            context.scene.clouds_mode = "PRO"
            bpy.ops.scene.set_overcast_heavy()
            if additional_cloud_layer_pro:
                additional_cloud_layer_pro.hide_viewport = False  # Делаем видимым в вьюпорте
                additional_cloud_layer_pro.hide_render = False 
            context.scene.enable_windy_particles = 1
            context.scene.active_windy_preset = 0
            context.scene.windy_particles_density = 1
            context.scene.wind_strength_multiplier = 1
            context.scene.windy_particles_size = 0.7 
        else:
            self.report({'INFO'}, f"Done")
            return {'CANCELLED'}
        
class SetTimeOfDayOperator(bpy.types.Operator):
    bl_idname = "weather_fx.set_time_of_day"
    bl_label = "Set Time Of Day"

    time_of_day: bpy.props.StringProperty()

    def execute(self, context):
        if context.scene.weather_fx_settings.use_weather_fx_sky_system:
            # Если система включена, меняем sun_rot в зависимости от времени суток
            time_of_day = self.time_of_day
            sun_rot_values = {
                "Night": 0.0,
                "Morning": 0.25,
                "Day": 0.5,
                "Evening": 0.75
            }

            # Устанавливаем значение sun_rot
            context.scene.sun_rot = sun_rot_values.get(time_of_day, 0.0)

            self.report({'INFO'}, f"Time of day set to {time_of_day}, sun rotation: {context.scene.sun_rot}")
        else:
            self.report({'INFO'}, "Weather FX Sky System is disabled. Sun rotation won't be updated.")

        return {'FINISHED'}        
###########################################################################################
###########################################################################################

class AssignCollectionsOperator(bpy.types.Operator):
    bl_idname = "object.assign_collections"
    bl_label = "Assign Collections"
    # poll classmethod
    @classmethod
    def poll(cls, context):
        # Проверяем, что обе коллекции назначены
        return bool(context.scene.col_1) and bool(context.scene.col_2)
    def execute(self, context):
        global col_1, col_2

        col_1 = context.scene.col_1
        col_2 = context.scene.col_2
        
        rain_obj = None
        for obj in bpy.data.objects:
            if "Rain+ _weather_fx" in obj.name:
                rain_obj = obj
                break  # Останавливаемся на первом найденном объекте
        if rain_obj:
            # Поиск модификатора GeoNodes с именем, содержащим "Rain+"
            for modifier in rain_obj.modifiers:
                if "Rain+" in modifier.name:
                    # Назначаем коллекцию col_1 в Socket_3
                    modifier["Socket_3"] = col_1
                    # Назначаем коллекцию col_2 в Socket_4
                    modifier["Socket_4"] = col_2

                    # Поиск объекта, имя которого содержит "Rain/Snow Emitter"
                    for obj in bpy.data.objects:
                        if "Rain/Snow Emitter" in obj.name:
                            # Назначаем найденный объект в Socket_2
                            modifier["Socket_2"] = obj
                            break  # Останавливаемся на первом найденном объекте
            self.report({'INFO'}, "Collections assigned successfully.")
        else:
            self.report({'ERROR'}, "Object 'Rain+ _weather_fx' not found.")
        # Find the Mist Domain Weather FX collection
        mist_domainer_collection_wfx = next(
            (col for col in bpy.data.collections if "Mist Domain Weather FX" in col.name), None
        )
        if not mist_domainer_collection_wfx:
            self.report({'ERROR'}, "Mist Domain Weather FX collection not found.")
            return {'CANCELLED'}
        #Assign Mist Domainer for HORIZON FOG
        horizon_obj = next(
            (obj for obj in bpy.data.objects if "Horizon Layer Weather_fx" in obj.name), None
        )
        if horizon_obj:
            for modifier in horizon_obj.modifiers:
                if "Domain_mist" in modifier.name:
                    modifier["Socket_2"] = mist_domainer_collection_wfx
                    self.report({'INFO'}, f"Mist Domain collection assigned to '{horizon_obj.name}'.")
        else:
            self.report({'ERROR'}, "Object 'Mist Domain Weather_fx_main_fog' not found.")
            return {'CANCELLED'}
        
        
        # Assign mist_domainer_collection_wfx to Mist Domain Weather_fx_main_fog
        mist_fog_obj = next(
            (obj for obj in bpy.data.objects if "Mist Domain Weather_fx_main_fog" in obj.name), None
        )
        if mist_fog_obj:
            for modifier in mist_fog_obj.modifiers:
                if "Domain_mist" in modifier.name:
                    modifier["Socket_2"] = mist_domainer_collection_wfx
                    self.report({'INFO'}, f"Mist Domain collection assigned to '{mist_fog_obj.name}'.")
        else:
            self.report({'ERROR'}, "Object 'Mist Domain Weather_fx_main_fog' not found.")
            return {'CANCELLED'}

        # Assign mist_domainer_collection_wfx to Noisy Fog Domain Weather_fx_noise_fog
        noisy_fog_obj = next(
            (obj for obj in bpy.data.objects if "Noisy Fog Domain Weather_fx_noise_fog" in obj.name), None
        )
        if noisy_fog_obj:
            for modifier in noisy_fog_obj.modifiers:
                if "Domain_mist" in modifier.name:
                    modifier["Socket_2"] = mist_domainer_collection_wfx
                    self.report({'INFO'}, f"Mist Domain collection assigned to '{noisy_fog_obj.name}'.")
        else:
            self.report({'ERROR'}, "Object 'Noisy Fog Domain Weather_fx_noise_fog' not found.")
            return {'CANCELLED'}
        for obj_name in ["Mist Domain Weather_fx_main_fog", "Noisy Fog Domain Weather_fx_noise_fog"]:
            obj = bpy.data.objects.get(obj_name)
            if obj:
                obj.location.x += 0.000001
                obj.location.y += 0.000001
                obj.location.z += 0.000001
                self.report({'INFO'}, f"Object '{obj.name}' moved slightly.")
        return {'FINISHED'}

class WeatherFXSettings(bpy.types.PropertyGroup):
    use_weather_fx_sky_system: BoolProperty(
        name="Use Weather FX Sky System",
        description="Enable or disable the Weather FX Sky System",
        default=False
    )    
class OBJECT_OT_PrepareScene(bpy.types.Operator):
    """Prepare Scene For Weather FX Addon"""
    bl_idname = "object.prepare_scene"
    bl_label = "Prepare Scene"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        # Проверяем, что обе коллекции назначены
        return bool(context.scene.col_1) and bool(context.scene.col_2)

    def execute(self, context):
        # Создание новой коллекции "Physical Weather FX Collection"
        collection_name = "Physical Weather FX Collection"
        if collection_name not in bpy.data.collections:
            new_collection = bpy.data.collections.new(collection_name)
            bpy.context.scene.collection.children.link(new_collection)
            self.report({'INFO'}, f"Created new collection: {collection_name}")
        else:
            new_collection = bpy.data.collections[collection_name]
        
        # Путь до файла source.blend (путь к аддону)
        addon_directory = os.path.dirname(os.path.realpath(__file__))  # Получаем путь к текущему файлу аддона
        source_blend_path = os.path.join(addon_directory, 'source.blend')

        if os.path.exists(source_blend_path):
            # Импортируем объекты из source.blend
            with bpy.data.libraries.load(source_blend_path, link=False) as (data_from, data_to):
                data_to.objects = [
                    "Rain+ _weather_fx",
                    "Additional Cloud Layer [PRO]",
                    "Additional Cloud Layer [Fast]",
                    "3D Clouds_Physical_Weather",
                    "Noisy Fog Domain Weather_fx_noise_fog",
                    "Mist Domain Weather_fx_main_fog",
                    "Hit_weather_splashes_fx",
                    "Additional Precipitation Layer",
                    "Horizon Layer Weather_fx"
                    
                ]
            # Перемещаем объекты в созданную коллекцию и передвигаем их
            # Если это объект "Rain+ _weather_fx", выполняем дублирование
            hit_splashes_obj = None
            for obj in bpy.data.objects:
                if "Hit_weather_splashes_fx" in obj.name:
                    hit_splashes_obj = obj
                    break  # Останавливаемся на первом найденном объекте

            if hit_splashes_obj:
                hit_splashes_obj.location.z -= 1000  # Перемещаем вниз по оси Z на 1000 метров
                self.report({'INFO'}, f"Object '{hit_splashes_obj.name}' moved down by 1000 meters on Z axis.")
            for obj in data_to.objects:
                if obj:
                    new_collection.objects.link(obj)
                    
                    # Добавляем 0 к каждой координате (перемещаем поочередно на +0 по каждой оси)
                    obj.location.x += 0
                    obj.location.y += 0
                    obj.location.z += 0

                    # Если это объект "Rain+ _weather_fx", применяем маленькое смещение
                    if obj.name == "Rain+ _weather_fx":
                        obj.location.x += 0.0000001
                        obj.location.y += 0.0000001
                        obj.location.z += 0.0000001
            
            # Если объект "Rain+ _weather_fx", делаем следующее
                    if "3D Clouds_Physical_Weather" in obj.name:
                        # Проверяем, если объект unselectable, делаем его selectable
                        if obj.hide_select is True:
                            obj.hide_select = False
                            obj.select_set(True)

                        # Дублируем объект
                        duplicate_obj = obj.copy()
                        duplicate_obj.data = obj.data.copy()  # Создаём копию данных объекта

                        # Генерируем суффикс с именем файла (или другого значения)
                        scene_name = bpy.context.scene.name  # Получаем имя активной сцены
                        duplicate_obj.name = f"{obj.name} {scene_name}"

                        # Добавляем дубликат в коллекцию
                        new_collection.objects.link(duplicate_obj)

                        # Снимаем выделение с оригинала
                        obj.select_set(False)

                    if "Rain+ _weather_fx" in obj.name:
                        # Проверяем, если объект unselectable, делаем его selectable
                        if obj.hide_select is True:
                            obj.hide_select = False
                            obj.select_set(True)

                        # Дублируем объект
                        duplicate_obj = obj.copy()
                        duplicate_obj.data = obj.data.copy()  # Создаём копию данных объекта

                        # Генерируем суффикс с именем файла (или другого значения)
                        scene_name = bpy.context.scene.name  # Получаем имя активной сцены
                        duplicate_obj.name = f"{obj.name} {scene_name}"

                        # Добавляем дубликат в коллекцию
                        new_collection.objects.link(duplicate_obj)

                        # Снимаем выделение с оригинала
                        obj.select_set(False)
                        
                        
            # Если объект "Rain+ _weather_fx", делаем следующее
                    if "Hit_weather_splashes_fx" in obj.name:
                        # Проверяем, если объект unselectable, делаем его selectable
                        if obj.hide_select is True:
                            obj.hide_select = False
                            obj.select_set(True)

                        # Дублируем объект
                        duplicate_obj = obj.copy()
                        duplicate_obj.data = obj.data.copy()  # Создаём копию данных объекта

                        # Генерируем суффикс с именем файла (или другого значения)
                        scene_name = bpy.context.scene.name  # Получаем имя активной сцены
                        duplicate_obj.name = f"{obj.name} {scene_name}"

                        # Добавляем дубликат в коллекцию
                        new_collection.objects.link(duplicate_obj)

                        # Снимаем выделение с оригинала
                        obj.select_set(False)
                        
                    
                            
                        #DELETE ORIGINAL
                        delete_hit_og = None
                        for obj in bpy.data.objects:
                            if obj.name == "Hit_weather_splashes_fx":
                                delete_hit_og = obj
                                break
                        # Удаляем оригинальный объект, если необходимо
                        bpy.data.objects.remove(delete_hit_og)
                        
                        delete_rain_og = None
                        for obj in bpy.data.objects:
                            if obj.name == "Rain+ _weather_fx":
                                delete_rain_og = obj
                                break
                        bpy.data.objects.remove(delete_rain_og)
                    
                        # Удаляем оригинальный объект
                        delete_clouds_og = None
                        for obj in bpy.data.objects:
                            if obj.name == "3D Clouds_Physical_Weather":
                                delete_clouds_og = obj
                                break
                        # Удаляем оригинальный объект, если необходимо
                        bpy.data.objects.remove(delete_clouds_og)    
                    
            
            rain_obj = None
            for obj in bpy.data.objects:
                if "Rain+ _weather_fx" in obj.name:
                    rain_obj = obj
                    break
            
            if rain_obj:
                rain_obj.select_set(True)  # Выделяем объект
                context.view_layer.objects.active = rain_obj  # Делаем его активным

                # Сдвигаем объект на минимальное значение
                rain_obj.location.x += 0.0000001
                rain_obj.location.y += 0.0000001
                rain_obj.location.z += 0.0000001
                self.report({'INFO'}, "Rain+ _weather_fx selected and moved.")

                # Выключаем модификатор "Rain+" в вьюпорте
                rain_modifier = rain_obj.modifiers.get("Rain+")
                if rain_modifier:
                    rain_modifier.show_viewport = False  # Выключаем отображение модификатора в вьюпорте
                    rain_modifier.show_viewport = True  # Включаем отображение модификатора в вьюпорте
                    self.report({'INFO'}, "GeoNode modifier 'Rain+' turned off in the viewport.")
                else:
                    self.report({'WARNING'}, "GeoNode modifier 'Rain+' not found.")
            
            
            
            
            self.report({'INFO'}, "Objects imported, moved by 0 units, and added to 'Physical Weather FX Collection'.")

            # Скрываем коллекцию "Physical Weather FX Collection"
            bpy.data.collections["Physical Weather FX Collection"].hide_viewport = True
            self.report({'INFO'}, "Physical Weather FX Collection hidden.")

            # Отображаем коллекцию обратно
            bpy.data.collections["Physical Weather FX Collection"].hide_viewport = False
            self.report({'INFO'}, "Physical Weather FX Collection revealed.")
            # Убираем возможность выбора объектов в коллекции
            for obj in new_collection.objects:
                obj.hide_select = True
            self.report({'INFO'}, "Selection disabled for objects in 'Physical Weather FX Collection'.")
        else:
            self.report({'ERROR'}, f"File '{source_blend_path}' not found.")
            return {'CANCELLED'}
        # Добавление драйверов для объектов
        mist_fog_obj = bpy.data.objects.get("Mist Domain Weather_fx_main_fog")
        noisy_fog_obj = bpy.data.objects.get("Noisy Fog Domain Weather_fx_noise_fog")
        ground_obj = bpy.data.objects.get("Mist Domain Ground Weather FX")
        height_obj = bpy.data.objects.get("Mist Domain Height Weather FX")
         # Устанавливаем ground_obj как родителя для mist_fog_obj и noisy_fog_obj
        if mist_fog_obj and ground_obj:
            mist_fog_obj.parent = ground_obj  # Устанавливаем родителем для mist_fog_obj
            self.report({'INFO'}, f"Parent of {mist_fog_obj.name} set to {ground_obj.name}.")
        
        if noisy_fog_obj and ground_obj:
            noisy_fog_obj.parent = ground_obj  # Устанавливаем родителем для noisy_fog_obj
            self.report({'INFO'}, f"Parent of {noisy_fog_obj.name} set to {ground_obj.name}.")
        if mist_fog_obj and ground_obj:
            driver = mist_fog_obj.driver_add("location", 2).driver
            driver.type = 'SCRIPTED'
            var = driver.variables.new()
            var.name = "z_location"
            var.targets[0].id = ground_obj
            var.targets[0].data_path = "location[2]"
            driver.expression = "z_location"
       
        if noisy_fog_obj and ground_obj:
            driver = noisy_fog_obj.driver_add("location", 2).driver
            driver.type = 'SCRIPTED'
            var = driver.variables.new()
            var.name = "z_location"
            var.targets[0].id = ground_obj
            var.targets[0].data_path = "location[2]"
            driver.expression = "z_location"
        
    
        bpy.context.scene.frame_current += 1
        self.report({'INFO'}, f"Frame incremented to {bpy.context.scene.frame_current}.")

        # Перемещаемся на 0 фрейм
        bpy.context.scene.frame_current = 0
        self.report({'INFO'}, "Moved to frame 0.")

        # Проверяем состояние флага use_weather_fx_sky_system
        if context.scene.weather_fx_settings.use_weather_fx_sky_system:
            # Если включена система Weather FX Sky, активируем Built-in Sky
            bpy.ops.object.use_builtin_sky()
        else:
            # Если выключена система Weather FX Sky, активируем Custom Sky
            bpy.ops.object.use_custom_sky()

        # Активируем оператор для назначения коллекций
        bpy.ops.object.assign_collections()
         # В конце активируем операцию FIX RAIN
        bpy.ops.object.fix_rain()
         # **Дополнительные настройки сцены**

        ## 1. Устанавливаем clip_end в 1000 км для 3D View
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if isinstance(space, bpy.types.SpaceView3D):
                        space.clip_end = 100000  # 1000 км
                        self.report({'INFO'}, "Clip End in 3D View set to 1000 km.")

        ## 2. Устанавливаем clip_end для всех камер в сцене
        for cam in bpy.data.cameras:
            cam.clip_end = 1000000  # 1000 км
        self.report({'INFO'}, "Clip End for all cameras set to 1000 km.")

        ## 3. Настройки Cycles, если он активен
        scene = bpy.context.scene
        if scene.render.engine == 'CYCLES':
            scene.cycles.volume_bounces = 5
            scene.cycles.transparent_max_bounces = 20
            scene.cycles.volume_max_steps = 10
            self.report({'INFO'}, "Cycles render settings updated for Weather FX.")
        # ---------------------------------------------------------------------
        # Назначение коллекций в "Additional Precipitation Layer" (GeoNodes)
        # ---------------------------------------------------------------------
        
        
        # 1) Ищем коллекцию "Windy Particles Domain"
        domain_collection = bpy.data.collections.get("Windy Particles Domain Weather FX")
        if not domain_collection:
            self.report({'WARNING'}, "Collection 'Windy Particles Domain' not found. Skipping assignment.")
        else:
            # 2) Ищем объект "Additional Precipitation Layer"
            add_precip_obj = bpy.data.objects.get("Additional Precipitation Layer")
            if add_precip_obj:
                # 3) Ищем модификатор геонодов "Additional Precipitation Layer"
                gn_modifier = add_precip_obj.modifiers.get("Additional Precipitation Layer")
                if gn_modifier:
                    # 4) Socket_2 → "Windy Particles Domain"
                    gn_modifier["Socket_2"] = domain_collection
                    # 5) Socket_3 → context.scene.col_2
                    gn_modifier["Socket_3"] = context.scene.col_2
                    self.report({'INFO'}, 
                        f"'Windy Particles Domain' -> Socket_2, '{context.scene.col_2.name}' -> Socket_3 in 'Additional Precipitation Layer'."
                    )
                else:
                    self.report({'WARNING'}, 
                        "GeoNode modifier 'Additional Precipitation Layer' not found on object 'Additional Precipitation Layer'.")
        #2) splashes generator
        hit_splashes_obj = None
        for obj in bpy.data.objects:
            if "Hit_weather_splashes_fx" in obj.name:
                hit_splashes_obj = obj
                break  # Останавливаемся на первом найденном объекте
        if hit_splashes_obj:
            # 3) Ищем модификатор геонодов "Additional Precipitation Layer"
            gn_modifier = hit_splashes_obj.modifiers.get("Rain+ Hit")
            if gn_modifier:
                # 4) Socket_2 → "Windy Particles Domain"
                gn_modifier["Socket_2"] = context.scene.col_2
                # 5) Socket_3 → context.scene.col_2
                self.report({'INFO'}, 
                    f"'Windy Particles Domain' -> Socket_2, '{context.scene.col_2.name}' -> Socket_3 in 'Additional Precipitation Layer'."
                )
                rain_obj = None
                for obj in bpy.data.objects:
                    if "Rain+ _weather_fx" in obj.name:
                        rain_obj = obj
                        break  # Останавливаемся на первом найденном объекте
                        
                if rain_obj:
                    # Назначаем объект в Socket_3
                    gn_modifier["Socket_3"] = rain_obj
                    self.report({'INFO'}, 
                        f"Assigned '{rain_obj.name}' to Socket_3 in 'Additional Precipitation Layer'.")
                else:
                    self.report({'WARNING'}, 
                        "Object containing 'Rain+ _weather_fx' not found for Socket_3.")
            
            else:
                self.report({'WARNING'}, 
                    "GeoNode modifier 'Additional Precipitation Layer' not found on object 'Additional Precipitation Layer'.")
        
        bpy.context.scene.frame_current += 1
        self.report({'INFO'}, f"Frame incremented to {bpy.context.scene.frame_current}.")

        # Перемещаемся на 0 фрейм
        bpy.context.scene.frame_current = 0
        self.report({'INFO'}, "Moved to frame 0.")

        return {'FINISHED'}

class OBJECT_OT_ExecutePipeline(bpy.types.Operator):
    """Execute Weather FX Pipeline"""
    bl_idname = "object.execute_pipeline"
    bl_label = "Execute Weather FX Pipeline"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        # Проверяем, что обе коллекции назначены
        return bool(context.scene.col_2)
    def execute(self, context):
        try:
            # Sequentially call each operator
            bpy.ops.object.create_domain()
            bpy.ops.object.create_domainer_particleslayer()
            bpy.ops.object.mist_domainer()
            bpy.ops.object.finish_domain()
            bpy.ops.object.prepare_scene()
            bpy.ops.object.fix_windy()
            if context.scene.weather_fx_settings.use_weather_fx_sky_system:
                bpy.ops.object.import_sky()
            else:
                self.report({'INFO'}, "Added Without Sky")
            self.report({'INFO'}, "Weather FX Pipeline executed successfully.")
            return {'FINISHED'}
        except Exception as e:
            self.report({'ERROR'}, f"Pipeline execution failed: {e}")
            return {'CANCELLED'} 

class OBJECT_OT_ToggleSelectionForCollection(bpy.types.Operator):
    """Toggle Selectability for Objects in a Collection"""
    bl_idname = "object.toggle_selection_for_collection"
    bl_label = "Toggle Selection for Collection"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        collection_name = "Physical Weather FX Collection"  # Название целевой коллекции
        target_collection = bpy.data.collections.get(collection_name)

        if not target_collection:
            self.report({'ERROR'}, f"Collection '{collection_name}' not found.")
            return {'CANCELLED'}

        # Проверяем текущее состояние hide_select у первого объекта коллекции
        if not target_collection.objects:
            self.report({'WARNING'}, f"No objects in collection '{collection_name}'.")
            return {'CANCELLED'}

        # Используем первый объект как эталон для проверки состояния
        current_state = target_collection.objects[0].hide_select

        # Переключаем состояние hide_select для всех объектов в коллекции
        for obj in target_collection.objects:
            obj.hide_select = not current_state

        new_state = "unselectable" if not current_state else "selectable"
        self.report({'INFO'}, f"Objects in '{collection_name}' are now {new_state}.")
        return {'FINISHED'}

    @staticmethod
    def get_icon():
        collection_name = "Physical Weather FX Collection"
        target_collection = bpy.data.collections.get(collection_name)

        if not target_collection or not target_collection.objects:
            return 'LOCKED'  # Показываем иконку ошибки, если коллекции или объектов нет

        # Проверяем состояние первого объекта в коллекции
        current_state = target_collection.objects[0].hide_select
        return 'LOCKED' if current_state else 'UNLOCKED'
class OBJECT_OT_CreateDomainerParticlesLayer(bpy.types.Operator):
    """Create Ground and Height planes based on wfx_domainer bounding box"""
    bl_idname = "object.create_domainer_particleslayer"
    bl_label = "Create Domainer Planes"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global wfx_domainer

        # Проверяем, что в списке есть объекты
        if not wfx_domainer:
            self.report({'ERROR'}, "wfx_domainer is empty. Please add objects to wfx_domainer first.")
            return {'CANCELLED'}

        # Инициализируем габариты
        min_x = float('inf')
        max_x = float('-inf')
        min_y = float('inf')
        max_y = float('-inf')
        min_z = float('inf')
        max_z = float('-inf')

        valid_objects = False
        for obj in wfx_domainer:
            if not obj or obj.type != 'MESH':
                continue
            valid_objects = True
            for corner in obj.bound_box:
                world_corner = obj.matrix_world @ mathutils.Vector(corner)
                min_x = min(min_x, world_corner.x)
                max_x = max(max_x, world_corner.x)
                min_y = min(min_y, world_corner.y)
                max_y = max(max_y, world_corner.y)
                min_z = min(min_z, world_corner.z)
                max_z = max(max_z, world_corner.z)

        if not valid_objects:
            self.report({'ERROR'}, "No valid MESH objects in wfx_domainer.")
            return {'CANCELLED'}

        # Рассчитываем центр и размеры
        center_x = (min_x + max_x) / 2.0
        center_y = (min_y + max_y) / 2.0
        size_x = max_x - min_x
        size_y = max_y - min_y

        # Создаём или получаем коллекцию "Windy Particles Domain"
        collection_name = "Windy Particles Domain Weather FX"
        if collection_name not in bpy.data.collections:
            domain_collection = bpy.data.collections.new(collection_name)
            bpy.context.scene.collection.children.link(domain_collection)
        else:
            domain_collection = bpy.data.collections[collection_name]

        # Создаём материал полностью прозрачный
        mat = self.get_or_create_transparent_material()

        # Функция для создания плоскости с прозрачным материалом
        def create_plane(name, location_z):
            bpy.ops.mesh.primitive_plane_add(
                size=1,
                location=(center_x, center_y, location_z)
            )
            plane = context.active_object
            plane.name = name

            # Масштаб
            plane.scale.x = size_x
            plane.scale.y = size_y

            # Назначение материала
            if plane.data.materials:
                plane.data.materials[0] = mat
            else:
                plane.data.materials.append(mat)

            # Отображение в Wireframe
            plane.display_type = 'WIRE'
            # Отображаем имя объекта
            plane.show_name = True

            # Перенос в коллекцию "Windy Particles Domain"
            for col in plane.users_collection:
                col.objects.unlink(plane)
            domain_collection.objects.link(plane)
            return plane

        # Создаём Ground
        ground_plane = create_plane("Windy Particles Ground", min_z)
        # Настраиваем видимость для ground_plane
        ground_plane.visible_shadow = False
        ground_plane.visible_diffuse = False
        ground_plane.visible_glossy = False
        ground_plane.visible_transmission = False
        ground_plane.visible_volume_scatter = False
        ground_plane.location.z += -1.0
        # Создаём Height
        height_plane = create_plane("Windy Particles Height", max_z)
        height_plane.visible_diffuse = False
        height_plane.visible_glossy = False
        height_plane.visible_transmission = False
        height_plane.visible_volume_scatter = False
        height_plane.visible_shadow = False
        height_plane.location.z += 1.0
        self.report(
            {'INFO'},
            (f"Created planes at min_z={min_z:.2f} and max_z={max_z:.2f} "
             f"with size_x={size_x:.2f}, size_y={size_y:.2f}.")
        )
        return {'FINISHED'}

    def get_or_create_transparent_material(self):
       
        mat_name = "WindyParticles_Transparent"
        mat = bpy.data.materials.get(mat_name)

        if not mat:
            mat = bpy.data.materials.new(mat_name)
            mat.use_nodes = True

            # Очищаем все ноды
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links
            for node in nodes:
                nodes.remove(node)

            # Создаём Transparent BSDF + Output
            output_node = nodes.new(type="ShaderNodeOutputMaterial")
            output_node.location = (300, 0)

            transparent_node = nodes.new(type="ShaderNodeBsdfTransparent")
            transparent_node.location = (0, 0)

            # Соединяем
            links.new(transparent_node.outputs[0], output_node.inputs[0])

        # Настройки blend для прозрачности:
        mat.blend_method = 'BLEND'  # Чтобы в режиме Material Preview/Render была прозрачность
        mat.show_transparent_back = False
        return mat
    
class OBJECT_OT_CreateDomain(bpy.types.Operator):
    """Create a plane and display widget for domain based on selected objects"""
    bl_idname = "object.create_domain"
    bl_label = "Create Domain"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Получаем все выбранные объекты
        global wfx_domainer

        if not wfx_domainer:
            self.report({'ERROR'}, "No objects saved in 'wfx_domainer'. Please select objects and save them first.")
            return {'CANCELLED'}

        # Вычисляем границы всех выбранных объектов
        min_bound = mathutils.Vector((float('inf'), float('inf'), float('inf')))
        max_bound = mathutils.Vector((float('-inf'), float('-inf'), float('-inf')))

        for obj in wfx_domainer:
            if obj.type == 'MESH':  # Process only mesh objects
                # Get the object's bounding box in world coordinates
                obj_matrix = obj.matrix_world
                for corner in obj.bound_box:
                    corner_world = obj_matrix @ mathutils.Vector(corner)
                    min_bound = mathutils.Vector((
                        min(min_bound.x, corner_world.x),
                        min(min_bound.y, corner_world.y),
                        min(min_bound.z, corner_world.z)
                    ))
                    max_bound = mathutils.Vector((
                        max(max_bound.x, corner_world.x),
                        max(max_bound.y, corner_world.y),
                        max(max_bound.z, corner_world.z)
                    ))
            else:
                # Skip objects that are not meshes
                print(f"Skipping non-mesh object: {obj.name}")

        # Находим центр всех выделенных объектов (среднюю точку)
        centroid = (min_bound + max_bound) / 2
        centroid.z += 15.0
        # Создаем плоскость в центре
        bpy.ops.mesh.primitive_plane_add(size=1, location=centroid)  # Плоскость с размером 1
        plane = bpy.context.object
        plane.name = "Weather FX Domain"

        # Показываем имя объекта
        plane.show_name = True

        # Скрываем объект от рендеринга
        plane.hide_render = True

        # Разбиение плоскости (subdivision) один раз
        bpy.ops.object.mode_set(mode='EDIT')  # Переводим в режим редактирования
        bpy.ops.mesh.subdivide(number_cuts=1)  # Разбиваем на 1 уровень
        bpy.ops.object.mode_set(mode='OBJECT')  # Возвращаемся в объектный режим

        # Устанавливаем режим отображения в каркас (wireframe) для вьюпорта
        plane.display_type = 'WIRE'

        # Вычисляем ширину и высоту для плоскости, чтобы покрыть все объекты
        plane_width = max_bound.x - min_bound.x
        plane_height = max_bound.y - min_bound.y

        # Масштабируем плоскость, чтобы она покрыла все объекты
        plane.scale = (plane_width, plane_height, 1)  # Увеличиваем масштаб плоскости

        # Назначаем прозрачный материал
        self.assign_transparent_material(plane)

        self.report({'INFO'}, "Domain created. Adjust this plane for your scene size.")
        return {'FINISHED'}
    def assign_transparent_material(self, obj):
        """Assigns a transparent material to the given object."""
        mat_name = "WeatherFX_Transparent_Material"
        mat = bpy.data.materials.get(mat_name)

        if not mat:
            # Create new material if it doesn't exist
            mat = bpy.data.materials.new(name=mat_name)
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links

            # Clear all default nodes
            for node in nodes:
                nodes.remove(node)

            # Create necessary shader nodes
            output_node = nodes.new(type="ShaderNodeOutputMaterial")
            output_node.location = (300, 0)

            transparent_node = nodes.new(type="ShaderNodeBsdfTransparent")
            transparent_node.location = (0, 0)

            mix_node = nodes.new(type="ShaderNodeMixShader")
            mix_node.location = (150, 0)

            # Create input node for transparency control
            transparency_input = nodes.new(type="ShaderNodeValue")
            transparency_input.location = (-200, 0)
            transparency_input.outputs[0].default_value = 0.0  # Default transparency level

            # Connect nodes
            links.new(transparency_input.outputs[0], mix_node.inputs[0])
            links.new(transparent_node.outputs[0], mix_node.inputs[1])
            links.new(mix_node.outputs[0], output_node.inputs[0])

            self.report({'INFO'}, "Created new transparent material.")

        # Assign the material to the object
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat

        self.report({'INFO'}, f"Assigned transparent material to {obj.name}.")

class OBJECT_OT_FinishDomain(bpy.types.Operator):
    """Finish Domain creation and add the plane to the domain collection"""
    bl_idname = "object.finish_domain"
    bl_label = "Finish Domain"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        # Проверяем, что коллекция "Weather FX Scene Domain" еще не существует
        return "Weather FX Scene Domain" not in bpy.data.collections

    def execute(self, context):
        # Создаем коллекцию "Weather FX Scene Domain"
        collection_name = "Weather FX Scene Domain"
        if collection_name not in bpy.data.collections:
            new_collection = bpy.data.collections.new(collection_name)
            
            # Добавляем новую коллекцию в текущую сцену
            bpy.context.scene.collection.children.link(new_collection)
            self.report({'INFO'}, f"Created new collection: {collection_name}")
        else:
            new_collection = bpy.data.collections[collection_name]
        
        # Получаем плоскость "Weather FX Domain"
        plane = bpy.context.scene.objects.get("Weather FX Domain")
        if plane:
            # Убираем плоскость из всех коллекций, в которых она состоит
            for col in plane.users_collection:
                col.objects.unlink(plane)

            # Перемещаем плоскость в коллекцию "Weather FX Scene Domain"
            new_collection.objects.link(plane)
            plane.select_set(True)
            context.view_layer.objects.active = plane  # Сделать плоскость активной
            self.report({'INFO'}, "Plane added to Weather FX Scene Domain collection.")
            plane.name = "Rain/Snow Emitter"
            
            # Отключаем видимость плоскости в Cycles
            plane.visible_diffuse = False
            plane.visible_glossy = False
            plane.visible_transmission = False
            plane.visible_volume_scatter = False
            plane.visible_shadow = False
        # Назначаем коллекцию в col_1
        context.scene.col_1 = new_collection
        self.report({'INFO'}, "Scene Domain set as col_1.")
        
        return {'FINISHED'}
class OBJECT_OT_FixMist(bpy.types.Operator):
    """Fix Mist Domain Objects by updating GeoNodes settings"""
    bl_idname = "object.fix_mist"
    bl_label = "Fix Mist Domains"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Locate mist domain objects
        domain_obj_main = None
        domain_obj_noise = None

        for obj in bpy.data.objects:
            if "Mist Domain Weather_fx_main_fog" in obj.name and not domain_obj_main:
                domain_obj_main = obj
            if "Noisy Fog Domain Weather_fx_noise_fog" in obj.name and not domain_obj_noise:
                domain_obj_noise = obj
            if domain_obj_main and domain_obj_noise:
                break  # Stop searching once both objects are found

        # Process Mist Domain Weather_fx_main_fog
        if domain_obj_main:
            modifier = next((mod for mod in domain_obj_main.modifiers if "Domain_mist" in mod.name), None)
            if modifier and modifier.node_group:
                node_group = modifier.node_group
                collection_node = next((node for node in node_group.nodes if node.label == "update_mist_condition"), None)
                if collection_node and hasattr(collection_node, "transform_space"):
                    collection_node.transform_space = 'ORIGINAL'
                    collection_node.transform_space = 'RELATIVE'
                    self.report({'INFO'}, f"Updated 'Collection Info' node for '{domain_obj_main.name}'.")
            else:
                self.report({'WARNING'}, f"No 'Domain_mist' GeoNodes modifier found on '{domain_obj_main.name}'.")

            # Adjust the object's location slightly
            domain_obj_main.location.x += 0.000001
            domain_obj_main.location.y += 0.000001
            domain_obj_main.location.z += 0.000001
            self.report({'INFO'}, f"Moved '{domain_obj_main.name}' by 0.000001 units.")

        # Process Noisy Fog Domain Weather_fx_noise_fog
        if domain_obj_noise:
            modifier = next((mod for mod in domain_obj_noise.modifiers if "Domain_mist" in mod.name), None)
            if modifier and modifier.node_group:
                node_group = modifier.node_group
                collection_node = next((node for node in node_group.nodes if node.label == "update_mist_condition"), None)
                if collection_node and hasattr(collection_node, "transform_space"):
                    collection_node.transform_space = 'ORIGINAL'
                    collection_node.transform_space = 'RELATIVE'
                    self.report({'INFO'}, f"Updated 'Collection Info' node for '{domain_obj_noise.name}'.")
            else:
                self.report({'WARNING'}, f"No 'Domain_mist' GeoNodes modifier found on '{domain_obj_noise.name}'.")

            # Adjust the object's location slightly
            domain_obj_noise.location.x += 0.000001
            domain_obj_noise.location.y += 0.000001
            domain_obj_noise.location.z += 0.000001
            self.report({'INFO'}, f"Moved '{domain_obj_noise.name}' by 0.000001 units.")

        # Ensure both objects are selectable
        if domain_obj_main and domain_obj_main.hide_select:
            domain_obj_main.hide_select = False
            self.report({'INFO'}, f"'{domain_obj_main.name}' is now selectable.")

        if domain_obj_noise and domain_obj_noise.hide_select:
            domain_obj_noise.hide_select = False
            self.report({'INFO'}, f"'{domain_obj_noise.name}' is now selectable.")

        # If no mist domains were found
        if not domain_obj_main and not domain_obj_noise:
            self.report({'ERROR'}, "No mist domain objects found in the scene.")
            return {'CANCELLED'}

        return {'FINISHED'}
class OBJECT_OT_FixRain(bpy.types.Operator):
    """Fix Rain+ Object by shifting its position and moving the timeline"""
    bl_idname = "object.fix_rain"
    bl_label = "Fix Rain"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Найти объекты с "rain+" и "Domain" в именах
        rain_obj = None
        domain_obj_main = None
        domain_obj_noise = None

        for obj in bpy.data.objects:
            if "rain+" in obj.name.lower() and not rain_obj:
                rain_obj = obj
            if "Mist Domain Weather_fx_main_fog" in obj.name and not domain_obj_main:
                domain_obj_main = obj
            if "Noisy Fog Domain Weather_fx_noise_fog" in obj.name and not domain_obj_noise:
                domain_obj_noise = obj
            if rain_obj and domain_obj_main and domain_obj_noise:
                break  # Прерываем цикл после нахождения всех объектов

        # Обработка объекта Rain+
        if rain_obj:
            rain_obj.select_set(True)
            context.view_layer.objects.active = rain_obj  # Делаем его активным
            rain_obj.location.x += 0.0001
            rain_obj.location.y += 0.0001
            rain_obj.location.z += 0.0001
            self.report({'INFO'}, f"Object '{rain_obj.name}' moved by 0.0001 units.")

        # Обработка объекта Mist Domain Weather_fx_main_fog
        if domain_obj_main:
            modifier = next((mod for mod in domain_obj_main.modifiers if "Domain_mist" in mod.name), None)
            if modifier and modifier.node_group:
                node_group = modifier.node_group
                collection_node = next((node for node in node_group.nodes if node.label == "update_mist_condition"), None)
                if collection_node and hasattr(collection_node, "transform_space"):
                    collection_node.transform_space = 'ORIGINAL'
                    collection_node.transform_space = 'RELATIVE'
                    self.report({'INFO'}, f"Updated 'Collection Info' node for '{domain_obj_main.name}'.")
            else:
                self.report({'WARNING'}, f"No 'Domain_mist' GeoNodes modifier found on '{domain_obj_main.name}'.")

        # Обработка объекта Noisy Fog Domain Weather_fx_noise_fog
        if domain_obj_noise:
            modifier = next((mod for mod in domain_obj_noise.modifiers if "Domain_mist" in mod.name), None)
            if modifier and modifier.node_group:
                node_group = modifier.node_group
                collection_node = next((node for node in node_group.nodes if node.label == "update_mist_condition"), None)
                if collection_node and hasattr(collection_node, "transform_space"):
                    collection_node.transform_space = 'ORIGINAL'
                    collection_node.transform_space = 'RELATIVE'
                    self.report({'INFO'}, f"Updated 'Collection Info' node for '{domain_obj_noise.name}'.")
            else:
                self.report({'WARNING'}, f"No 'Domain_mist' GeoNodes modifier found on '{domain_obj_noise.name}'.")

        # Если объекты не найдены, показываем ошибку
        if not rain_obj and not domain_obj_main and not domain_obj_noise:
            self.report({'ERROR'}, "No objects with 'rain+' or mist domain names found.")
            return {'CANCELLED'}

        # Перемещаем timeline на 10 кадр
        bpy.context.scene.frame_current = 10
        self.report({'INFO'}, "Timeline moved to frame 10.")

        # Перемещаем на 1 кадр
        bpy.context.scene.frame_current = 1
        self.report({'INFO'}, "Timeline moved to frame 1.")

        return {'FINISHED'}  
class OBJECT_OT_FixWindy(bpy.types.Operator):
    """Fix Windy Objects by shifting position and refreshing timeline"""
    bl_idname = "object.fix_windy"
    bl_label = "Fix Windy"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Ищем объекты
        add_precip_obj = bpy.data.objects.get("Additional Precipitation Layer")
        windy_ground_obj = bpy.data.objects.get("Windy Particles Ground")
        windy_height_obj = bpy.data.objects.get("Windy Particles Height")
        if windy_ground_obj:

            windy_ground_obj.visible_diffuse  = False
            windy_ground_obj.visible_glossy  = False
            windy_ground_obj.visible_transmission = False
            windy_ground_obj.visible_volume_scatter  = False
            windy_ground_obj.visible_shadow = False
        if windy_height_obj:

            windy_height_obj.visible_diffuse = False
            windy_height_obj.visible_glossy = False
            windy_height_obj.visible_transmission = False
            windy_height_obj.visible_volume_scatter = False
            windy_height_obj.visible_shadow = False
        # Флаги — что нашли хоть что-то
        found_something = False

        # 1) Дополнительные осадки
        if add_precip_obj:
            found_something = True
            add_precip_obj.select_set(True)
            context.view_layer.objects.active = add_precip_obj
            # Сдвигаем
            add_precip_obj.location.x += 0.0001
            add_precip_obj.location.y += 0.0001
            add_precip_obj.location.z += 0.0001
            self.report({'INFO'}, f"Object '{add_precip_obj.name}' moved by 0.0001 units.")

            # Проверяем модификатор геонодов
            gn_modifier = add_precip_obj.modifiers.get("Additional Precipitation Layer")
            if gn_modifier and gn_modifier.node_group:
                node_group = gn_modifier.node_group
                # Примерный аналог «обновления» ноды
                # (Если у вас нет конкретной ноды и логики, можно пропустить)
                collection_node = next((n for n in node_group.nodes if n.label == "update_precip_condition"), None)
                if collection_node and hasattr(collection_node, "transform_space"):
                    collection_node.transform_space = 'ORIGINAL'
                    collection_node.transform_space = 'RELATIVE'
                    self.report({'INFO'}, 
                        f"Updated 'Collection Info' node for '{add_precip_obj.name}'."
                    )
            else:
                self.report({'WARNING'}, 
                    f"No 'Additional Precipitation Layer' GeoNodes modifier found on '{add_precip_obj.name}'." 
                )

        # 2) Windy Particles Ground
        if windy_ground_obj:
            found_something = True
            windy_ground_obj.select_set(True)
            context.view_layer.objects.active = windy_ground_obj
            windy_ground_obj.location.x += 0.0001
            windy_ground_obj.location.y += 0.0001
            windy_ground_obj.location.z += 0.0001
            self.report({'INFO'}, f"Object '{windy_ground_obj.name}' moved by 0.0001 units.")

        # 3) Windy Particles Height
        if windy_height_obj:
            found_something = True
            windy_height_obj.select_set(True)
            context.view_layer.objects.active = windy_height_obj
            windy_height_obj.location.x += 0.0001
            windy_height_obj.location.y += 0.0001
            windy_height_obj.location.z += 0.0001
            self.report({'INFO'}, f"Object '{windy_height_obj.name}' moved by 0.0001 units.")

        # Если вообще ничего не нашли
        if not found_something:
            self.report({'ERROR'}, "No 'Additional Precipitation Layer' or 'Windy Particles' objects found.")
            return {'CANCELLED'}

        # Перемещаем timeline
        bpy.context.scene.frame_current = 10
        self.report({'INFO'}, "Timeline moved to frame 10.")

        bpy.context.scene.frame_current = 1
        self.report({'INFO'}, "Timeline moved to frame 1.")

        return {'FINISHED'}
class OBJECT_OT_SaveSelection(bpy.types.Operator):
    """Save selected objects for use in Mist Domainer and Create Domain"""
    bl_idname = "object.save_selection"
    bl_label = "Save Selected Objects"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        # The operator is inactive if wfx_domainer has at least one object
        return not wfx_domainer
    def execute(self, context):
        global wfx_domainer
        wfx_domainer = bpy.context.selected_objects
        self.report({'INFO'}, f"Saved {len(wfx_domainer)} selected objects for further use.")
        return {'FINISHED'}
class OBJECT_OT_RemoveFromWFXDomainer(bpy.types.Operator):
    """Remove selected objects from Mist Domainer and Create Domain"""
    bl_idname = "object.remove_from_wfx_domainer"
    bl_label = "Remove Selected from WFX Domainer"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global wfx_domainer

        if not wfx_domainer:
            self.report({'WARNING'}, "No objects are saved in 'wfx_domainer'. Nothing to remove.")
            return {'CANCELLED'}

        # Clear all objects in the wfx_domainer
        wfx_domainer.clear()
        self.report({'INFO'}, "Removed all objects from 'wfx_domainer'.")


        return {'FINISHED'}
class OBJECT_OT_MistDomainer(bpy.types.Operator):
    """Create Mist Domains based on selected objects"""
    bl_idname = "object.mist_domainer"
    bl_label = "Create Mist Domains"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global wfx_domainer

        if not wfx_domainer:
            self.report({'ERROR'}, "No objects saved in 'wfx_domainer'. Please select objects and save them first.")
            return {'CANCELLED'}

        # Find Weather FX Domain object in the scene
        weather_fx_domain = bpy.data.objects.get("Weather FX Domain")
        if not weather_fx_domain:
            self.report({'ERROR'}, "Weather FX Domain not found in the scene. Please add it first.")
            return {'CANCELLED'}

        # Get the scale of the Weather FX Domain
        domain_scale = weather_fx_domain.scale

        # Compute the bounding box and central point for the Mist Domain
        min_z = float('inf')
        sum_x = 0
        sum_y = 0
        count = 0

        for obj in wfx_domainer:
            if obj.type == 'MESH':
                obj_matrix = obj.matrix_world
                for corner in obj.bound_box:
                    corner_world = obj_matrix @ mathutils.Vector(corner)
                    min_z = min(min_z, corner_world.z)
                    sum_x += corner_world.x
                    sum_y += corner_world.y
                    count += 1

        if count == 0:
            self.report({'ERROR'}, "No valid mesh objects found in 'wfx_domainer'.")
            return {'CANCELLED'}

        # Calculate center
        avg_x = sum_x / count
        avg_y = sum_y / count
        centroid = mathutils.Vector((avg_x, avg_y, min_z))

        # Create Mist Domain Ground Weather FX
        bpy.ops.mesh.primitive_plane_add(size=1, location=centroid)
        ground_plane = bpy.context.object
        ground_plane.name = "Mist Domain Ground Weather FX"
        ground_plane.scale = domain_scale
        ground_plane.display_type = 'WIRE'
        ground_plane.show_name = True
        self.assign_transparent_material(ground_plane)
        ground_plane.visible_diffuse = False
        ground_plane.visible_glossy = False
        ground_plane.visible_transmission = False
        ground_plane.visible_volume_scatter = False
        ground_plane.visible_shadow = False
        ground_plane.location.z += -0.01
        # Create Mist Domain Height Weather FX
        """
        bpy.ops.mesh.primitive_plane_add(size=1, location=centroid + mathutils.Vector((0, 0, 150)))
        height_plane = bpy.context.object
        height_plane.name = "Mist Domain Height Weather FX"
        height_plane.scale = domain_scale
        height_plane.display_type = 'WIRE'
        height_plane.show_name = True
        height_plane.parent = ground_plane  # Make Ground the parent of Height
        self.assign_transparent_material(height_plane)
        """
        height_plane = ground_plane.copy()
        height_plane.data = ground_plane.data.copy()
        bpy.context.collection.objects.link(height_plane)

        height_plane.name = "Mist Domain Height Weather FX"
        height_plane.location.z += 50.0  # Смещение по Z на 100м (можно 150, если нужно)
        height_plane.display_type = 'WIRE'
        height_plane.show_name = True
        self.assign_transparent_material(height_plane)
        height_plane.visible_diffuse = False
        height_plane.visible_glossy = False
        height_plane.visible_transmission = False
        height_plane.visible_volume_scatter = False
        height_plane.visible_shadow = False
        driver = height_plane.driver_add("location", 0).driver  # 0 = X
        driver.type = 'SCRIPTED'
        var = driver.variables.new()
        var.name = "gx"  # ground x
        var.targets[0].id = ground_plane
        var.targets[0].data_path = "location[0]"
        driver.expression = "gx"

        # 2) Драйвер на Y
        driver = height_plane.driver_add("location", 1).driver  # 1 = Y
        driver.type = 'SCRIPTED'
        var = driver.variables.new()
        var.name = "gy"  # ground y
        var.targets[0].id = ground_plane
        var.targets[0].data_path = "location[1]"
        driver.expression = "gy"

         # Set the ground plane as the parent of the height plane

        

        # Create Mist Domain Weather FX collection
        collection_name = "Mist Domain Weather FX"
        if collection_name not in bpy.data.collections:
            new_collection = bpy.data.collections.new(collection_name)
            bpy.context.scene.collection.children.link(new_collection)
            self.report({'INFO'}, f"Created new collection: {collection_name}")
        else:
            new_collection = bpy.data.collections[collection_name]

        # Move objects to collection
        self.move_to_collection(ground_plane, new_collection, context)
        self.move_to_collection(height_plane, new_collection, context)
        
        self.report({'INFO'}, "Mist Domain Ground and Height Weather FX created and scaled to match Weather FX Domain.")
        return {'FINISHED'}

    def move_to_collection(self, obj, new_collection, context):
        """Moves an object to a specified collection."""
        for col in obj.users_collection:
            col.objects.unlink(obj)

        new_collection.objects.link(obj)
        obj.select_set(True)
        context.view_layer.objects.active = obj
        self.report({'INFO'}, f"Object '{obj.name}' added to '{new_collection.name}' collection.")
        context.scene.col_1 = new_collection

    def assign_transparent_material(self, obj):
        """Assigns a transparent material to the given object."""
        mat_name = "Mist_Transparent_Material"
        mat = bpy.data.materials.get(mat_name)

        if not mat:
            # Create new material if it doesn't exist
            mat = bpy.data.materials.new(name=mat_name)
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links

            # Clear all default nodes
            for node in nodes:
                nodes.remove(node)

            # Create necessary shader nodes
            output_node = nodes.new(type="ShaderNodeOutputMaterial")
            output_node.location = (300, 0)

            transparent_node = nodes.new(type="ShaderNodeBsdfTransparent")
            transparent_node.location = (0, 0)

            mix_node = nodes.new(type="ShaderNodeMixShader")
            mix_node.location = (150, 0)

            # Create input node for transparency control
            transparency_input = nodes.new(type="ShaderNodeValue")
            transparency_input.location = (-200, 0)
            transparency_input.outputs[0].default_value = 0.0  # Default transparency level

            # Connect nodes
            links.new(transparency_input.outputs[0], mix_node.inputs[0])
            links.new(transparent_node.outputs[0], mix_node.inputs[1])
            links.new(mix_node.outputs[0], output_node.inputs[0])

            self.report({'INFO'}, "Created new transparent material.")

        # Assign the material to the object
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat

        self.report({'INFO'}, f"Assigned transparent material to {obj.name}.")

class OBJECT_OT_ShowWfxDomainerList(bpy.types.Operator):
    """Show the list of selected wfx_domainer objects"""
    bl_idname = "object.show_wfx_domainer_list"
    bl_label = "Show wfx_domainer List"

    def execute(self, context):
        global wfx_domainer

        if not wfx_domainer:
            self.report({'ERROR'}, "No objects saved in 'wfx_domainer'. Please select objects and save them first.")
            return {'CANCELLED'}

        # Создаем pop-up с перечислением всех объектов wfx_domainer
        def draw_func(self, context):
            layout = self.layout
            layout.label(text="List of saved wfx_domainer objects:")
            for obj in wfx_domainer:
                layout.label(text=obj.name)

        bpy.context.window_manager.popup_menu(draw_func, title="wfx_domainer Objects", icon='INFO')
        return {'FINISHED'}




def update_fx_mode(self, context):
    
    if self.fx_mode == 'PROCEDURAL':
        self.use_fps_plus = False
    elif self.fx_mode == 'FPS_PLUS':
        self.use_fps_plus = True
class OBJECT_OT_SaveSelectedAsGround(bpy.types.Operator):
    """Save currently selected objects as ground_obj_weather_fx"""
    bl_idname = "weather_fx.save_selected_as_ground"
    bl_label = "Save Selected As Ground"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global ground_obj_weather_fx, object_obj_weather_fx
        selected = bpy.context.selected_objects
        if not selected:
            self.report({'WARNING'}, "No objects selected.")
            return {'CANCELLED'}

        # Фильтруем только объекты типа 'MESH'
        filtered_objects = [obj for obj in selected if obj.type == 'MESH']

        if not filtered_objects:
            self.report({'WARNING'}, "No valid mesh objects selected.")
            return {'CANCELLED'}

        # Удаляем объекты из object_obj_weather_fx, если они уже там есть
        object_obj_weather_fx = [obj for obj in object_obj_weather_fx if obj not in filtered_objects]

        # Добавляем новые объекты, избегая дублирования
        for obj in filtered_objects:
            if obj not in ground_obj_weather_fx:
                ground_obj_weather_fx.append(obj)

        self.report({'INFO'}, f"Assigned {len(ground_obj_weather_fx)} mesh object(s) as ground objects.")
        return {'FINISHED'}


class OBJECT_OT_SaveSelectedAsObjects(bpy.types.Operator):
    """Save currently selected objects as object_obj_weather_fx"""
    bl_idname = "weather_fx.save_selected_as_objects"
    bl_label = "Save Selected As Objects"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global ground_obj_weather_fx, object_obj_weather_fx
        selected = bpy.context.selected_objects
        if not selected:
            self.report({'WARNING'}, "No objects selected.")
            return {'CANCELLED'}

        # Фильтруем только объекты типа 'MESH'
        filtered_objects = [obj for obj in selected if obj.type == 'MESH']

        if not filtered_objects:
            self.report({'WARNING'}, "No valid mesh objects selected.")
            return {'CANCELLED'}

        # Удаляем объекты из ground_obj_weather_fx, если они уже там есть
        ground_obj_weather_fx = [obj for obj in ground_obj_weather_fx if obj not in filtered_objects]

        # Добавляем новые объекты, избегая дублирования
        for obj in filtered_objects:
            if obj not in object_obj_weather_fx:
                object_obj_weather_fx.append(obj)

        self.report({'INFO'}, f"Assigned {len(object_obj_weather_fx)} mesh object(s) as objects.")
        return {'FINISHED'}


class OBJECT_OT_RemoveFromGroundObjects(bpy.types.Operator):
    """Remove selected objects from ground_obj_weather_fx"""
    bl_idname = "weather_fx.remove_from_ground"
    bl_label = "Remove Selected From Ground"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global ground_obj_weather_fx, object_obj_weather_fx

        if not ground_obj_weather_fx:
            self.report({'WARNING'}, "No objects are assigned as ground objects. Nothing to remove.")
            return {'CANCELLED'}

        selected_objects = bpy.context.selected_objects
        removed_count = 0

        for obj in selected_objects:
            if obj in ground_obj_weather_fx:
                ground_obj_weather_fx.remove(obj)
                removed_count += 1

            # Также проверяем object_obj_weather_fx, чтобы объект не оставался в обоих списках
            if obj in object_obj_weather_fx:
                object_obj_weather_fx.remove(obj)

        if removed_count > 0:
            self.report({'INFO'}, f"Removed {removed_count} object(s) from ground objects.")
        else:
            self.report({'WARNING'}, "No selected objects were found in ground_obj_weather_fx.")

        return {'FINISHED'}
class OBJECT_OT_RemoveFromObjects(bpy.types.Operator):
    """Remove selected objects from object_obj_weather_fx"""
    bl_idname = "weather_fx.remove_from_objects"
    bl_label = "Remove Selected From Objects"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global object_obj_weather_fx

        if not object_obj_weather_fx:
            self.report({'WARNING'}, "No objects are assigned as objects. Nothing to remove.")
            return {'CANCELLED'}

        selected_objects = bpy.context.selected_objects
        removed_count = 0

        for obj in selected_objects:
            if obj in object_obj_weather_fx:
                object_obj_weather_fx.remove(obj)
                removed_count += 1

        if removed_count > 0:
            self.report({'INFO'}, f"Removed {removed_count} object(s) from object objects.")
        else:
            self.report({'WARNING'}, "No selected objects were found in object_obj_weather_fx.")

        return {'FINISHED'}

def is_valid_object(obj):
   
    if not obj:
        return False
    try:
        # Если объект удалён, при доступе к obj.name будет ReferenceError
        return obj.name in bpy.data.objects
    except ReferenceError:
        return False


class OBJECT_OT_HighlightGround(bpy.types.Operator):
    """Highlight all ground_obj_weather_fx objects (stored as Object)"""
    bl_idname = "weather_fx.highlight_ground"
    bl_label = "Highlight Selected As Ground"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global ground_obj_weather_fx

        # 1. Фильтруем, убираем уже удалённые объекты
        ground_obj_weather_fx = [obj for obj in ground_obj_weather_fx if is_valid_object(obj)]

        if not ground_obj_weather_fx:
            self.report({'WARNING'}, "No valid ground objects to highlight.")
            return {'CANCELLED'}

        bpy.ops.object.select_all(action='DESELECT')

        # 2. Выделяем живые объекты
        for obj in ground_obj_weather_fx:
            # Тут мы уверены, что obj.name не упадёт
            obj.select_set(True)

        self.report({'INFO'}, "Highlighted ground objects.")
        return {'FINISHED'}


class OBJECT_OT_HighlightObjects(bpy.types.Operator):
    """Highlight all object_obj_weather_fx objects (stored as Object)"""
    bl_idname = "weather_fx.highlight_objects"
    bl_label = "Highlight Selected As Objects"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global object_obj_weather_fx

        # 1. Фильтруем список, убираем уже удалённые объекты
        object_obj_weather_fx = [obj for obj in object_obj_weather_fx if is_valid_object(obj)]

        if not object_obj_weather_fx:
            self.report({'WARNING'}, "No valid objects to highlight.")
            return {'CANCELLED'}

        # 2. Снимаем выделение со всех объектов
        bpy.ops.object.select_all(action='DESELECT')

        # 3. Выделяем все живые объекты
        for obj in object_obj_weather_fx:
            # Тут мы можем безопасно обращаться к obj и obj.name
            obj.select_set(True)

        self.report({'INFO'}, "Highlighted objects.")
        return {'FINISHED'}



class OBJECT_OT_SelectProblematic(bpy.types.Operator):
    """Select object that had material problem"""
    bl_idname = "weather_fx.select_problematic"
    bl_label = "Select Problematic Object"

    obj_name: bpy.props.StringProperty()

    def execute(self, context):
        if self.obj_name in bpy.data.objects:
            bpy.ops.object.select_all(action='DESELECT')
            bpy.data.objects[self.obj_name].select_set(True)
            context.view_layer.objects.active = bpy.data.objects[self.obj_name]
            self.report({'INFO'}, f"Selected object: {self.obj_name}")
        else:
            self.report({'ERROR'}, f"Object {self.obj_name} not found.")
            return {'CANCELLED'}

        return {'FINISHED'}


class OBJECT_OT_AddWeatherFXGroundShader(bpy.types.Operator):
    bl_idname = "weather_fx.add_ground_shader"
    bl_label = "Add Weather FX Ground Shader"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        weather_fx_problems.clear()

        addon_directory = os.path.dirname(__file__)
        source_blend_path = os.path.join(addon_directory, "source.blend")

        if not os.path.exists(source_blend_path):
            self.report({'ERROR'}, f"Source file '{source_blend_path}' not found.")
            return {'CANCELLED'}

        with bpy.data.libraries.load(source_blend_path, link=False) as (data_from, data_to):
            required_node_groups = [
                "Weather_FX GeoNodes Attributes",
                "Triplanar Projection Weather_FX",
                "Ground_Shader_Weather_FX"
            ]
            data_to.node_groups = [
                ng_name for ng_name in required_node_groups
                if ng_name in data_from.node_groups
            ]

        for obj in ground_obj_weather_fx:
            if obj and obj.name in bpy.data.objects:
                # Add geo-node modifiers
                for modifier_name in ["Weather_FX GeoNodes Attributes", "Triplanar Projection Weather_FX"]:
                    ng = bpy.data.node_groups.get(modifier_name, None)
                    if ng:
                        existing_modifier = next(
                            (m for m in obj.modifiers if m.type == 'NODES' and m.name == modifier_name),
                            None
                        )
                        if not existing_modifier:
                            modifier = obj.modifiers.new(name=modifier_name, type='NODES')
                            modifier.node_group = ng
                    else:
                        self.report({'WARNING'}, f"Node group '{modifier_name}' not found.")

                # For each material
                for slot in obj.material_slots:
                    mat = slot.material
                    if not mat:
                        weather_fx_problems.append((obj.name, "No Material"))
                        continue

                    shader_ng = bpy.data.node_groups.get("Ground_Shader_Weather_FX", None)
                    if not shader_ng:
                        weather_fx_problems.append((obj.name, mat.name))
                        continue

                    node_tree = mat.node_tree
                    ground_fx_node = node_tree.nodes.new('ShaderNodeGroup')
                    ground_fx_node.node_tree = shader_ng
                    ground_fx_node.location = (0, 0)
                    
        if weather_fx_problems:
            self.report({'WARNING'}, f"{len(weather_fx_problems)} materials had issues.")
        else:
            self.report({'INFO'}, "GeoNodes modifiers and Ground Shader node group added successfully.")
        return {'FINISHED'}
    
class OBJECT_OT_AddWeatherFXGroundShader_FPS_Plus(bpy.types.Operator):
    bl_idname = "weather_fx.add_ground_shader_fps_plus"
    bl_label = "Add Weather FX FPS Plus Ground Shader"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global ground_obj_weather_fx
        weather_fx_problems.clear()

        # 1. ФИЛЬТРУЕМ СПИСОК, УБИРАЕМ 'МЕРТВЫЕ' ССЫЛКИ
        valid_objects = []
        for obj in ground_obj_weather_fx:
            if self.is_valid_object(obj):
                valid_objects.append(obj)
        ground_obj_weather_fx = valid_objects

        addon_directory = os.path.dirname(__file__)
        source_blend_path = os.path.join(addon_directory, "source.blend")

        if not os.path.exists(source_blend_path):
            self.report({'ERROR'}, f"Source file '{source_blend_path}' not found.")
            return {'CANCELLED'}

        # Загрузим нужные NodeGroups
        with bpy.data.libraries.load(source_blend_path, link=False) as (data_from, data_to):
            required_node_groups = [
                "Weather_FX GeoNodes Attributes",
                "Triplanar Projection Weather_FX",
                "FPS+_Ground_Shader_Weather_FX"
            ]
            data_to.node_groups = [
                ng_name for ng_name in required_node_groups
                if ng_name in data_from.node_groups
            ]

        # 2. СНИМАЕМ ВЫДЕЛЕНИЕ
        bpy.ops.object.select_all(action='DESELECT')

        # 3. ВЫДЕЛЯЕМ ВСЕ ВАЛИДНЫЕ ОБЪЕКТЫ
        for obj in ground_obj_weather_fx:
            obj.select_set(True)

        # 4. ДЕЛАЕМ МАТЕРИАЛЫ УНИКАЛЬНЫМИ
        bpy.ops.object.make_single_user(
            type='SELECTED_OBJECTS',
            object=False,
            obdata=False,
            material=True,
            animation=False,
            obdata_animation=False
        )

        # 5. ЦИКЛ ПО КАЖДОМУ ОБЪЕКТУ
        for obj in ground_obj_weather_fx:
            # a) ПРОВЕРКА, что это MESH
            if obj.type != 'MESH':
                self.report({'WARNING'}, f"Object '{obj.name}' is not a MESH. Skipping.")
                continue

            # b) ПРОВЕРКА, есть ли материалы
            if not obj.data.materials:
                self.report({'WARNING'}, f"Object '{obj.name}' has no materials. Skipping.")
                continue

            # c) Добавляем нужные гео-ноды (если они найдены)
            for modifier_name in ["Weather_FX GeoNodes Attributes", "Triplanar Projection Weather_FX"]:
                ng = bpy.data.node_groups.get(modifier_name, None)
                if ng:
                    existing_modifier = next(
                        (m for m in obj.modifiers if m.type == 'NODES' and m.name == modifier_name),
                        None
                    )
                    if not existing_modifier:
                        modifier = obj.modifiers.new(name=modifier_name, type='NODES')
                        modifier.node_group = ng
                else:
                    self.report({'WARNING'}, f"Node group '{modifier_name}' not found.")

            # d) Создаём узел 'FPS+_Ground_Shader_Weather_FX' во всех «подходящих» материалах
            for slot in obj.material_slots:
                mat = slot.material

                # 1. Если нет материала
                if not mat:
                    weather_fx_problems.append((obj.name, "No Material"))
                    continue

                # 2. Если материал не использует ноды
                if not mat.use_nodes:
                    mat.use_nodes = True  # Можно автоматически включить
                    if not mat.node_tree:
                        weather_fx_problems.append((obj.name, f"{mat.name}: no node_tree"))
                        continue

                node_tree = mat.node_tree
                if not node_tree:
                    weather_fx_problems.append((obj.name, f"{mat.name}: node_tree is None"))
                    continue

                # (опционально) проверяем наличие Principled BSDF, если нужно
                # has_principled = any(n for n in node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                # if not has_principled:
                #    self.report({'WARNING'}, f"Material '{mat.name}' on '{obj.name}' has no Principled BSDF. Skipping.")
                #    continue

                # 3. Ищем группу 'FPS+_Ground_Shader_Weather_FX'
                shader_ng = bpy.data.node_groups.get("FPS+_Ground_Shader_Weather_FX")
                if not shader_ng:
                    weather_fx_problems.append((obj.name, mat.name))
                    continue

                # 4. Создаём ноду
                ground_fx_node = node_tree.nodes.new('ShaderNodeGroup')
                ground_fx_node.node_tree = shader_ng
                ground_fx_node.location = (0, 0)

        # Если были проблемы
        if weather_fx_problems:
            self.report({'WARNING'}, f"{len(weather_fx_problems)} materials had issues.")
        else:
            self.report({'INFO'}, "GeoNodes modifiers and Ground Shader node group added successfully.")

        return {'FINISHED'}

    def is_valid_object(self, obj):
        
        if not obj:
            return False
        try:
            if obj.name in bpy.data.objects:
                return True
        except ReferenceError:
            return False
        return False

class OBJECT_OT_AddWeatherFXObjectShader(bpy.types.Operator):
    bl_idname = "weather_fx.add_object_shader_fps_plus"
    bl_label = "Add Weather FX FPS Plus Ground Shader"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        global object_obj_weather_fx
        weather_fx_problems.clear()

        # 1) Фильтруем список объектов, удаляем "мёртвые" ссылки
        object_obj_weather_fx = [obj for obj in object_obj_weather_fx if is_valid_object(obj)]

        addon_directory = os.path.dirname(__file__)
        source_blend_path = os.path.join(addon_directory, "source.blend")

        if not os.path.exists(source_blend_path):
            self.report({'ERROR'}, f"Source file '{source_blend_path}' not found.")
            return {'CANCELLED'}

        # Загрузка необходимых групп нодов из source.blend
        with bpy.data.libraries.load(source_blend_path, link=False) as (data_from, data_to):
            required_node_groups = [
                "Weather_FX GeoNodes Attributes",
                "Triplanar Projection Weather_FX",
                "Object_Shader_Weather_FX"
            ]
            data_to.node_groups = [
                ng_name for ng_name in required_node_groups
                if ng_name in data_from.node_groups
            ]

        # 2) Снимаем выделение и выделяем объекты (уже отфильтрованные)
        bpy.ops.object.select_all(action='DESELECT')
        for obj in object_obj_weather_fx:
            obj.select_set(True)

        # 3) Делаем материалы уникальными
        bpy.ops.object.make_single_user(
            type='SELECTED_OBJECTS',
            object=False,
            obdata=False,
            material=True,
            animation=False,
            obdata_animation=False
        )

        # 4) Для каждого объекта добавляем гео-ноды и шейдер
        for obj in object_obj_weather_fx:
            # Пропускаем, если объект не MESH
            if obj.type != 'MESH':
                self.report({'WARNING'}, f"Object '{obj.name}' is not a MESH. Skipping.")
                continue

            # Пропускаем, если нет материалов
            if not obj.data.materials:
                self.report({'WARNING'}, f"Object '{obj.name}' has no materials. Skipping.")
                continue

            # a) Добавляем/проверяем гео-ноды
            for modifier_name in ["Weather_FX GeoNodes Attributes", "Triplanar Projection Weather_FX"]:
                ng = bpy.data.node_groups.get(modifier_name, None)
                if ng:
                    # Проверяем, есть ли уже такой модификатор
                    existing_modifier = next(
                        (m for m in obj.modifiers if m.type == 'NODES' and m.name == modifier_name),
                        None
                    )
                    if not existing_modifier:
                        modifier = obj.modifiers.new(name=modifier_name, type='NODES')
                        modifier.node_group = ng
                else:
                    self.report({'WARNING'}, f"Node group '{modifier_name}' not found.")

            # b) Добавляем узел 'Object_Shader_Weather_FX' во все валидные материалы объекта
            for slot in obj.material_slots:
                mat = slot.material
                # 1. Если нет материала
                if not mat:
                    weather_fx_problems.append((obj.name, "No Material"))
                    continue

                # 2. Если материал не использует ноды
                if not mat.use_nodes:
                    # Можно включить mat.use_nodes = True, или просто пропустить
                    mat.use_nodes = True  # <- Можно автоматически включить
                    if not mat.node_tree:  # если всё ещё None, то пропустим
                        weather_fx_problems.append((obj.name, mat.name + ": no node_tree"))
                        continue

                node_tree = mat.node_tree
                if not node_tree:
                    # Без node_tree ничего не сделать
                    weather_fx_problems.append((obj.name, mat.name + ": node_tree is None"))
                    continue

                # 3. Проверяем, есть ли хотя бы один Principled BSDF (по желанию)
                has_principled = any(n for n in node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                if not has_principled:
                    self.report({'WARNING'}, f"Material '{mat.name}' on '{obj.name}' has no Principled BSDF. Skipping.")
                    continue

                # 4. Всё в порядке, добавляем 'Object_Shader_Weather_FX'
                shader_ng = bpy.data.node_groups.get("Object_Shader_Weather_FX", None)
                if not shader_ng:
                    weather_fx_problems.append((obj.name, mat.name))
                    continue

                # Создаём ноду
                new_fx_node = node_tree.nodes.new('ShaderNodeGroup')
                new_fx_node.node_tree = shader_ng
                new_fx_node.location = (0, 0)

        # 5) Сообщаем результат
        if weather_fx_problems:
            self.report({'WARNING'}, f"{len(weather_fx_problems)} materials had issues.")
        else:
            self.report({'INFO'}, "GeoNodes modifiers and Object Shader node group added successfully.")

        return {'FINISHED'}
    
class OBJECT_OT_RemoveAllWeatherFXNodes(bpy.types.Operator):
   
    bl_idname = "object.remove_all_weather_fx_nodes"
    bl_label = "Remove All Weather FX Nodes"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Перебираем все объекты сцены
        count_removed = 0
        for obj in bpy.data.objects:
            # Проверяем, есть ли у объекта материалы
            if not getattr(obj.data, "materials", None):
                continue

            for mat in obj.data.materials:
                if not mat or not mat.node_tree:
                    continue

                node_tree = mat.node_tree

                # Находим все узлы Weather FX (Ground / Object)
                fx_nodes = [
                    n for n in node_tree.nodes
                    if (n.type == 'GROUP' and n.node_tree and
                        n.node_tree.name in ["FPS+_Ground_Shader_Weather_FX", "Object_Shader_Weather_FX"])
                ]
                if not fx_nodes:
                    continue

                # Ищем первый Principled BSDF (упрощённо)
                principled = next((n for n in node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)

                # Для каждого узла Weather FX собираем исходящие линки
                for fx_node in fx_nodes:
                    outgoing_links = []
                    for link in node_tree.links:
                        if link.from_node == fx_node:
                            outgoing_links.append(link)

                    # Удаляем сам Weather FX node
                    node_tree.nodes.remove(fx_node)
                    count_removed += 1

                    # Если есть Principled, подключаем его outputs[0] куда раньше был Weather FX
                    if principled and len(principled.outputs) > 0:
                        for old_link in outgoing_links:
                            to_node   = old_link.to_node
                            to_socket = old_link.to_socket
                            # Создаём новый линк: principled.outputs[0] → to_socket
                            node_tree.links.new(principled.outputs[0], to_socket)

        self.report({'INFO'}, f"Removed {count_removed} Weather FX nodes. Principled reconnected as fallback.")
        return {'FINISHED'}
class OBJECT_OT_RestoreAllWeatherFX(bpy.types.Operator):
   
    bl_idname = "object.restore_all_weather_fx"
    bl_label = "Restore All Weather FX"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        removed_count = 0
        # Проходим по всем объектам сцены
        for obj in bpy.data.objects:
            mats = getattr(obj.data, "materials", None)
            if not mats:
                continue

            for mat in mats:
                if not mat or not mat.node_tree:
                    continue

                node_tree = mat.node_tree

                # Ищем Weather FX ноды (Ground/Object)
                fx_nodes = [
                    n for n in node_tree.nodes
                    if (n.type == 'GROUP'
                        and n.node_tree
                        and n.node_tree.name in ["FPS+_Ground_Shader_Weather_FX", "Object_Shader_Weather_FX"])
                ]
                for fx_node in fx_nodes:
                    restore_weather_fx_node(node_tree, fx_node)
                    removed_count += 1

        self.report({'INFO'}, f"Removed {removed_count} Weather FX nodes, Principled reconnected.")
        return {'FINISHED'} 
def find_all_principled_bsdfs(node_tree):
    
    return [n for n in node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
def restore_weather_fx_node(node_tree, fx_node):
    
    bsdf_name = fx_node.get("original_bsdf", None)
    # Если нет привязки, просто удаляем ноду
    if not bsdf_name:
        node_tree.nodes.remove(fx_node)
        return

    bsdf_node = node_tree.nodes.get(bsdf_name)
    if not bsdf_node:
        # Principled уже удалён / переименован, удаляем fx_node
        node_tree.nodes.remove(fx_node)
        return

    # Сохраняем инфу, куда вёл fx_node (to_node, to_socket)
    outgoing = []
    for link in node_tree.links:
        if link.from_node == fx_node:
            outgoing.append((link.to_node, link.to_socket))

    # Удаляем сам fx_node (Blender автоматически удалит линки)
    node_tree.nodes.remove(fx_node)

    # Создаём новые линки: bsdf_node.outputs[0] → (to_node, to_socket)
    if len(bsdf_node.outputs) > 0:
        for (to_node, to_socket) in outgoing:
            node_tree.links.new(bsdf_node.outputs[0], to_socket)
def copy_input_links_bsdf_to_ground(node_tree, bsdf_node, ground_node):
    
    # Base Color → input[0]
    base_color_socket = bsdf_node.inputs.get("Base Color", None)
    if base_color_socket and base_color_socket.is_linked:
        link = base_color_socket.links[0]
        node_tree.links.new(link.from_node.outputs[link.from_socket.name], ground_node.inputs[0])
    # Roughness → input[3], иначе (если не связано) можно подключить Base Color
    rough_socket = bsdf_node.inputs.get("Roughness", None)
    if rough_socket and rough_socket.is_linked:
        link = rough_socket.links[0]
        node_tree.links.new(link.from_node.outputs[link.from_socket.name], ground_node.inputs[3])
    else:
        # Если нет Roughness, можно подключить Base Color
        if base_color_socket and base_color_socket.is_linked:
            link = base_color_socket.links[0]
            node_tree.links.new(link.from_node.outputs[link.from_socket.name], ground_node.inputs[3])

    # Metallic → input[4]
    metallic_socket = bsdf_node.inputs.get("Metallic", None)
    if metallic_socket and metallic_socket.is_linked:
        link = metallic_socket.links[0]
        node_tree.links.new(link.from_node.outputs[link.from_socket.name], ground_node.inputs[4])

    # Alpha → input[10]
    alpha_socket = bsdf_node.inputs.get("Alpha", None)
    if alpha_socket and alpha_socket.is_linked:
        link = alpha_socket.links[0]
        node_tree.links.new(link.from_node.outputs[link.from_socket.name], ground_node.inputs[10])

    # Normal → (Bump/Normal) → inputs[1] / [2]
    normal_socket = bsdf_node.inputs.get("Normal", None)
    if normal_socket and normal_socket.is_linked:
        link = normal_socket.links[0]
        normal_node = link.from_node

        if normal_node.type == 'NORMAL_MAP':
            # Normal Map → ground_node.inputs[2]
            color_input = normal_node.inputs.get("Color", None)
            if color_input and color_input.is_linked:
                link2 = color_input.links[0]
                node_tree.links.new(link2.from_node.outputs[link2.from_socket.name], ground_node.inputs[2])
        elif normal_node.type == 'BUMP':
            # Bump Map → ground_node.inputs[1]
            height_input = normal_node.inputs.get("Height", None)
            if height_input and height_input.is_linked:
                link2 = height_input.links[0]
                node_tree.links.new(link2.from_node.outputs[link2.from_socket.name], ground_node.inputs[1])
            else:
                # Нет Height → fallback Base Color
                if base_color_socket and base_color_socket.is_linked:
                    link2 = base_color_socket.links[0]
                    node_tree.links.new(link2.from_node.outputs[link2.from_socket.name], ground_node.inputs[1])
        else:
            # Иначе нет Bump/Normal Map → fallback
            if base_color_socket and base_color_socket.is_linked:
                link2 = base_color_socket.links[0]
                node_tree.links.new(link2.from_node.outputs[link2.from_socket.name], ground_node.inputs[1])

    # Transmission → input[8] (если у Principled есть "Transmission")
    trans_socket = bsdf_node.inputs.get("Transmission", None)
    if trans_socket and trans_socket.is_linked:
        link = trans_socket.links[0]
        node_tree.links.new(link.from_node.outputs[link.from_socket.name], ground_node.inputs[8])
    if not ground_node.inputs[1].links:
        # Ни Bump, ни Normal не задействованы
        if base_color_socket and base_color_socket.is_linked:
            link_bc = base_color_socket.links[0]
            node_tree.links.new(link_bc.from_node.outputs[link_bc.from_socket.name], ground_node.inputs[1])

def find_mix_input_index(node_tree, bsdf_node):
    
    for link in node_tree.links:
        if link.from_node == bsdf_node:
            # Ищем, ведёт ли это к MIX_SHADER
            if link.to_node.type == 'MIX_SHADER':
                # Какой индекс входа? Обычно inputs[0] и inputs[1]
                if link.to_socket.name == "Shader":
                    # Узнаём, это Shader1 или Shader2
                    # (Blender обычно пишет сокеты "Shader", а индекс определяем по списку to_node.inputs[:2])
                    # Упрощённо: найдём индекс
                    for i, inp in enumerate(link.to_node.inputs[:2]):
                        if inp == link.to_socket:
                            return (link.to_node, i)
    return (None, None)
def replace_principled_with_ground(node_tree, bsdf_node, ground_node):
    
    # Запоминаем, какой Principled мы заменяем
    ground_node["original_bsdf"] = bsdf_node.name

    outgoing_links = []
    for link in node_tree.links:
        if link.from_node == bsdf_node:
            outgoing_links.append(link)
    # Ищем Mix Shader, куда подключён Principled
    mix_node, mix_index = find_mix_input_index(node_tree, bsdf_node)
    if mix_node:
        ground_node["mix_input_index"] = mix_index
    else:
        ground_node["mix_input_index"] = -1  # значит, Principled не в Mix
    # Перенаправляем все линки на выход Ground Node
    for old_link in outgoing_links:
        to_node = old_link.to_node
        to_socket = old_link.to_socket
        # Удаляем link Principled -> ...
        node_tree.links.remove(old_link)
        # Создаём link Ground Node -> ...
        node_tree.links.new(ground_node.outputs[0], to_socket)

def remove_or_mute_node(node_tree, node):
    
    node_tree.nodes.remove(node)

def gather_reachable_nodes(node, visited=None):
    
    if visited is None:
        visited = set()
    if node in visited:
        return visited
    visited.add(node)
    # Для каждого входа ноды, смотрим все ссылки, идём к from_node
    for input_socket in node.inputs:
        for link in input_socket.links:
            from_node = link.from_node
            gather_reachable_nodes(from_node, visited)
    return visited


def cleanup_unused_fps_plus_nodes():
    
    global ground_obj_weather_fx

    if not ground_obj_weather_fx:
        print("No objects in ground_obj_weather_fx. Nothing to clean.")
        return

    for obj in ground_obj_weather_fx:
        # Проверяем, что объект живой, имеет материалы
        if not obj or not getattr(obj.data, "materials", None):
            continue

        for mat in obj.data.materials:
            if not mat or not mat.node_tree:
                continue

            node_tree = mat.node_tree
            # Ищем выходной узел Material Output
            mat_out = next((n for n in node_tree.nodes if n.type == 'OUTPUT_MATERIAL'), None)
            if not mat_out:
                continue

            # Собираем все реально используемые ноды
            visited = gather_reachable_nodes(mat_out, set())

            # Удаляем ненужные FPS+_Ground_Shader_Weather_FX
            # не попавшие в visited
            for node in list(node_tree.nodes):  # list(...) чтобы безопасно удалять
                if (node.type == 'GROUP'
                    and node.node_tree
                    and node.node_tree.name == "FPS+_Ground_Shader_Weather_FX"
                    and node not in visited):
                    node_tree.nodes.remove(node)
                    print(f"Removed unused '{node.name}' from material '{mat.name}'.")

class OBJECT_OT_SimplifyGroundShaderAllMats_FPS_Plus(bpy.types.Operator):
    """Apply Ground Shader Setup to All Materials on All Objects in ground_obj_weather_fx"""
    bl_idname = "object.simplify_ground_shader_all_mats_fps_plus"
    bl_label = "Simplify Ground Shader Setup (All Mats)"
    bl_options = {'REGISTER', 'UNDO'}

    problematic_mats_wfx = []

    def execute(self, context):
        global ground_obj_weather_fx

        if not ground_obj_weather_fx:
            self.report({'ERROR'}, "No objects in ground_obj_weather_fx.")
            return {'CANCELLED'}

        ground_shader_ng = bpy.data.node_groups.get("FPS+_Ground_Shader_Weather_FX")
        if not ground_shader_ng:
            self.report({'ERROR'}, "Node Group 'FPS+_Ground_Shader_Weather_FX' not found.")
            return {'CANCELLED'}

        for obj in ground_obj_weather_fx:
            if not obj or not getattr(obj.data, "materials", None):
                continue

            for mat in obj.data.materials:
                if not mat or not mat.node_tree:
                    continue

                node_tree = mat.node_tree
                # Находим все Principled BSDF
                bsdf_nodes = find_all_principled_bsdfs(node_tree)
                if not bsdf_nodes:
                    # Нет Principled → пропускаем
                    continue

                # Для каждого Principled создаём Ground Node
                for bsdf_node in bsdf_nodes:
                    # Создаём
                    ground_node = node_tree.nodes.new('ShaderNodeGroup')
                    ground_node.node_tree = ground_shader_ng
                    ground_node.label = "FPS+_Ground_Shader"
                    ground_node.location.x = bsdf_node.location.x + 300
                    ground_node.location.y = bsdf_node.location.y

                    # Копируем входные линки (BaseColor, Roughness, Normal...)
                    copy_input_links_bsdf_to_ground(node_tree, bsdf_node, ground_node)

                    # Заменяем исходящие линки Principled -> ... на Ground Node
                    replace_principled_with_ground(node_tree, bsdf_node, ground_node)
                    
                    
        gather_reachable_nodes
        
        cleanup_unused_fps_plus_nodes
                    # 4) Удаляем старый узел Principled
                   # remove_or_mute_node(node_tree, bsdf_node)

        self.report({'INFO'}, "Simplified ground shader setup completed for all objects (including multi-Principled).")
        return {'FINISHED'}
    def get_node_default(self, node):
        if node.outputs and hasattr(node.outputs[0], "default_value"):
            return node.outputs[0].default_value
        return (1, 1, 1, 1)
    
class OBJECT_OT_SimplifyGroundShaderAllMats(bpy.types.Operator):
    """Apply Ground Shader Setup to All Materials on the Active Object"""
    bl_idname = "object.simplify_ground_shader_all_mats"
    bl_label = "Simplify Ground Shader Setup (All Mats)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        if not ground_obj_weather_fx:
            self.report({'ERROR'}, "No objects in ground_obj_weather_fx.")
            return {'CANCELLED'}

        for obj in ground_obj_weather_fx:
            if not obj or not obj.data.materials:
                self.report({'WARNING'}, f"Object '{obj.name}' has no materials. Skipping.")
                continue

            for mat in obj.data.materials:
                if not mat or not mat.node_tree:
                    continue

                node_tree = mat.node_tree

                # Step 1: Find Material Output node and label it
                material_output = next((n for n in node_tree.nodes if n.type == 'OUTPUT_MATERIAL'), None)
                if material_output:
                    material_output.label = "mat_output_weather_wfx"

                # Step 2: Find Principled BSDF connected to Material Output and label it
                principled_bsdf = None
                if material_output and material_output.inputs["Surface"].is_linked:
                    linked_node = material_output.inputs["Surface"].links[0].from_node
                    if linked_node.type == 'BSDF_PRINCIPLED':
                        principled_bsdf = linked_node
                        principled_bsdf.label = "principled_bsdf_weather_wfx"

                # Step 3: Find existing Ground_Shader_Weather_FX node
                ground_shader_node = next(
                    (n for n in node_tree.nodes if n.type == 'GROUP' and n.node_tree.name == "Ground_Shader_Weather_FX"),
                    None
                )
                if not ground_shader_node:
                    self.report({'WARNING'}, f"'Ground_Shader_Weather_FX' node not found in material '{mat.name}'. Skipping.")
                    continue

                # Connect Ground Shader node to Material Output
                if material_output:
                    # Remove existing connection to Surface input
                    if material_output.inputs["Surface"].is_linked:
                        node_tree.links.remove(material_output.inputs["Surface"].links[0])
                    # Connect Ground Shader's output to Material Output's Surface input
                    node_tree.links.new(ground_shader_node.outputs[0], material_output.inputs["Surface"])

                # Step 4: Handle Base Color Input
                if principled_bsdf:
                    base_color_input = principled_bsdf.inputs["Base Color"]
                    if base_color_input.is_linked:
                        base_color_source = base_color_input.links[0].from_node
                        if ground_shader_node.inputs[0].is_linked:
                            node_tree.links.remove(ground_shader_node.inputs[0].links[0])
                        node_tree.links.new(base_color_source.outputs[0], ground_shader_node.inputs[0])

                # Step 5: Handle Roughness Input
                if principled_bsdf:
                    roughness_input = principled_bsdf.inputs["Roughness"]
                    if roughness_input.is_linked:
                        roughness_source = roughness_input.links[0].from_node
                        if ground_shader_node.inputs[3].is_linked:
                            node_tree.links.remove(ground_shader_node.inputs[3].links[0])
                        node_tree.links.new(roughness_source.outputs[0], ground_shader_node.inputs[3])
                # Step 5.5: Handle metallic Input
                if principled_bsdf:
                    metallic_input = principled_bsdf.inputs["Metallic"]
                    if metallic_input.is_linked:
                        metallic_source = metallic_input.links[0].from_node
                        if ground_shader_node.inputs[6].is_linked:
                            node_tree.links.remove(ground_shader_node.inputs[6].links[0])
                        node_tree.links.new(metallic_source.outputs[0], ground_shader_node.inputs[6])
                # Step 5.6: Handle alpha Input
                if principled_bsdf:
                    alpha_input = principled_bsdf.inputs["Alpha"]
                    if alpha_input.is_linked:
                        alpha_source = alpha_input.links[0].from_node
                        if ground_shader_node.inputs[7].is_linked:
                            node_tree.links.remove(ground_shader_node.inputs[7].links[0])
                        node_tree.links.new(alpha_source.outputs[0], ground_shader_node.inputs[7])              

                # Step 6: Handle Normal/Bump Map Inputs
                if principled_bsdf:
                    normal_input = principled_bsdf.inputs["Normal"]
                    normal_map_weather_wfx = None
                    bump_map_weather_wfx = None

                    if normal_input.is_linked:
                        normal_source = normal_input.links[0].from_node
                        if normal_source.type == 'NORMAL_MAP':
                            normal_map_weather_wfx = normal_source
                            normal_map_weather_wfx.label = "normal_map_weather_wfx"
                        elif normal_source.type == 'BUMP':
                            bump_map_weather_wfx = normal_source
                            bump_map_weather_wfx.label = "bump_map_weather_wfx"

                    # Handle Bump Map
                    if bump_map_weather_wfx and bump_map_weather_wfx.inputs["Height"].is_linked:
                        bump_height_source = bump_map_weather_wfx.inputs["Height"].links[0].from_node
                        if ground_shader_node.inputs[1].is_linked:
                            node_tree.links.remove(ground_shader_node.inputs[1].links[0])
                        node_tree.links.new(bump_height_source.outputs[0], ground_shader_node.inputs[1])

                    # Handle Normal Map
                    if normal_map_weather_wfx and normal_map_weather_wfx.inputs["Color"].is_linked:
                        normal_color_source = normal_map_weather_wfx.inputs["Color"].links[0].from_node
                        if ground_shader_node.inputs[2].is_linked:
                            node_tree.links.remove(ground_shader_node.inputs[2].links[0])
                        node_tree.links.new(normal_color_source.outputs[0], ground_shader_node.inputs[2])

        self.report({'INFO'}, "Simplified ground shader setup completed for all objects in ground_obj_weather_fx.")
        return {'FINISHED'}

    def get_node_default(self, node):
        if node.outputs and hasattr(node.outputs[0], "default_value"):
            return node.outputs[0].default_value
        return (1, 1, 1, 1)




def find_all_principled_bsdfs(node_tree):
    """
    Возвращает список всех нод Principled BSDF в node_tree.
    """
    return [n for n in node_tree.nodes if n.type == 'BSDF_PRINCIPLED']


def copy_input_links_bsdf_to_object_shader(node_tree, bsdf_node, object_shader_node):
    
    base_color = bsdf_node.inputs.get("Base Color")
    roughness  = bsdf_node.inputs.get("Roughness")
    metallic   = bsdf_node.inputs.get("Metallic")
    alpha      = bsdf_node.inputs.get("Alpha")
    normal     = bsdf_node.inputs.get("Normal")
    transmission = bsdf_node.inputs[18] if len(bsdf_node.inputs) > 18 else None

    # --- Base Color → [0] ---
    base_color_linked = False
    base_color_source = None
    if base_color and base_color.is_linked:
        link = base_color.links[0]
        node_tree.links.new(link.from_node.outputs[link.from_socket.name], object_shader_node.inputs[0])
        base_color_linked = True
        base_color_source = link.from_node

    # --- Roughness → [2] (fallback BaseColor) ---
    if roughness and roughness.is_linked:
        link = roughness.links[0]
        node_tree.links.new(link.from_node.outputs[link.from_socket.name], object_shader_node.inputs[2])
    else:
        # Fallback
        if base_color_linked:
            node_tree.links.new(base_color_source.outputs[0], object_shader_node.inputs[2])

    # --- Metallic → [1] ---
    if metallic and metallic.is_linked:
        link = metallic.links[0]
        node_tree.links.new(link.from_node.outputs[link.from_socket.name], object_shader_node.inputs[1])

    # --- Alpha → [5] ---
    if alpha and alpha.is_linked:
        link = alpha.links[0]
        node_tree.links.new(link.from_node.outputs[link.from_socket.name], object_shader_node.inputs[5])

    # --- Normal → [3] ---
   
    normal_linked = False
    if normal and normal.is_linked:
        link = normal.links[0]
        normal_node = link.from_node
        normal_linked = True

        if normal_node.type in {'NORMAL_MAP', 'BUMP'}:
            # Ищем "Normal" выход
            normal_output = normal_node.outputs.get("Normal", None)
            if normal_output:
                # Подключаем normal_output → [3]
                node_tree.links.new(normal_output, object_shader_node.inputs[3])
            
        
    '''
    LEGACY 
    normal_linked = False
    if normal and normal.is_linked:
        link = normal.links[0]
        normal_node = link.from_node
        normal_linked = True

        if normal_node.type == 'NORMAL_MAP':
            color_in = normal_node.inputs.get("Color")
            if color_in and color_in.is_linked:
                link2 = color_in.links[0]
                node_tree.links.new(link2.from_node.outputs[link2.from_socket.name], object_shader_node.inputs[3])
            else:
                # fallback
                if base_color_linked:
                    node_tree.links.new(base_color_source.outputs[0], object_shader_node.inputs[3])
        elif normal_node.type == 'BUMP':
            height_in = normal_node.inputs.get("Height")
            if height_in and height_in.is_linked:
                link2 = height_in.links[0]
                node_tree.links.new(link2.from_node.outputs[link2.from_socket.name], object_shader_node.inputs[3])
            else:
                if base_color_linked:
                    node_tree.links.new(base_color_source.outputs[0], object_shader_node.inputs[3])
        else:
            # Просто нода
            if base_color_linked:
                node_tree.links.new(base_color_source.outputs[0], object_shader_node.inputs[3])

    if not normal_linked and base_color_linked:
        node_tree.links.new(base_color_source.outputs[0], object_shader_node.inputs[3])
    '''
    # --- Transmission → [7] ---
    if transmission:
        if transmission.is_linked:
            link = transmission.links[0]
            node_tree.links.new(link.from_node.outputs[link.from_socket.name], object_shader_node.inputs[7])
        else:
            object_shader_node.inputs[7].default_value = transmission.default_value


def replace_bsdf_with_object_shader(node_tree, bsdf_node, object_shader_node):
    
    # Запоминаем, какой Principled мы заменяем:
    object_shader_node["original_bsdf"] = bsdf_node.name

    # Собираем исходящие линки от Principled
    outgoing = [lk for lk in node_tree.links if lk.from_node == bsdf_node]
    for old_link in outgoing:
        to_node   = old_link.to_node
        to_socket = old_link.to_socket
        node_tree.links.remove(old_link)
        node_tree.links.new(object_shader_node.outputs[0], to_socket)

    # Principled остаётся в node_tree (не удаляем),
    # так что "original_bsdf" указывает на bsdf_node.name

        
        
class OBJECT_OT_SimplifyObjectShaderAllMats(bpy.types.Operator):
    """Apply Object Shader Setup to All Materials on object_obj_weather_fx (multi-BSDF)"""
    bl_idname = "object.simplify_object_shader_all_mats"
    bl_label = "Simplify Object Shader Setup (All Mats)"
    bl_options = {'REGISTER', 'UNDO'}

    problematic_mats_wfx = []

    def execute(self, context):
        global object_obj_weather_fx

        if not object_obj_weather_fx:
            self.report({'ERROR'}, "No objects in object_obj_weather_fx.")
            return {'CANCELLED'}

        shader_ng = bpy.data.node_groups.get("Object_Shader_Weather_FX")
        if not shader_ng:
            self.report({'ERROR'}, "Node group 'Object_Shader_Weather_FX' not found.")
            return {'CANCELLED'}

        for obj in object_obj_weather_fx:
            if not obj or not obj.data.materials:
                self.report({'WARNING'}, f"Object '{obj.name}' has no materials. Skipping.")
                continue

            for mat in obj.data.materials:
                if not mat or not mat.node_tree:
                    continue
                node_tree = mat.node_tree

                bsdf_nodes = find_all_principled_bsdfs(node_tree)
                if not bsdf_nodes:
                    # Нет Principled
                    continue

                # Для каждого Principled добавляем свою ноду Object_Shader_Weather_FX
                for bsdf_node in bsdf_nodes:
                    obj_shader_node = node_tree.nodes.new('ShaderNodeGroup')
                    obj_shader_node.node_tree = shader_ng
                    obj_shader_node.label = "Object_Shader_Weather_FX"
                    obj_shader_node.location = (bsdf_node.location.x + 300, bsdf_node.location.y)

                    # Перенаправляем входы
                    copy_input_links_bsdf_to_object_shader(node_tree, bsdf_node, obj_shader_node)
                    # Переподключаем исходящие линки
                    replace_bsdf_with_object_shader(node_tree, bsdf_node, obj_shader_node)
                    
               

        self.report({'INFO'}, "Simplified object shader setup completed (multi-BSDF).")
        return {'FINISHED'}

    def get_node_default(self, node):
        if node.outputs and hasattr(node.outputs[0], "default_value"):
            return node.outputs[0].default_value
        return (1, 1, 1, 1)

class OBJECT_OT_Perform_Add_And_Reroute(bpy.types.Operator):
    """Apply Ground Shader Setup to All Materials on the Active Object"""
    bl_idname = "object.perform_add_and_reroute"
    bl_label = "Simplify Ground Shader Setup (All Mats)"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        if not ground_obj_weather_fx:
            self.report({'ERROR'}, "No objects in ground_obj_weather_fx.")
            return {'CANCELLED'}
class OBJECT_OT_RunWeatherFXPipeline(bpy.types.Operator):
    """Run the full Weather FX Pipeline"""
    bl_idname = "object.run_weather_fx_pipeline"
    bl_label = "Run Weather FX Pipeline"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        scene = context.scene
        if not ground_obj_weather_fx:
            self.report({'INFO'}, "No Ground Objects Selected. Skipping object-related operations.")
        else:    
            if scene.use_fps_plus:
                # FPS+ operators
                result = bpy.ops.weather_fx.add_ground_shader_fps_plus()
                if result != {'FINISHED'}:
                    self.report({'ERROR'}, "weather_fx.add_ground_shader_fps_plus failed.")
                    return {'CANCELLED'}

                result = bpy.ops.object.simplify_ground_shader_all_mats_fps_plus()
                if result != {'FINISHED'}:
                    self.report({'ERROR'}, "object.simplify_ground_shader_all_mats_fps_plus failed.")
                    return {'CANCELLED'}

            else:
                # Non-FPS+ operators
                result = bpy.ops.weather_fx.add_ground_shader()
                if result != {'FINISHED'}:
                    self.report({'ERROR'}, "weather_fx.add_ground_shader failed.")
                    return {'CANCELLED'}

                result = bpy.ops.object.simplify_ground_shader_all_mats()
                if result != {'FINISHED'}:
                    self.report({'ERROR'}, "object.simplify_object_shader_all_mats failed.")
                    return {'CANCELLED'}

        # Check if object_obj_weather_fx is empty
        if not object_obj_weather_fx:
            self.report({'INFO'}, "No objects assigned to object_obj_weather_fx. Skipping object-related operations.")
        else:
            # Operators that always run if objects are assigned
            result = bpy.ops.weather_fx.add_object_shader_fps_plus()
            if result != {'FINISHED'}:
                self.report({'ERROR'}, "weather_fx.add_object_shader_fps_plus failed.")
                return {'CANCELLED'}

            result = bpy.ops.object.simplify_object_shader_all_mats()
            if result != {'FINISHED'}:
                self.report({'ERROR'}, "object.simplify_object_shader_all_mats failed.")
                return {'CANCELLED'}
         # Очистка списков после успешного выполнения всех операций
        ground_obj_weather_fx.clear()
        object_obj_weather_fx.clear()
        bpy.ops.object.remove_unused_fps_ground_shader_weather_fx()
        bpy.ops.object.remove_unused_fps_object_shader_weather_fx()
     
        
        self.report({'INFO'}, "Weather FX sequence completed successfully.")
        return {'FINISHED'}       
class OBJECT_OT_ImportSky(bpy.types.Operator):
    """Import Sky World and Set as Active"""
    bl_idname = "object.import_sky"
    bl_label = "Import Sky"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Путь к source.blend файлу
        addon_directory = os.path.dirname(__file__)
        source_blend_path = os.path.join(addon_directory, "source.blend")
        world_name = "weather_fx_world_basic"

        if not os.path.exists(source_blend_path):
            self.report({'ERROR'}, f"Source file '{source_blend_path}' not found.")
            return {'CANCELLED'}

        # Импорт мира из source.blend
        try:
            with bpy.data.libraries.load(source_blend_path, link=False) as (data_from, data_to):
                if world_name in data_from.worlds:
                    data_to.worlds = [world_name]
                else:
                    self.report({'ERROR'}, f"World '{world_name}' not found in source file.")
                    return {'CANCELLED'}
        except Exception as e:
            self.report({'ERROR'}, f"Failed to import world: {e}")
            return {'CANCELLED'}

        # Устанавливаем импортированный мир как активный
        imported_world = bpy.data.worlds.get(world_name)
        if imported_world:
            context.scene.world = imported_world
            self.report({'INFO'}, f"World '{world_name}' successfully imported and set as active.")
        else:
            self.report({'ERROR'}, f"World '{world_name}' not found in the current file.")
            return {'CANCELLED'}

        return {'FINISHED'}
class OBJECT_OT_ClearAllWeatherFX(bpy.types.Operator):
    """Clear all Weather FX data, collections, and nodes"""
    bl_idname = "object.clear_all_weather_fx"
    bl_label = "Clear All Weather FX"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Удаление коллекций
        collections_to_remove = [
            "Physical Weather FX Collection",
            "Weather FX Scene Domain",
            "Mist Domain Weather FX",
            "Windy Particles Domain Weather FX"
        ]
        for col_name in collections_to_remove:
            collection = bpy.data.collections.get(col_name)
            if collection:
                for obj in collection.objects:
                    bpy.data.objects.remove(obj, do_unlink=True)
                bpy.data.collections.remove(collection, do_unlink=True)
        '''
        # Удаление шейдерных групп и их удаления из материалов
        node_groups_to_remove = [
            "Ground_Shader_Weather_FX",
            "FPS+_Ground_Shader_Weather_FX",
            "Object_Shader_Weather_FX"
        ]
        for mat in bpy.data.materials:
            if not mat.node_tree:
                continue
            node_tree = mat.node_tree

            # Удаляем указанные шейдерные группы из материалов
            for node in node_tree.nodes:
                if node.type == 'GROUP' and node.node_tree.name in node_groups_to_remove:
                    node_tree.nodes.remove(node)

            # Восстанавливаем исходные связи
            principled_bsdf = next((n for n in node_tree.nodes if n.label == "principled_bsdf_weather_wfx"), None)
            material_output = next((n for n in node_tree.nodes if n.label == "mat_output_weather_wfx"), None)

            if principled_bsdf and material_output:
                # Удаляем текущие соединения с Surface Material Output
                if material_output.inputs["Surface"].is_linked:
                    node_tree.links.remove(material_output.inputs["Surface"].links[0])
                # Соединяем BSDF выход с Surface входом
                node_tree.links.new(principled_bsdf.outputs["BSDF"], material_output.inputs["Surface"])
        '''
        '''
        node_groups_to_remove = [
            "Ground_Shader_Weather_FX",
            "FPS+_Ground_Shader_Weather_FX",
            "Object_Shader_Weather_FX"
        ]
        # Удаляем шейдерные группы из bpy.data.node_groups
        for node_group_name in node_groups_to_remove:
            node_group = bpy.data.node_groups.get(node_group_name)
            if node_group:
                bpy.data.node_groups.remove(node_group, do_unlink=True)
        '''
        # Очищаем осиротевшие данные
        bpy.ops.outliner.orphans_purge(do_recursive=True)

        self.report({'INFO'}, "All Weather FX data cleared successfully.")
        return {'FINISHED'}
class OBJECT_OT_UnlockTemperatureNodesSwitch(bpy.types.Operator):
    """Unlock Temperature Nodes Switch"""
    bl_idname = "object.unlock_temperature_nodes_switch"
    bl_label = "Unlock Temperature Nodes Switch"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        temperature_switch_muted = False

        scene = context.scene
        current_state = scene.get("temperature_nodes_unlocked", False)
        new_state = not current_state  # Инвертируем состояние

        # Обновляем состояние переключателя в сцене
        scene["temperature_nodes_unlocked"] = new_state

        for obj in bpy.data.objects:
            if not obj.data or not hasattr(obj.data, "materials"):
                continue

            for mat in obj.data.materials:
                if not mat or not mat.node_tree:
                    continue

                node_tree = mat.node_tree

                # Найти группу нодов FPS+_Ground_Shader_Weather_FX
                shader_group_node = next(
                    (n for n in node_tree.nodes if n.type == 'GROUP' and "FPS+_Ground_Shader_Weather_FX" in n.node_tree.name),
                    None
                )

                if not shader_group_node:
                    continue

                shader_group = shader_group_node.node_tree

                # Найти ноду temperature_switch и ее выход
                temp_switch_node = next((n for n in shader_group.nodes if n.label == "temperature_switch"), None)
                temp_out_node = next((n for n in shader_group.nodes if n.label == "temperature_switch_output"), None)

                if temp_switch_node and temp_out_node:
                    temp_switch_node.mute = new_state  # Включаем или отключаем
                    if new_state:
                        # Убираем соединение при выключении
                        for link in shader_group.links:
                            if link.from_node == temp_switch_node:
                                shader_group.links.remove(link)
                    else:
                        # Восстанавливаем соединение при включении
                        shader_group.links.new(temp_switch_node.outputs[0], temp_out_node.inputs[0])
        # Обновляем UI кнопок
        context.scene.show_temperature_buttons = temperature_switch_muted
        self.report({'INFO'}, "Temperature Nodes Switch toggled.")

        return {'FINISHED'}

class OBJECT_OT_SetTemperatureCold(bpy.types.Operator):
    """Set Temperature to Cold"""
    bl_idname = "object.set_temperature_cold"
    bl_label = "Set Temperature to Cold"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        for obj in bpy.data.objects:
            if not obj.data or not hasattr(obj.data, "materials"):
                continue

            for mat in obj.data.materials:
                if not mat or not mat.node_tree:
                    continue

                node_tree = mat.node_tree

                # Найти группу нодов FPS+_Ground_Shader_Weather_FX
                shader_group_node = next(
                    (n for n in node_tree.nodes if n.type == 'GROUP' and "FPS+_Ground_Shader_Weather_FX" in n.node_tree.name),
                    None
                )

                if not shader_group_node:
                    continue

                shader_group = shader_group_node.node_tree

                # Найти нужные ноды
                temp_cold_reroute = next((n for n in shader_group.nodes if n.label == "temperature_switch_cold"), None)
                temp_out_node = next((n for n in shader_group.nodes if n.label == "temperature_switch_output"), None)

                if temp_cold_reroute and temp_out_node:
                    # Удаляем текущую связь
                    for link in shader_group.links:
                        if link.to_node == temp_out_node:
                            shader_group.links.remove(link)

                    # Создаем новую связь
                    shader_group.links.new(temp_cold_reroute.outputs[0], temp_out_node.inputs[0])

        self.report({'INFO'}, "Cold temperature set.")
        return {'FINISHED'}


class OBJECT_OT_SetTemperatureWarm(bpy.types.Operator):
    """Set Temperature to Warm"""
    bl_idname = "object.set_temperature_warm"
    bl_label = "Set Temperature to Warm"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        for obj in bpy.data.objects:
            if not obj.data or not hasattr(obj.data, "materials"):
                continue

            for mat in obj.data.materials:
                if not mat or not mat.node_tree:
                    continue

                node_tree = mat.node_tree

                # Найти группу нодов FPS+_Ground_Shader_Weather_FX
                shader_group_node = next(
                    (n for n in node_tree.nodes if n.type == 'GROUP' and "FPS+_Ground_Shader_Weather_FX" in n.node_tree.name),
                    None
                )

                if not shader_group_node:
                    continue

                shader_group = shader_group_node.node_tree

                # Найти нужные ноды
                temp_warm_reroute = next((n for n in shader_group.nodes if n.label == "temperature_switch_warm"), None)
                temp_out_node = next((n for n in shader_group.nodes if n.label == "temperature_switch_output"), None)

                if temp_warm_reroute and temp_out_node:
                    # Удаляем текущую связь
                    for link in shader_group.links:
                        if link.to_node == temp_out_node:
                            shader_group.links.remove(link)

                    # Создаем новую связь
                    shader_group.links.new(temp_warm_reroute.outputs[0], temp_out_node.inputs[0])

        self.report({'INFO'}, "Warm temperature set.")
        return {'FINISHED'}


class OBJECT_OT_BakeAllSimulationNodesWFX(bpy.types.Operator):
    """Bake Simulation Nodes Cache for All Objects"""
    bl_idname = "object.bake_all_simulation_nodeswfx"
    bl_label = "Bake All Simulation Nodes"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        view_layer = context.view_layer

        # Получаем объекты с Simulation Nodes, которые видимы в текущем ViewLayer
        objects_with_sim_nodes = [
            obj for obj in view_layer.objects
            if any(mod.type == 'NODES' and mod.node_group for mod in obj.modifiers)
        ]

        if not objects_with_sim_nodes:
            self.report({'WARNING'}, "No visible objects with Simulation Nodes found in the ViewLayer.")
            return {'CANCELLED'}

        # Переключаемся в Object Mode (на всякий случай)
        if context.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')

        # Выделяем только объекты с Simulation Nodes и устанавливаем активный объект
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects_with_sim_nodes:
            obj.select_set(True)
        context.view_layer.objects.active = objects_with_sim_nodes[0]

        # Включаем кэш для всех модификаторов Simulation Nodes
        for obj in objects_with_sim_nodes:
            for mod in obj.modifiers:
                if mod.type == 'NODES' and mod.node_group:
                    try:
                        mod.cache_enabled = True
                    except Exception as e:
                        self.report({'WARNING'},
                            f"Could not enable cache for modifier {mod.name} on object {obj.name}: {e}")

        # Запекаем кэш для выделенных объектов
        try:
            result = bpy.ops.object.simulation_nodes_cache_bake(selected=True)
            if 'FINISHED' in result:
                self.report({'INFO'}, f"Baked Simulation Nodes Cache for {len(objects_with_sim_nodes)} visible object(s) in ViewLayer.")
            else:
                self.report({'WARNING'}, "Baking finished with unexpected status: " + str(result))
        except RuntimeError as e:
            self.report({'ERROR'}, f"Failed to bake: {str(e)}")
            return {'CANCELLED'}

        return {'FINISHED'}

class OBJECT_OT_DeleteVisibleSimulationNodesCachewfx(bpy.types.Operator):
    """Delete Simulation Nodes Cache for Visible Objects in ViewLayer"""
    bl_idname = "object.delete_visible_simulation_nodes_cachewfx"
    bl_label = "Delete Visible Simulation Nodes Cache"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        view_layer = context.view_layer

        # Получаем объекты с Simulation Nodes, которые видимы в текущем ViewLayer
        objects_with_sim_nodes = [
            obj for obj in view_layer.objects
            if any(mod.type == 'NODES' and mod.node_group for mod in obj.modifiers)
        ]

        if not objects_with_sim_nodes:
            self.report({'WARNING'}, "No visible objects with Simulation Nodes found in the ViewLayer.")
            return {'CANCELLED'}

        # Выделяем только объекты с Simulation Nodes
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects_with_sim_nodes:
            obj.select_set(True)

        # Удаляем кэш только для выделенных объектов
        try:
            bpy.ops.object.simulation_nodes_cache_delete(selected=True)
            self.report({'INFO'}, f"Deleted Simulation Nodes Cache for {len(objects_with_sim_nodes)} visible object(s) in ViewLayer.")
        except RuntimeError as e:
            self.report({'ERROR'}, f"Failed to delete cache: {str(e)}")
            return {'CANCELLED'}

        return {'FINISHED'}


class OBJECT_OT_SelectProblematicMaterial(bpy.types.Operator):
    """Select problematic material and open Shader Editor"""
    bl_idname = "object.select_problematic_material"
    bl_label = "Select Problematic Material"
    bl_options = {'REGISTER', 'UNDO'}

    obj_name: bpy.props.StringProperty()
    mat_name: bpy.props.StringProperty()

    def execute(self, context):
        obj = bpy.data.objects.get(self.obj_name)
        if obj:
            context.view_layer.objects.active = obj
            obj.select_set(True)

            mat = bpy.data.materials.get(self.mat_name)
            if mat:
                context.object.active_material = mat

                for area in context.screen.areas:
                    if area.type == 'NODE_EDITOR':
                        area.spaces.active.tree_type = 'ShaderNodeTree'
                        break
                else:
                    bpy.ops.screen.area_dupli('INVOKE_DEFAULT')
                    for area in context.screen.areas:
                        if area.type == 'NODE_EDITOR':
                            area.spaces.active.tree_type = 'ShaderNodeTree'
                            break

        return {'FINISHED'}
class OBJECT_OT_ResolveProblematicMaterial(bpy.types.Operator):
    """Remove resolved material from the list"""
    bl_idname = "object.resolve_problematic_material"
    bl_label = "Resolve Problematic Material"
    bl_options = {'REGISTER', 'UNDO'}

    index: bpy.props.IntProperty()

    def execute(self, context):
        if 0 <= self.index < len(OBJECT_OT_SimplifyGroundShaderAllMats_FPS_Plus.problematic_mats_wfx):
            del OBJECT_OT_SimplifyGroundShaderAllMats_FPS_Plus.problematic_mats_wfx[self.index]
        return {'FINISHED'}    

class OBJECT_OT_SelectProblematicObjectMaterial(bpy.types.Operator):
    """Select problematic object material and open Shader Editor"""
    bl_idname = "object.select_problematic_object_material"
    bl_label = "Select Problematic Object Material"
    bl_options = {'REGISTER', 'UNDO'}

    obj_name: bpy.props.StringProperty()
    mat_name: bpy.props.StringProperty()

    def execute(self, context):
        obj = bpy.data.objects.get(self.obj_name)
        if obj:
            context.view_layer.objects.active = obj
            obj.select_set(True)

            mat = bpy.data.materials.get(self.mat_name)
            if mat:
                context.object.active_material = mat

                for area in context.screen.areas:
                    if area.type == 'NODE_EDITOR':
                        area.spaces.active.tree_type = 'ShaderNodeTree'
                        break
                else:
                    bpy.ops.screen.area_dupli('INVOKE_DEFAULT')
                    for area in context.screen.areas:
                        if area.type == 'NODE_EDITOR':
                            area.spaces.active.tree_type = 'ShaderNodeTree'
                            break

        return {'FINISHED'}


class OBJECT_OT_ResolveProblematicObjectMaterial(bpy.types.Operator):
    """Remove resolved object material from the list"""
    bl_idname = "object.resolve_problematic_object_material"
    bl_label = "Resolve Problematic Object Material"
    bl_options = {'REGISTER', 'UNDO'}

    index: bpy.props.IntProperty()

    def execute(self, context):
        if 0 <= self.index < len(OBJECT_OT_SimplifyObjectShaderAllMats.problematic_mats_wfx):
            del OBJECT_OT_SimplifyObjectShaderAllMats.problematic_mats_wfx[self.index]
        return {'FINISHED'}
class OBJECT_OT_ToggleAdditionalPrecipitation(bpy.types.Operator):
    """Toggle Additional Precipitation"""
    bl_idname = "object.toggle_additional_precipitation"
    bl_label = "Toggle Additional Precipitation"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        scene = context.scene
        if hasattr(scene, "enable_additional_precipitation"):
            scene.enable_additional_precipitation = 1.0 if scene.enable_additional_precipitation == 0.0 else 0.0
            self.report({'INFO'}, f"enable_additional_precipitation set to {scene.enable_additional_precipitation}")
        else:
            self.report({'ERROR'}, "Property 'enable_additional_precipitation' not found in scene.")
            return {'CANCELLED'}

        return {'FINISHED'}
class OBJECT_OT_ToggleWindyParticles(bpy.types.Operator):
    """Toggle Windy Particles"""
    bl_idname = "object.toggle_windy_particles"
    bl_label = "Toggle Windy Particles"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        scene = context.scene
        if hasattr(scene, "enable_windy_particles"):
            scene.enable_windy_particles = 1.0 if scene.enable_windy_particles == 0.0 else 0.0
            self.report({'INFO'}, f"enable_windy_particles set to {scene.enable_windy_particles}")
        else:
            self.report({'ERROR'}, "Property 'enable_windy_particles' not found in scene.")
            return {'CANCELLED'}

        return {'FINISHED'}
class OBJECT_OT_SetWindyPreset(bpy.types.Operator):
    """Set Active Windy Preset"""
    bl_idname = "object.set_windy_preset"
    bl_label = "Set Windy Preset"
    bl_options = {'REGISTER', 'UNDO'}

    preset_value: bpy.props.IntProperty()

    def execute(self, context):
        scene = context.scene
        if hasattr(scene, "active_windy_preset"):
            scene.active_windy_preset = self.preset_value
            self.report({'INFO'}, f"Windy Preset set to {scene.active_windy_preset}")
        else:
            self.report({'ERROR'}, "Property 'active_windy_preset' not found in scene.")
            return {'CANCELLED'}

        return {'FINISHED'}
def draw_instructions(self, context):
    layout = self.layout
    layout.label(text="Use the gizmos to move/scale the Noisy Fog Domain!")
    layout.label(text="Click again to hide gizmos & lock selection.")
    # "Don't show again" checkbox
    layout.prop(context.scene, "noisy_fog_show_instructions", text="Don't show again")


class OBJECT_OT_SelectNoisyFogDomain(bpy.types.Operator):
    """Toggle the Noisy Fog Domain object gizmos on/off"""
    bl_idname = "object.select_noisy_fog_domain"
    bl_label = "Toggle Noisy Fog Domain"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        scene = context.scene

        # 1) Find the object with name containing "Noisy Fog Domain Weather_fx_noise_fog"
        found = None
        for obj in bpy.data.objects:
            if "Noisy Fog Domain Weather_fx_noise_fog" in obj.name:
                found = obj
                break

        if not found:
            self.report({'WARNING'}, 
                        "No object named '*Noisy Fog Domain Weather_fx_noise_fog*' found.")
            return {'CANCELLED'}

        # Toggle the property in scene
        scene.noisy_fog_toggled = not scene.noisy_fog_toggled
        toggled_on = scene.noisy_fog_toggled

        # If toggled ON
        if toggled_on:
            # Possibly show instructions popup
            if scene.noisy_fog_show_instructions:
                context.window_manager.popup_menu(draw_instructions, 
                                                  title="Noisy Fog Domain", 
                                                  icon='INFO')

            # Make object selectable & select it
            found.hide_select = False
            bpy.ops.object.select_all(action='DESELECT')
            found.select_set(True)
            context.view_layer.objects.active = found

            # Enable location & scale gizmos (and enlarge them) in the first 3D View
            for area in context.screen.areas:
                if area.type == 'VIEW_3D':
                    space = area.spaces.active
                    space.show_gizmo_object_translate = True
                    space.show_gizmo_object_scale = True
                    
                    break

            self.report({'INFO'}, "Noisy Fog Domain: Gizmos ON (click again to turn off).")

        # If toggled OFF
        else:
            # Hide gizmos in the 3D View
            for area in context.screen.areas:
                if area.type == 'VIEW_3D':
                    space = area.spaces.active
                    space.show_gizmo_object_translate = False
                    space.show_gizmo_object_scale = False
                    
                    break

            # Lock selection
            found.hide_select = True
            # Deselect
            found.select_set(False)

            self.report({'INFO'}, "Noisy Fog Domain: Gizmos OFF and selection locked.")

        return {'FINISHED'}

class RemoveUnusedFPSGroundShaderWeatherFXOperator(bpy.types.Operator):
    
    bl_idname = "object.remove_unused_fps_ground_shader_weather_fx"
    bl_label = "Deletes FPS+_Ground_Shader_Weather_FX"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        target_group = "FPS+_Ground_Shader_Weather_FX"
        removed_count = 0
        processed_materials = set()
        
        # Проходим по всем объектам сцены
        for obj in context.scene.objects:
            # Перебираем материалы объекта
            for slot in obj.material_slots:
                mat = slot.material
                if not mat or not mat.use_nodes:
                    continue
                # Обрабатываем каждый материал лишь один раз
                if mat in processed_materials:
                    continue
                processed_materials.add(mat)
                
                nodes = mat.node_tree.nodes
                # Итерируемся по копии списка узлов (чтобы можно было безопасно удалять узлы)
                for node in list(nodes):
                    # Проверяем: это нод-группа и имя её нод-группы соответствует искомому
                    if hasattr(node, "node_tree") and node.node_tree and node.node_tree.name == target_group:
                        # Проверяем, что ни один из входов и ни один из выходов не имеет подключения
                        if (not any(socket.is_linked for socket in node.inputs) and
                            not any(socket.is_linked for socket in node.outputs)):
                            nodes.remove(node)
                            removed_count += 1

        self.report({'INFO'}, f"Deleted: {removed_count}")
        return {'FINISHED'}  
class RemoveUnusedFPSObjectShaderWeatherFXOperator(bpy.types.Operator):
   
    bl_idname = "object.remove_unused_fps_object_shader_weather_fx"
    bl_label = "Delete Object_Shader_Weather_FX"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        target_group = "Object_Shader_Weather_FX"
        removed_count = 0
        processed_materials = set()
        
        # Проходим по всем объектам сцены
        for obj in context.scene.objects:
            # Перебираем материалы объекта
            for slot in obj.material_slots:
                mat = slot.material
                if not mat or not mat.use_nodes:
                    continue
                # Обрабатываем каждый материал лишь один раз
                if mat in processed_materials:
                    continue
                processed_materials.add(mat)
                
                nodes = mat.node_tree.nodes
                # Итерируемся по копии списка узлов (чтобы можно было безопасно удалять узлы)
                for node in list(nodes):
                    # Проверяем: это нод-группа и имя её нод-группы соответствует искомому
                    if hasattr(node, "node_tree") and node.node_tree and node.node_tree.name == target_group:
                        # Проверяем, что ни один из входов и ни один из выходов не имеет подключения
                        if (not any(socket.is_linked for socket in node.inputs) and
                            not any(socket.is_linked for socket in node.outputs)):
                            nodes.remove(node)
                            removed_count += 1

        self.report({'INFO'}, f"Deleted: {removed_count}")
        return {'FINISHED'}    
class WEATHER_VFX_OT_SplitScenes(bpy.types.Operator):

    bl_idname = "weather_vfx.split_scenes"
    bl_label = "Split Weather Scenes"
    bl_description = "Use it for separating Weather assets and your another scene, weather assets scene will have motion blur ON for more realistic look"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        #scene_weather_fx = None
        collection_name = "Physical Weather FX Collection"
        physical_weather_collection = bpy.data.collections.get(collection_name)

        if physical_weather_collection:
            # Проходим по всем объектам в коллекции и меняем hide_select
            for obj in physical_weather_collection.objects:
                if obj.hide_select:
                    obj.hide_select = False
                    self.report({'INFO'}, f"Object '{obj.name}' in '{collection_name}' collection is now selectable.")
        else:
            self.report({'ERROR'}, f"Collection '{collection_name}' not found.")
            return {'CANCELLED'}
        atmospheric_collection_name = "Atmospherics Weather FX"
        atmospheric_collection = bpy.data.collections.get(atmospheric_collection_name)

        if not atmospheric_collection:
            atmospheric_collection = bpy.data.collections.new(atmospheric_collection_name)
            bpy.context.scene.collection.children.link(atmospheric_collection)
            self.report({'INFO'}, f"Created new collection: {atmospheric_collection_name}")

        objects_to_move_keywords = [
            "3D Clouds_Physical_Weather",
            "Additional Cloud Layer [Fast]",
            "Additional Cloud Layer [PRO]",
            "Horizon Layer Weather_fx",
            "Noisy Fog Domain Weather_fx_noise_fog",
            "Mist Domain Weather_fx_main_fog"
        ]

        # Перемещаем объекты в новую коллекцию
        for obj in list(physical_weather_collection.objects):  # Создаем список, чтобы избежать изменения коллекции во время итерации
            if any(keyword in obj.name for keyword in objects_to_move_keywords):
                physical_weather_collection.objects.unlink(obj)  # Убираем из коллекции физической погоды
                atmospheric_collection.objects.link(obj)  # Добавляем в новую коллекцию
                self.report({'INFO'}, f"Moved '{obj.name}' to '{atmospheric_collection_name}' collection.")

        scene_weather_fx = None
        for collection in bpy.data.collections:
            if "Physical Weather FX" in collection.name:
                scene_weather_fx = collection
                break

        if not scene_weather_fx:
            self.report({'ERROR'}, "scene_weather_fx collection not found")
            return {'CANCELLED'}

        # Hide scene_weather_fx in the current scene
        scene_weather_fx.hide_viewport = True
        scene_weather_fx.hide_render = True

        # Duplicate the scene
        bpy.ops.scene.new(type='LINK_COPY')
        new_scene = bpy.context.scene
        new_scene.name = f"Weather Only {context.scene.name}E"

        # Find the duplicated collection containing "eevee" in its name
        duplicated_eevee_collection = None
        for collection in new_scene.collection.children:
            if "Physical Weather FX" in collection.name:
                duplicated_eevee_collection = collection
                break

        if not duplicated_eevee_collection:
            self.report({'ERROR'}, "Duplicated eevee collection not found in the new scene")
            return {'CANCELLED'}

        # Unhide the duplicated eevee collection
        duplicated_eevee_collection.hide_viewport = False
        duplicated_eevee_collection.hide_render = False

        # Set holdout for all collections, including nested ones, except the eevee collection
        for view_layer in new_scene.view_layers:
            def set_holdout_recursive(layer_collection, holdout_state):
                layer_collection.holdout = holdout_state
                for child in layer_collection.children:
                    set_holdout_recursive(child, holdout_state)

            # Set holdout = True for all collections initially
            set_holdout_recursive(view_layer.layer_collection, True)

            # Set holdout = False for the eevee collection
            for layer_collection in view_layer.layer_collection.children:
                if layer_collection.collection == duplicated_eevee_collection:
                    set_holdout_recursive(layer_collection, False)

        # Configure render settings for the new scene
        new_scene.render.film_transparent = True
        new_scene.render.image_settings.file_format = 'PNG'
        new_scene.render.image_settings.color_mode = 'RGBA'
        new_scene.render.use_motion_blur = True
        new_scene.render.motion_blur_shutter = 1

        self.report({'INFO'}, f"Scene split successfully into {new_scene.name}")
        return {'FINISHED'}
class OBJECT_OT_AddLighting(bpy.types.Operator):
    """Add Lighting from lighting.blend"""
    bl_idname = "object.add_lighting"
    bl_label = "Add Lighting"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # 1) Определяем путь к файлу lighting.blend
        addon_directory = os.path.dirname(__file__)
        source_blend_path = os.path.join(addon_directory, "lighting.blend")

        if not os.path.exists(source_blend_path):
            self.report({'ERROR'}, f"File '{source_blend_path}' not found.")
            return {'CANCELLED'}

        lighting_obj_name = "Lighting Single Weather FX"

        # 2) Проверяем, есть ли объект уже в сцене
        existing_lighting_obj = bpy.data.objects.get(lighting_obj_name)

        if existing_lighting_obj:
            # Если объект уже есть, создаём его дубликат
            lighting_obj = existing_lighting_obj.copy()
            lighting_obj.data = existing_lighting_obj.data.copy()
            bpy.context.collection.objects.link(lighting_obj)
            self.report({'INFO'}, f"Duplicated existing '{lighting_obj_name}' object.")
        else:
            # 3) Загружаем объект из lighting.blend
            with bpy.data.libraries.load(source_blend_path, link=False) as (data_from, data_to):
                if lighting_obj_name in data_from.objects:
                    data_to.objects.append(lighting_obj_name)
                else:
                    self.report({'ERROR'}, f"'{lighting_obj_name}' not found in lighting.blend")
                    return {'CANCELLED'}

            # 4) Добавляем объект в сцену
            lighting_obj = bpy.data.objects.get(lighting_obj_name)
            if lighting_obj:
                bpy.context.collection.objects.link(lighting_obj)
            else:
                self.report({'ERROR'}, "Failed to add Lighting Single Weather FX to the scene.")
                return {'CANCELLED'}

        # 5) Создаём сферическую пустышку (Lighting Target) в позиции 3D-курсора
        bpy.ops.object.empty_add(type='SPHERE', location=context.scene.cursor.location)
        target_lighting = bpy.context.object
        target_lighting.name = "Lighting Target"

        # 6) Перемещаем Lighting Single Weather FX на 100м выше 3D-курсора
        lighting_obj.location = context.scene.cursor.location + mathutils.Vector((0, 0, 100))

        # 7) Ищем модификатор геонодов с именем Lighting Generator WFX
        geo_modifier = None
        for modifier in lighting_obj.modifiers:
            if "Lighting Generator WFX" in modifier.name:
                geo_modifier = modifier
                break

        if geo_modifier:
            # 8) Назначаем Lighting Target в Input_2 модификатора геонодов
            geo_modifier["Input_2"] = target_lighting
        else:
            self.report({'WARNING'}, "No Geometry Nodes modifier with 'Lighting Generator WFX' found.")

        # 9) Добавляем и сразу удаляем кейфреймы для объекта Lighting Single Weather FX
        frame = bpy.context.scene.frame_current  # Текущий кадр
        lighting_obj.keyframe_insert(data_path="location", frame=frame)
        lighting_obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        lighting_obj.keyframe_insert(data_path="scale", frame=frame)

        # Удаление всех ключей анимации
        lighting_obj.animation_data_clear()
        lighting_obj.scale *= 3

        # Очистка переменных
        lighting_obj = None
        target_lighting = None

        self.report({'INFO'}, "Lighting system added successfully with duplication support.")
        return {'FINISHED'}

class OBJECT_OT_AddLighting_long(bpy.types.Operator):
    """Add Lighting from lighting.blend"""
    bl_idname = "object.add_lighting_long"
    bl_label = "Add Lighting"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # 1) Определяем путь к файлу lighting.blend
        addon_directory = os.path.dirname(__file__)
        source_blend_path = os.path.join(addon_directory, "lighting.blend")

        if not os.path.exists(source_blend_path):
            self.report({'ERROR'}, f"File '{source_blend_path}' not found.")
            return {'CANCELLED'}

        lighting_obj_name = "Lighting Long Branches Weather FX"

        # 2) Проверяем, есть ли объект уже в сцене
        existing_lighting_obj = bpy.data.objects.get(lighting_obj_name)

        if existing_lighting_obj:
            # Если объект уже есть, создаём его дубликат
            lighting_obj = existing_lighting_obj.copy()
            lighting_obj.data = existing_lighting_obj.data.copy()
            bpy.context.collection.objects.link(lighting_obj)
            self.report({'INFO'}, f"Duplicated existing '{lighting_obj_name}' object.")
        else:
            # 3) Загружаем объект из lighting.blend
            with bpy.data.libraries.load(source_blend_path, link=False) as (data_from, data_to):
                if lighting_obj_name in data_from.objects:
                    data_to.objects.append(lighting_obj_name)
                else:
                    self.report({'ERROR'}, f"'{lighting_obj_name}' not found in lighting.blend")
                    return {'CANCELLED'}

            # 4) Добавляем объект в сцену
            lighting_obj = bpy.data.objects.get(lighting_obj_name)
            if lighting_obj:
                bpy.context.collection.objects.link(lighting_obj)
            else:
                self.report({'ERROR'}, "Failed to add Lighting Single Weather FX to the scene.")
                return {'CANCELLED'}

        # 5) Создаём сферическую пустышку (Lighting Target) в позиции 3D-курсора
        bpy.ops.object.empty_add(type='SPHERE', location=context.scene.cursor.location)
        target_lighting = bpy.context.object
        target_lighting.name = "Lighting Target"

        # 6) Перемещаем Lighting Single Weather FX на 100м выше 3D-курсора
        lighting_obj.location = context.scene.cursor.location + mathutils.Vector((0, 0, 100))

        # 7) Ищем модификатор геонодов с именем Lighting Generator WFX
        geo_modifier = None
        for modifier in lighting_obj.modifiers:
            if "Lighting Generator WFX" in modifier.name:
                geo_modifier = modifier
                break

        if geo_modifier:
            # 8) Назначаем Lighting Target в Input_2 модификатора геонодов
            geo_modifier["Input_2"] = target_lighting
        else:
            self.report({'WARNING'}, "No Geometry Nodes modifier with 'Lighting Generator WFX' found.")

        # 9) Добавляем и сразу удаляем кейфреймы для объекта Lighting Single Weather FX
        frame = bpy.context.scene.frame_current  # Текущий кадр
        lighting_obj.keyframe_insert(data_path="location", frame=frame)
        lighting_obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        lighting_obj.keyframe_insert(data_path="scale", frame=frame)

        # Удаление всех ключей анимации
        lighting_obj.animation_data_clear()
        lighting_obj.scale *= 3

        # Очистка переменных
        lighting_obj = None
        target_lighting = None

        self.report({'INFO'}, "Lighting system added successfully with duplication support.")
        return {'FINISHED'}

class OBJECT_OT_AddLighting_no_branches(bpy.types.Operator):
    """Add Lighting from lighting.blend"""
    bl_idname = "object.add_lighting_no_branches"
    bl_label = "Add Lighting"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # 1) Определяем путь к файлу lighting.blend
        addon_directory = os.path.dirname(__file__)
        source_blend_path = os.path.join(addon_directory, "lighting.blend")

        if not os.path.exists(source_blend_path):
            self.report({'ERROR'}, f"File '{source_blend_path}' not found.")
            return {'CANCELLED'}

        lighting_obj_name = "Lighting Single No Branches Weather FX"

        # 2) Проверяем, есть ли объект уже в сцене
        existing_lighting_obj = bpy.data.objects.get(lighting_obj_name)

        if existing_lighting_obj:
            # Если объект уже есть, создаём его дубликат
            lighting_obj = existing_lighting_obj.copy()
            lighting_obj.data = existing_lighting_obj.data.copy()
            bpy.context.collection.objects.link(lighting_obj)
            self.report({'INFO'}, f"Duplicated existing '{lighting_obj_name}' object.")
        else:
            # 3) Загружаем объект из lighting.blend
            with bpy.data.libraries.load(source_blend_path, link=False) as (data_from, data_to):
                if lighting_obj_name in data_from.objects:
                    data_to.objects.append(lighting_obj_name)
                else:
                    self.report({'ERROR'}, f"'{lighting_obj_name}' not found in lighting.blend")
                    return {'CANCELLED'}

            # 4) Добавляем объект в сцену
            lighting_obj = bpy.data.objects.get(lighting_obj_name)
            if lighting_obj:
                bpy.context.collection.objects.link(lighting_obj)
            else:
                self.report({'ERROR'}, "Failed to add Lighting Single Weather FX to the scene.")
                return {'CANCELLED'}

        # 5) Создаём сферическую пустышку (Lighting Target) в позиции 3D-курсора
        bpy.ops.object.empty_add(type='SPHERE', location=context.scene.cursor.location)
        target_lighting = bpy.context.object
        target_lighting.name = "Lighting Target"

        # 6) Перемещаем Lighting Single Weather FX на 100м выше 3D-курсора
        lighting_obj.location = context.scene.cursor.location + mathutils.Vector((0, 0, 100))

        # 7) Ищем модификатор геонодов с именем Lighting Generator WFX
        geo_modifier = None
        for modifier in lighting_obj.modifiers:
            if "Lighting Generator WFX" in modifier.name:
                geo_modifier = modifier
                break

        if geo_modifier:
            # 8) Назначаем Lighting Target в Input_2 модификатора геонодов
            geo_modifier["Input_2"] = target_lighting
        else:
            self.report({'WARNING'}, "No Geometry Nodes modifier with 'Lighting Generator WFX' found.")

        # 9) Добавляем и сразу удаляем кейфреймы для объекта Lighting Single Weather FX
        frame = bpy.context.scene.frame_current  # Текущий кадр
        lighting_obj.keyframe_insert(data_path="location", frame=frame)
        lighting_obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        lighting_obj.keyframe_insert(data_path="scale", frame=frame)

        # Удаление всех ключей анимации
        lighting_obj.animation_data_clear()
        lighting_obj.scale *= 3

        # Очистка переменных
        lighting_obj = None
        target_lighting = None

        self.report({'INFO'}, "Lighting system added successfully with duplication support.")
        return {'FINISHED'}


class OBJECT_OT_ActivateLightingAtFrame(bpy.types.Operator):
    """Activate Lighting at the Current Frame"""
    bl_idname = "object.activate_lighting_at_frame"
    bl_label = "Activate At Current Frame"
    bl_options = {'REGISTER', 'UNDO'}
    
    
    @classmethod
    def poll(cls, context):
        
        obj = context.object
        return obj and obj.type == 'MESH' and "Lighting" in obj.name
    def execute(self, context):
        selected_obj = context.object

        if not selected_obj:
            self.report({'ERROR'}, "No object selected!")
            return {'CANCELLED'}

        # Находим модификатор Geometry Nodes содержащий "Lighting Generator WFX"
        geo_modifier = None
        for modifier in selected_obj.modifiers:
            if "Lighting Generator WFX" in modifier.name:
                geo_modifier = modifier
                break

        if not geo_modifier:
            self.report({'ERROR'}, "No 'Lighting Generator WFX' modifier found on the selected object!")
            return {'CANCELLED'}

        # Проверяем, есть ли Input_25
        input_socket = "Input_25"
        if input_socket not in geo_modifier:
            self.report({'ERROR'}, f"'{input_socket}' not found in modifier properties!")
            return {'CANCELLED'}

        # Получаем текущий кадр
        current_frame = bpy.context.scene.frame_current

        # 1) Перематываем на 2 кадра назад и ставим keyframe со значением 0
        bpy.context.scene.frame_set(current_frame - 2)
        geo_modifier[input_socket] = 0.0
        geo_modifier.keyframe_insert(data_path=f'["{input_socket}"]')

        # 2) Ставим на текущем кадре keyframe со значением 1.0
        bpy.context.scene.frame_set(current_frame)
        geo_modifier[input_socket] = 1.0
        geo_modifier.keyframe_insert(data_path=f'["{input_socket}"]')

        # 3) Перематываем на 2 кадра вперёд и ставим keyframe со значением 1.0
        bpy.context.scene.frame_set(current_frame + 4)
        geo_modifier[input_socket] = 1.0
        geo_modifier.keyframe_insert(data_path=f'["{input_socket}"]')

        # 4) Перематываем ещё на 2 кадра вперёд и ставим keyframe со значением 0
        bpy.context.scene.frame_set(current_frame + 6)
        geo_modifier[input_socket] = 0.0
        geo_modifier.keyframe_insert(data_path=f'["{input_socket}"]')

        # 5) Возвращаемся на начальный кадр
        bpy.context.scene.frame_set(current_frame)

        self.report({'INFO'}, "Lighting Activated at Current Frame")
        return {'FINISHED'}

class OBJECT_OT_PickCloudsToBake(bpy.types.Operator):
    """Pick Clouds To Bake"""
    bl_idname = "object.pick_clouds_to_bake"
    bl_label = "Pick Clouds To Bake"
    @classmethod
    def poll(cls, context):
        # Проверяем наличие коллекции "Physical Weather FX Collection" в активной сцене
        return any(collection.name == "Physical Weather FX Collection" for collection in context.view_layer.layer_collection.children)
    def execute(self, context):
        # Ищем объект, содержащий '3D Clouds_Physical_Weather' в имени
        obj = next((o for o in bpy.data.objects if "3D Clouds_Physical_Weather" in o.name), None)

        if obj is None:
            self.report({'ERROR'}, "Object containing '3D Clouds_Physical_Weather' not found!")
            return {'CANCELLED'}
        """
        # Убедимся, что объект в корневой коллекции активной сцены
        if obj.name not in context.scene.collection.objects:
            context.scene.collection.objects.link(obj)
        """
        # Проверяем коллекции объекта и включаем их, если скрыты
        for collection in obj.users_collection:
            if collection.hide_select:
                collection.hide_select = False

        # Включаем объект, если скрыт
        if obj.hide_select:
            obj.hide_select = False
        if obj.hide_viewport:
            obj.hide_viewport = False
        if obj.hide_render:
            obj.hide_render = False

        # Обновляем ViewLayer
        context.view_layer.update()

        # Снимаем выделение со всех объектов и выделяем нужный
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)

        # Устанавливаем объект как активный
        context.view_layer.objects.active = obj

        # Обновляем интерфейс
        context.view_layer.update()

        # Добавляем текст "BAKE by pressing button below" в UI
        context.scene['bake_message'] = "BAKE by pressing button below"

        self.report({'INFO'}, f"Clouds object '{obj.name}' selected for baking")
        return {'FINISHED'}
class OBJECT_OT_PickRainToBake(bpy.types.Operator):
    """Pick Rain Splashes To Bake"""
    bl_idname = "object.pick_rain_to_bake"
    bl_label = "Pick Rain To Bake"
    @classmethod
    def poll(cls, context):
        # Проверяем наличие коллекции "Physical Weather FX Collection" в активной сцене
        return any(collection.name == "Physical Weather FX Collection" for collection in context.view_layer.layer_collection.children)
    def execute(self, context):
        # Ищем объект, содержащий 'Rain+ _weather_fx' в имени
        obj = next((o for o in bpy.data.objects if "Rain+ _weather_fx" in o.name), None)

        if obj is None:
            self.report({'ERROR'}, "Object containing 'Rain+ _weather_fx' not found!")
            return {'CANCELLED'}
        """
        # Убедимся, что объект в корневой коллекции активной сцены
        if obj.name not in context.scene.collection.objects:
            context.scene.collection.objects.link(obj)
        """
        # Проверяем коллекции объекта и включаем их, если скрыты
        for collection in obj.users_collection:
            if collection.hide_select:
                collection.hide_select = False

        # Включаем объект, если скрыт
        if obj.hide_select:
            obj.hide_select = False
        if obj.hide_viewport:
            obj.hide_viewport = False
        if obj.hide_render:
            obj.hide_render = False

        # Обновляем ViewLayer
        context.view_layer.update()

        # Снимаем выделение со всех объектов и выделяем нужный
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)

        # Устанавливаем объект как активный
        context.view_layer.objects.active = obj

        # Обновляем интерфейс
        context.view_layer.update()

        self.report({'INFO'}, f"Object '{obj.name}' selected.")
        return {'FINISHED'}

class OBJECT_OT_PickHit_rainToBake(bpy.types.Operator):
    """Pick Rain Splashes To Bake"""
    bl_idname = "object.pick_splashes_to_bake"
    bl_label = "Pick Rain To Bake"
    @classmethod
    def poll(cls, context):
        # Проверяем наличие коллекции "Physical Weather FX Collection" в активной сцене
        return any(collection.name == "Physical Weather FX Collection" for collection in context.view_layer.layer_collection.children)
    def execute(self, context):
        # Ищем объект, содержащий 'Hit_weather_splashes_fx' в имени
        obj = next((o for o in bpy.data.objects if "Hit_weather_splashes_fx" in o.name), None)

        if obj is None:
            self.report({'ERROR'}, "Object containing 'Hit_weather_splashes_fx' not found!")
            return {'CANCELLED'}
        """
        # Убедимся, что объект в корневой коллекции активной сцены
        if obj.name not in context.scene.collection.objects:
            context.scene.collection.objects.link(obj)
        """
        # Проверяем коллекции объекта и включаем их, если скрыты
        for collection in obj.users_collection:
            if collection.hide_select:
                collection.hide_select = False

        # Включаем объект, если скрыт
        if obj.hide_select:
            obj.hide_select = False
        if obj.hide_viewport:
            obj.hide_viewport = False
        if obj.hide_render:
            obj.hide_render = False

        # Обновляем ViewLayer
        context.view_layer.update()

        # Снимаем выделение со всех объектов и выделяем нужный
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)

        # Устанавливаем объект как активный
        context.view_layer.objects.active = obj

        # Обновляем интерфейс
        context.view_layer.update()

        # Добавляем текст "BAKE by pressing button below" в UI
        context.scene['bake_message'] = "BAKE by pressing button below"

        self.report({'INFO'}, f"Rain splashes object '{obj.name}' selected for baking")
        return {'FINISHED'}

class OBJECT_OT_ToggleRenderProblems(bpy.types.Operator):
    """Enable this if you have strange artifacts in cycles render, especially if motion blur is enabled"""
    bl_idname = "object.toggle_render_problems"
    bl_label = "Toggle Render Problems"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Toggle the value of if_render_problems between 0 and 1
        if context.scene.if_render_problems == 0.0:
            context.scene.if_render_problems = 1.0
        else:
            context.scene.if_render_problems = 0.0
        
        # Change the button text and highlight based on the state
        if context.scene.if_render_problems == 1.0:
            self.report({'INFO'}, "Render problems detected! Button is ON.")
        else:
            self.report({'INFO'}, "Render problems resolved. Button is OFF.")

        return {'FINISHED'}
class ToggleStableSplashesOperator(bpy.types.Operator):
    bl_idname = "scene.toggle_stable_splashes"
    bl_label = "Toggle Stable Splashes"

    def execute(self, context):
        # Переключаем значение между 0 и 1
        if context.scene.stable_splashes_toggle == 1.0:
            context.scene.stable_splashes_toggle = 0.0
        else:
            context.scene.stable_splashes_toggle = 1.0
        
        # Обновляем состояние кнопки (симулирован / сгенерирован)
        if context.scene.stable_splashes_toggle == 1.0:
            self.report({'INFO'}, "Generated")  # Текст на кнопке, когда 1
        else:
            self.report({'INFO'}, "Simulated [Experimental]")  # Текст на кнопке, когда 0
        
        return {'FINISHED'}
def load_custom_icons():
    global custom_icons
    custom_icons = bpy.utils.previews.new()
    icons_dir = os.path.join(os.path.dirname(__file__), "icons")
    custom_icons.load("icon_visible", os.path.join(icons_dir, "visible.png"), 'IMAGE')
    custom_icons.load("icon_hidden", os.path.join(icons_dir, "hidden.png"), 'IMAGE')
    custom_icons.load("puddles_locked", os.path.join(icons_dir, "puddles_locked.png"), 'IMAGE')
    custom_icons.load("puddles_unlocked", os.path.join(icons_dir, "puddles_unlocked.png"), 'IMAGE')
    custom_icons.load("delete_on_hit_off", os.path.join(icons_dir, "delete_on_hit_off.png"), 'IMAGE')
    custom_icons.load("delete_on_hit_on", os.path.join(icons_dir, "delete_on_hit_on.png"), 'IMAGE')
    custom_icons.load("clouds", os.path.join(icons_dir, "clouds.png"), 'IMAGE')
    custom_icons.load("lighting", os.path.join(icons_dir, "lighting.png"), 'IMAGE')
    custom_icons.load("clouds_lock", os.path.join(icons_dir, "clouds_lock.png"), 'IMAGE')
    custom_icons.load("clouds2", os.path.join(icons_dir, "clouds (2).svg"), 'IMAGE')
    custom_icons.load("detailed_sky", os.path.join(icons_dir, "detailed_sky.png"), 'IMAGE')
    custom_icons.load("airplane_trails", os.path.join(icons_dir, "airplane_trails.png"), 'IMAGE')
    custom_icons.load("gravity_waves", os.path.join(icons_dir, "gravity_waves.png"), 'IMAGE')
    custom_icons.load("simple_clouds", os.path.join(icons_dir, "simple_clouds.png"), 'IMAGE')
    custom_icons.load("stormy_clouds", os.path.join(icons_dir, "stormy_clouds.png"), 'IMAGE')
    custom_icons.load("small_clouds", os.path.join(icons_dir, "small_clouds.png"), 'IMAGE')
    
    custom_icons.load("overcast_heavy", os.path.join(icons_dir, "overcast_heavy.png"), 'IMAGE')
    custom_icons.load("fluffy_clouds", os.path.join(icons_dir, "fluffy_clouds.png"), 'IMAGE')
    custom_icons.load("dark_overcast_clouds", os.path.join(icons_dir, "dark_overcast_clouds.png"), 'IMAGE')
    custom_icons.load("dusty_smog", os.path.join(icons_dir, "dusty_smog.png"), 'IMAGE')
    custom_icons.load("dark_heavy_clouds", os.path.join(icons_dir, "dark_heavy_clouds.png"), 'IMAGE')
    custom_icons.load("light_big_clouds", os.path.join(icons_dir, "light_big_clouds.png"), 'IMAGE')
    custom_icons.load("fast_clouds_1_layer", os.path.join(icons_dir, "fast_clouds_1_layer.png"), 'IMAGE')
    custom_icons.load("fast_clouds_2_layer", os.path.join(icons_dir, "fast_clouds_2_layer.png"), 'IMAGE')
    
    custom_icons.load("lighting_long_branches", os.path.join(icons_dir, "Lighting Long Branches Weather FX.png"), 'IMAGE')
    custom_icons.load("lighting_no_branches", os.path.join(icons_dir, "Lighting Single No Branches Weather FX.png"), 'IMAGE')
    custom_icons.load("lighting_single", os.path.join(icons_dir, "Lighting Single Weather FX.png"), 'IMAGE')
    #custom_icons.load("detailed_sky", os.path.join(icons_dir, "detailed_sky.png"), 'IMAGE')
    
def unload_custom_icons():
    global custom_icons
    bpy.utils.previews.remove(custom_icons)
    custom_icons = None
# Регистрация классов и свойств
classes = [PHYSICAL_WEATHER_PT_MainPanel, WEATHER_OT_UpdateSnowToggle, WEATHER_OT_UpdateWeatherNodes, OBJECT_OT_ToggleWeatherFXVisibility, OBJECT_OT_ToggleWeatherSplashesFXVisibility, OBJECT_OT_EnableDeleteOnHitSnowFX,
OBJECT_OT_DisableDeleteOnHitSnowFX, OBJECT_OT_ToggleWind, OBJECT_OT_Toggle_Lock_Clouds, OBJECT_OT_ToggleFastClouds, OBJECT_OT_ToggleDisableRealize, OBJECT_OT_FastCloudsPopup,
OBJECT_OT_WindSettingsPopup,
OBJECT_OT_NoisyMistTurbulence,
OBJECT_OT_BakeClouds,
OBJECT_OT_DeleteBakeClouds,
OBJECT_OT_SetBakeModeAnimation_clouds,
OBJECT_OT_SetBakeModeStill_clouds,
OBJECT_OT_ShowBakingStatus_clouds,
OBJECT_OT_BakeCableSimulation_clouds,
OBJECT_OT_DeleteCableBake_clouds,
SceneProperties,
OBJECT_OT_UseCustomSky,
OBJECT_OT_UseBuiltInSky, 
OBJECT_OT_ApplySelectedSkyWorld,
SCENE_OT_toggle_overcast,
SCENE_OT_toggle_clouds_mode,
SCENE_OT_SetDetailedSky,
SCENE_OT_SetSmallClouds,
SCENE_OT_SetStormyClouds,
SCENE_OT_SetSimpleClouds,
SCENE_OT_SetGravityWaves,
SCENE_OT_SetAirplaneTrails,
OBJECT_OT_precipitation_adjustments,
SCENE_OT_FixBlackArtifacts,
OBJECT_OT_ToggleUnlockRainPos,
OBJECT_OT_toggle_camera_culling,
OBJECT_OT_toggle_precipitation_camera_culling,
PHYSICAL_WEATHER_PT_PresetsPanel,
weather_presets_OT_Add,
weather_presetsSettings,
PHYSICAL_WEATHER_PT_StartUp_Panel,
AssignCollectionsOperator, OBJECT_OT_hide_rain_viewport, OBJECT_OT_hide_rain_render,
SetTimeOfDayOperator,
WeatherFXSettings,
OBJECT_OT_PrepareScene,
OBJECT_OT_CreateDomain,
OBJECT_OT_FinishDomain, OBJECT_OT_FixRain, OBJECT_OT_MistDomainer, OBJECT_OT_SaveSelection, OBJECT_OT_ShowWfxDomainerList,
OBJECT_OT_HighlightObjects, OBJECT_OT_HighlightGround, OBJECT_OT_SaveSelectedAsObjects, OBJECT_OT_SaveSelectedAsGround,
OBJECT_OT_SelectProblematic, OBJECT_OT_AddWeatherFXGroundShader,
OBJECT_OT_SimplifyGroundShaderAllMats, OBJECT_OT_SimplifyGroundShaderAllMats_FPS_Plus, 
OBJECT_OT_AddWeatherFXGroundShader_FPS_Plus,
OBJECT_OT_AddWeatherFXObjectShader, OBJECT_OT_SimplifyObjectShaderAllMats,
OBJECT_OT_Perform_Add_And_Reroute, OBJECT_OT_RunWeatherFXPipeline,
OBJECT_OT_FixMist, OBJECT_OT_ExecutePipeline,
OBJECT_OT_ImportSky,
OBJECT_OT_ToggleSelectionForCollection, OBJECT_OT_ClearAllWeatherFX,
OBJECT_OT_UnlockTemperatureNodesSwitch, OBJECT_OT_SetTemperatureCold, OBJECT_OT_SetTemperatureWarm,
OBJECT_OT_RemoveFromWFXDomainer, OBJECT_OT_RemoveFromObjects, OBJECT_OT_RemoveFromGroundObjects,
OBJECT_OT_BakeAllSimulationNodesWFX, OBJECT_OT_DeleteVisibleSimulationNodesCachewfx,
OBJECT_OT_SelectProblematicMaterial, OBJECT_OT_ResolveProblematicMaterial,
OBJECT_OT_SelectProblematicObjectMaterial, OBJECT_OT_ResolveProblematicObjectMaterial,
OBJECT_OT_ToggleAdditionalPrecipitation, OBJECT_OT_ToggleWindyParticles,
OBJECT_OT_SetWindyPreset,
OBJECT_OT_CreateDomainerParticlesLayer,
OBJECT_OT_FixWindy,
SCENE_OT_Setovercast_heavy,  
SCENE_OT_Setfluffy_clouds,
SCENE_OT_Setdark_overcast_clouds,
SCENE_OT_Setdusty_smog,
SCENE_OT_Setdark_heavy_clouds,
SCENE_OT_Setlight_big_clouds,
OBJECT_OT_RemoveAllWeatherFXNodes, OBJECT_OT_RestoreAllWeatherFX,
OBJECT_OT_SelectNoisyFogDomain,
RemoveUnusedFPSGroundShaderWeatherFXOperator, RemoveUnusedFPSObjectShaderWeatherFXOperator,
WEATHER_VFX_OT_SplitScenes, weather_coldSettings, weather_warmSettings, OBJECT_OT_AddLighting,
OBJECT_OT_AddLighting_no_branches, OBJECT_OT_AddLighting_long,
OBJECT_OT_ActivateLightingAtFrame, OBJECT_OT_PickCloudsToBake, OBJECT_OT_PickHit_rainToBake, OBJECT_OT_PickRainToBake,
OBJECT_OT_ToggleRenderProblems, ToggleStableSplashesOperator

]

def register():
    # Добавляем список пресетов в window_manager
    # Toggle for Noisy Fog Domain (pressed/unpressed)
    bpy.types.Scene.noisy_fog_toggled = bpy.props.BoolProperty(
        name="Noisy Fog Toggled",
        description="Track whether Noisy Fog Gizmo is ON or OFF",
        default=False
    )
    # Whether to show instructions popup
    bpy.types.Scene.noisy_fog_show_instructions = bpy.props.BoolProperty(
        name="Show instructions again",
        description="Show popup instructions when toggling ON",
        default=True
    )
    bpy.types.WindowManager.weather_presets_previews = bpy.props.EnumProperty(
        name="Weather Presets",
        description="Select a weather preset",
        items=[
            ('windy', "Windy", "Apply windy preset"),
            ('cloudy', "Cloudy", "Apply cloudy preset"),
            ('rainy', "Rainy", "Apply rainy preset"),
            ('sunny', "Sunny", "Apply sunny preset"),
            ('Hot', "Hot", "Apply hot preset"),
        ],
        default='windy'
    )
    bpy.types.Scene.precipitation_camera_culling = bpy.props.FloatProperty(
        name="Camera Culling Rain",
        description="Control the camera culling clouds value",
        default=0.0,
        min=0.0,
        max=1.0,
        update=lambda self, context: precipitation_camera_culling(self, context)
    )
    bpy.types.Scene.precipitation_camera_culling_toggle = bpy.props.BoolProperty(
        name="Enable Camera Culling Clouds",
        default=False
        )
    bpy.types.Scene.unlock_rain_pos = bpy.props.FloatProperty(
        name="Unlock Rain Position",
        description="Property to unlock rain position",
        default=0.0,
        min=0.0,
        max=1.0,
        update=lambda self, context: update_all_nodes_by_label("unlock_rain_pos", self.unlock_rain_pos)
    )
    bpy.types.Scene.show_domain_scale = bpy.props.BoolProperty(
        name="Show Domain Scale",
        description="Toggle the visibility of Domain Scale property",
        default=False
    )
    bpy.types.Scene.domain_scale = bpy.props.FloatProperty(
        name="Domain Scale",
        description="Adjust the domain scale value",
        default=0.0,
        min=0.0,
        max=10.0,
        update=update_domain_scale
    )
    bpy.types.Scene.wind_x = bpy.props.FloatProperty(
        name="Wind X",
        description="Adjust the X direction of the wind",
        default=0.0,
        min=-1,
        max=1,
        update=update_wind_x
)

    bpy.types.Scene.wind_z = bpy.props.FloatProperty(
        name="Wind Z",
        description="Adjust the Z direction of the wind",
        default=0.0,
        min=-1,
        max=1,
        update=update_wind_z
    )
    bpy.types.Scene.wetness = bpy.props.FloatProperty(
        name="Wetness",
        description="Adjust the wetness value",
        default=0.0,
        min=0,
        max=2.0,
        update=update_wetness
    )
    bpy.types.Scene.temperature = bpy.props.FloatProperty(
        name="Temperature",
        description="Adjust the temperature value",
        default=20.0,
        min=-50.0,
        max=50.0,
        update=update_temperature
    )
    bpy.types.Scene.temperature_unit = bpy.props.EnumProperty(
        name="Temperature Unit",
        description="Select the temperature unit",
        items=[
            ('CELSIUS', "Celsius", "Use Celsius"),
            ('FAHRENHEIT', "Fahrenheit", "Use Fahrenheit")
        ],
        default='CELSIUS',
        update=update_temperature_unit
    )
    bpy.types.Scene.precipitation = bpy.props.FloatProperty(
        name="Precipitation",
        description="Adjust the precipitation value",
        default=0.0,
        min=0.0,
        max=10.0,
        update=update_precipitation
    )
    bpy.types.Scene.windy = bpy.props.FloatProperty(
        name="Windy",
        description="Adjust the wind intensity value",
        default=0.0,
        min=0.0,
        max=2.0,
        update=update_windy
    )
    bpy.types.Scene.cloudy = bpy.props.FloatProperty(
        name="Cloudy",
        description="Adjust the cloudiness value",
        default=0.0,
        min=0.0,
        max=4.0,
        update=update_cloudy
    )
    
    bpy.types.Scene.mist = bpy.props.FloatProperty(
        name="Mist",
        description="Adjust the mist intensity",
        default=0.0,
        min=0.0,
        max=10.0,
        update=update_mist
    )
    bpy.types.Scene.emissive_mist = bpy.props.BoolProperty(
        name="Emissive Mist",
        description="Enable emissive mist in Geometry Nodes",
        default=False,
        update=update_emissive_mist
    )
    bpy.types.Scene.emissive_horizon = bpy.props.BoolProperty(
        name="Emissive horizon",
        description="Enable emissive Horizon in Geometry Nodes",
        default=False,
        update=update_emissive_horizon
    )
    bpy.types.Scene.emissive_noisy_mist = bpy.props.BoolProperty(
        name="emissive noisy mist",
        description="Enable emissive_noisy_mist in Geometry Nodes",
        default=False,
        update=update_emissive_noisy_mist
    )
    bpy.types.Scene.precipitation_controls_wetness = bpy.props.BoolProperty(
        name="Precipitation Controls Wetness",
        description="Enable or disable precipitation controlling wetness",
        default=True,
        update=update_precipitation
    )
    bpy.types.Scene.snow = bpy.props.FloatProperty(
        name="Snow",
        description="Adjust the snow intensity",
        default=0.0,
        min=0.0,
        max=2.0,
        update=update_snow
    )
    bpy.types.Scene.seed_wetness = bpy.props.FloatProperty(
        name="Seed Wetness",
        description="Adjust the seed value for Noise Texture",
        default=0.0,
        min=0.0,
        max=9999.0,
        update=update_noise_seed  # Связано с обновлением значения
    )
    bpy.types.Scene.delete_on_hit_snow_fx = bpy.props.BoolProperty(
        name="Delete on Hit Snow FX",
        description="Toggle boolean nodes for delete_on_hit_snow_fx",
        default=False,
        update=lambda self, context: handle_delete_on_hit_snow_fx(context.scene)
)
    bpy.types.Scene.domain_scale = bpy.props.FloatProperty(
        name="Domain Scale",
        description="Adjust the domain scale for geometry and shaders",
        default=1.0,
        min=0.0,
        max=10.0,
        update=update_domain_scale
    )
    bpy.types.Scene.snow_weight = bpy.props.FloatProperty(
        name="Snow Weight",
        description="Snow Weight factor",
        default=-0.08,
        min=-1.0,
        max=0.0,
        update=update_snow_weight  # <-- ВАЖНО: здесь указываем обработчик
)
    bpy.types.Scene.unlock_domain_scale = bpy.props.BoolProperty(
        name="Show More Settings",
        description="Click to reveal more settings",
        default=False
)
    bpy.types.Scene.clouds_weight = bpy.props.FloatProperty(
        name="clouds_weight",
        description="Adjust the cloudiness value",
        default=0.0,
        min=0.0,
        max=1.0,
        update=update_clouds_weight
    )
    bpy.types.Scene.lock_clouds_pos = bpy.props.FloatProperty(
        name="Lock Clouds",
        description="Toggle locking/unlocking clouds positions",
        default=0.0,
        min=0.0,
        max=1.0,
        update=update_lock_clouds_pos
    )
    bpy.types.Scene.lighting = bpy.props.FloatProperty(
        name="Lighting",
        description="Adds Lighting",
        default=0.0,
        min=0.0,
        max=1.0,
        update=update_lighting
    )
    bpy.types.Scene.toggle_fast_clouds = bpy.props.FloatProperty(
        name="Toggle Fast Clouds",
        description="Toggle locking/unlocking toggle_fast_clouds positions",
        default=0.0,
        min=0.0,
        max=1.0,
        update=update_toggle_fast_clouds
    )
    bpy.types.Scene.disable_realize = bpy.props.FloatProperty(
        name="Toggle disable_realize",
        description="Toggle locking/unlocking disable_realize positions",
        default=1.0,
        min=0.0,
        max=1.0,
        update=update_disable_realize
    )
    bpy.types.Scene.clouds_1_layer = bpy.props.FloatProperty(
        name="Clouds 1 Layer",
        description="Adjust Clouds 1 Layer value",
        default=0.0,
        min=0.0,
        max=1.0,
        update=update_clouds_1_layer  # Функция обновления
    )

    bpy.types.Scene.clouds_1_layer_toggle = bpy.props.BoolProperty(
        name="Toggle Clouds 1 Layer",
        description="Toggle Clouds 1 Layer between 0.0 and 1.0",
        default=False,
        update=update_clouds_1_layer_toggle  # Функция обновления
    )  
    bpy.types.Scene.clouds_2_layer = bpy.props.FloatProperty(
        name="Clouds 2 Layer",
        description="Adjust Clouds 2 Layer value",
        default=0.0,
        min=0.0,
        max=1.0,
        update=update_clouds_2_layer  # Функция обновления
    )

    bpy.types.Scene.clouds_2_layer_toggle = bpy.props.BoolProperty(
        name="Toggle Clouds 2 Layer",
        description="Toggle Clouds 2 Layer between 0.0 and 1.0",
        default=False,
        update=update_clouds_2_layer_toggle  # Функция обновления
    )     
    bpy.types.Scene.precipitation_angle_wfx = bpy.props.FloatProperty(
        name="Wind Angle Settings",
        description="Adjust wind settings",
        default=0.0,
        min=0.0,
        max=6.28319,
        subtype='ANGLE',
        update=update_precipitation_angle_wfx  # Функция обновления
    )
    bpy.types.Scene.show_rain_domain = bpy.props.FloatProperty(
        name="Show Rain Domain",
        description="Show Rain Spawner Object",
        default=0.0,
        min=0.0,
        max=1.0,
        update=update_show_rain_domain  # Функция обновления
    )

    bpy.types.Scene.show_rain_domain_toggle = bpy.props.BoolProperty(
        name="Toggles Rain Domain On/Off",
        description="Toggles Rain Domain",
        default=False,
        update=update_show_rain_domain_toggle  # Функция обновления
    )
    
    # show_rain_wind_arrow 
    bpy.types.Scene.show_rain_wind_arrow = bpy.props.FloatProperty(
        name="Show Rain Wind Arrow",
        description="Show Rain Wind Object",
        default=0.0,
        min=0.0,
        max=1.0,
        update=update_show_rain_wind_arrow  # Функция обновления
    )

    bpy.types.Scene.show_rain_wind_arrow_toggle = bpy.props.BoolProperty(
        name="Toggles Rain Wind Arrow On/Off",
        description="Toggles Rain Wind Arrow",
        default=False,
        update=update_show_rain_wind_arrow_toggle  # Функция обновления
    )
    
    #noise_mist
    bpy.types.Scene.noise_mist = bpy.props.FloatProperty(
        name="Noisy Mist Intensity",
        description="Adjust Noisy Mist",
        default=0.0,
        min=0.0,
        max=10.0,
        update=update_noise_mist  # Функция обновления
    )
    #mist_turbulence
    bpy.types.Scene.mist_turbulence = bpy.props.FloatProperty(
        name="Noisy Mist Intensity",
        description="Adjust Noisy Mist",
        default=1.0,
        min=0.0,
        max=10.0,
        update=mist_turbulence  # Функция обновления
    )
    #mist_height
    bpy.types.Scene.mist_height = bpy.props.FloatProperty(
        name="Noisy Mist Height",
        description="Adjust Noisy Mist height",
        default=50.0,
        min=0.0,
        max=50.0,
        update=mist_height  # Функция обновления
    )
    bpy.types.Scene.mist_color = bpy.props.FloatVectorProperty(
        name="Mist Color",
        description="Adjust the color of the mist",
        subtype='COLOR',
        default=(1.0, 1.0, 1.0),
        min=0.0,
        max=1.0,
        update=update_mist_color
    )
    #mist_color_main
    bpy.types.Scene.mist_color_main = bpy.props.FloatVectorProperty(
        name="Mist Color Main",
        description="Adjust the color of the mist",
        subtype='COLOR',
        default=(1.0, 1.0, 1.0),
        min=0.0,
        max=1.0,
        update=update_mist_color_main
    )
    #rain_weight
    bpy.types.Scene.rain_weight = bpy.props.FloatProperty(
        name="Rain Weight",
        description="Adjust rain weight",
        default=-0.05,
        min=-3.0,
        max=0.2,
        update=rain_weight
    )
    bpy.types.Scene.cloudy_light = bpy.props.FloatProperty(
        name="Light Clouds 1 Layer Density",
        description="Light Clouds Density",
        default=0.04,
        min=0.0,
        max=1.0,
        update=cloudy_light  # Функция обновления
    )
    bpy.types.Scene.cloudy_light_2 = bpy.props.FloatProperty(
        name="Light Clouds 2 Layer Density",
        description="Light 2 Clouds Density",
        default=0.1,
        min=0.0,
        max=0.5,
        update=cloudy_light_2  # Функция обновления
    )
    bpy.types.Scene.seed_master_clouds = bpy.props.IntProperty(
        name="seed_master_clouds",
        description="seed_master_clouds",
        default=1,
        min=0,
        max=2016,
        update=seed_master_clouds  # Функция обновления
    )
    bpy.types.Scene.sun_pos = bpy.props.FloatProperty(
        name="Sun Elevation",
        description="Sun elevation in degrees",
        subtype='ANGLE',
        default=pi / 6,  # 30° в радианах
        min=-1 * pi,
        max=2 * pi,      # 360° в радианах
        update=sun_pos    # Убедитесь, что функция update определена
    )

    bpy.types.Scene.sun_rot = bpy.props.FloatProperty(
        name="Sun Rotation",
        description="Sun Rotation in degrees",
        subtype='ANGLE',
        default=0.0,      # 0° в радианах
        min=-1 * pi,
        max=2 * pi,      # 360° в радианах
        update=sun_rot    # Убедитесь, что функция update определена
    )
    bpy.types.Scene.sun_size = bpy.props.FloatProperty(
        name="sun_size",
        description="sun_size",
        default=0.008,
        min=0.0,
        max=1.0,
        update=sun_size  # Функция обновления
    )
    bpy.types.Scene.sun_intensity = bpy.props.FloatProperty(
        name="sun_intensity",
        description="sun_intensity",
        default=1.0,
        min=0.0,
        max=15.0,
        update=sun_intensity  # Функция обновления
    )
    bpy.types.Scene.overcast_is_controlled_by_rain = bpy.props.FloatProperty(
        name="overcast_is_controlled_by_rain",
        description="overcast_is_controlled_by_rain",
        default=0.0,
        min=0.0,
        max=1.0,
        update=overcast_is_controlled_by_rain  # Функция обновления
    )
    bpy.types.Scene.master_scale_shader = bpy.props.FloatProperty(
        name="master_scale_shader",
        description="master_scale_shader",
        default=-8.0,
        min=-50.0,
        max=100.0,
        update=master_scale_shader  # Функция обновления
    )
    #overcast_sky_manual
    bpy.types.Scene.overcast_sky_manual = bpy.props.FloatProperty(
        name="overcast_sky_manual",
        description="overcast_sky_manual",
        default=0.0,
        min=0.0,
        max=10.0,
        update=overcast_sky_manual  # Функция обновления
    )
    bpy.types.Scene.clouds_mode = EnumProperty(
        name="Clouds Mode",
        description="Toggle between Fast and Pro modes for Additional Clouds Layers",
        items=[
            ('FAST', "Fast", "Fast mode for Additional Clouds Layers"),
            ('PRO', "Pro", "Pro mode for Additional Clouds Layers")
        ],
        default='FAST',
        update=lambda self, context: update_clouds_mode(context)
    )
    bpy.types.Scene.show_black_artifacts_msg = bpy.props.BoolProperty(
        name="Show Black Artifacts Fix",
        description="Show a help message about black artifacts fix",
        default=False
    )
    bpy.types.Scene.camera_culling_clouds = bpy.props.FloatProperty(
        name="Camera Culling Clouds",
        description="Control the camera culling clouds value",
        default=0.0,
        min=0.0,
        max=1.0,
        update=lambda self, context: update_camera_culling_clouds(self, context)
    )
    bpy.types.Scene.camera_culling_toggle = bpy.props.BoolProperty(
    name="Enable Camera Culling Clouds",
    default=True
)
    bpy.types.Scene.clouds_scale = bpy.props.FloatProperty(
        name="clouds_scale",
        description="clouds_scale",
        default=1.0,
        min=0.0,
        max=3.0,
        update=clouds_scale  # Функция обновления
    )
        # Можем сделать Enum, если хотим взаимоисключающий выбор
    bpy.types.Scene.fx_mode = bpy.props.EnumProperty(
        name="FX Mode",
        items=[
            ('PROCEDURAL', "Procedural Effects", "Use procedural ground shader"),
            ('FPS_PLUS', "FPS+ Shaders", "Use FPS+ ground shader"),
        ],
        default='PROCEDURAL',
        update=update_fx_mode
    )
    bpy.types.Scene.use_fps_plus = bpy.props.BoolProperty(
        name="Use FPS+",
        description="Toggle whether FPS+ shader is used",
        default=True
    )
    bpy.types.Scene.wetness_intensity = bpy.props.FloatProperty(
        name="wetness_intensity",
        description="wetness_intensity",
        default=0.5,
        min=0.0,
        max=1.0,
        update=wetness_intensity  # Функция обновления
    )


    bpy.types.Scene.bump_master_wfx = bpy.props.FloatProperty(
            name="bump_master_wfx",
            description="bump_master_wfx",
            default=0.0,
            min=-1.0,
            max=1.0,
            update=bump_master_wfx  # Функция обновления
        )
    bpy.types.Scene.lighting_seed = bpy.props.FloatProperty(
            name="lighting_seed",
            description="lighting_seed",
            default=0.0,
            min=-100000.0,
            max=100000.0,
            update=lighting_seed  # Функция обновления
        )
    bpy.types.Scene.lighting_scale = bpy.props.FloatProperty(
            name="lighting_scale",
            description="lighting_scale",
            default=1.0,
            min=-10.0,
            max=10.0,
            update=lighting_scale  # Функция обновления
        ) 
        
        
    bpy.types.Scene.enable_additional_precipitation = bpy.props.FloatProperty(
        name="enable_additional_precipitation",
        description="enable_additional_precipitation",
        default=0.0,
        min=0,
        max=1.0,
        update=enable_additional_precipitation
    )
    bpy.types.Scene.enable_windy_particles = bpy.props.FloatProperty(
        name="enable_windy_particles",
        description="enable_windy_particles",
        default=0.0,
        min=0.0,
        max=1.0,
        update=enable_windy_particles
    )
    bpy.types.Scene.active_windy_preset = bpy.props.FloatProperty(
        name="active_windy_preset",
        description="active_windy_preset",
        default=0.0,
        min=0,
        max=5.0,
        update=active_windy_preset
    )
    bpy.types.Scene.windy_particles_density = bpy.props.FloatProperty(
        name="windy_particles_density",
        description="windy_particles_density",
        default=0.0,
        min=0,
        max=1.0,
        subtype='FACTOR',
        update=windy_particles_density
    )
    bpy.types.Scene.additional_precip_weight_multiplier = bpy.props.FloatProperty(
        name="additional_precip_weight_multiplier",
        description="additional_precip_weight_multiplier",
        default=-1.0,
        min=-2.0,
        max=2.0,
        update=additional_precip_weight_multiplier
    )
    bpy.types.Scene.additional_precipitation_density = bpy.props.FloatProperty(
        name="additional_precipitation_density",
        description="additional_precipitation_density",
        default=0.0,
        min=0.0,
        max=1.0,
        subtype='FACTOR',
        update=additional_precipitation_density
    )
    bpy.types.Scene.windy_particles_weight = bpy.props.FloatProperty(
        name="windy_particles_weight",
        description="windy_particles_weight",
        default=-0.2,
        min=-1.0,
        max=1.0,
        update=windy_particles_weight
    )
    bpy.types.Scene.additional_precip_size = bpy.props.FloatProperty(
        name="additional_precip_size",
        description="additional_precip_size",
        default=1.0,
        min=-3.0,
        max=3.0,
        update=additional_precip_size
    )
    bpy.types.Scene.windy_particles_size = bpy.props.FloatProperty(
        name="windy_particles_size",
        description="windy_particles_size",
        default=1.0,
        min=-3.0,
        max=3.0,
        update=windy_particles_size
    )
    bpy.types.Scene.ozone_wfx = bpy.props.FloatProperty(
        name="ozone_wfx",
        description="ozone_wfx",
        default=0.0,
        min=-5.0,
        max=10.0,
        update=ozone_wfx
    )
    bpy.types.Scene.wind_strength_multiplier = bpy.props.FloatProperty(
        name="wind_strength_multiplier",
        description="wind_strength_multiplier",
        default=1.0,
        min=0.0,
        max=2.0,
        update=wind_strength_multiplier
    )
    
    
    bpy.types.Scene.horizon_height = bpy.props.FloatProperty(
        name="horizon_height",
        description="horizon_height",
        default=0.3,
        min=0.0,
        max=1.0,
        update=horizon_height
    )
    bpy.types.Scene.horizon_density = bpy.props.FloatProperty(
        name="horizon_density",
        description="horizon_density",
        default=3.0,
        min=0.0,
        max=25.0,
        update=horizon_density
    )
    bpy.types.Scene.horizon_distance = bpy.props.FloatProperty(
        name="horizon_distance",
        description="horizon_distance",
        default=12.0,
        min=0.0,
        max=35.0,
        update=horizon_distance
    )
    bpy.types.Scene.wfx_3d_clouds_seed = bpy.props.IntProperty(
        name="wfx_3d_clouds_seed",
        description="wfx_3d_clouds_seed",
        default=1,
        min=0,
        max=999,
        update=wfx_3d_clouds_seed
    )
    bpy.types.Scene.emissive_rain_add_precip = bpy.props.FloatProperty(
        name="emissive_rain_add_precip",
        description="emissive_rain_add_precip",
        default=12.0,
        min=0.0,
        max=3.0,
        update=emissive_rain_add_precip
    )
    bpy.types.Scene.snow_age = bpy.props.IntProperty(
        name="snow_age",
        description="snow_age",
        default=160,
        min=0,
        max=1000,
        update=snow_age
    )
    bpy.types.Scene.rain_age = bpy.props.IntProperty(
        name="rain_age",
        description="rain_age",
        default=100,
        min=0,
        max=1000,
        update=rain_age
    )
    bpy.types.Scene.snow_size = bpy.props.FloatProperty(
        name="snow_size",
        description="snow_size",
        default=0.03,
        min=0.0,
        max=1.0,
        update=snow_size
    )
    
    bpy.types.Scene.rain_scale = bpy.props.FloatProperty(
        name="rain_scale",
        description="rain_scale",
        default=2.0,
        min=0.0,
        max=10.0,
        update=rain_scale
    )
    bpy.types.Scene.rain_length = bpy.props.FloatProperty(
        name="rain_length",
        description="rain_length",
        default=1.0,
        min=0.0,
        max=10.0,
        update=rain_length
    )
    bpy.types.Scene.if_render_problems = bpy.props.FloatProperty(
        name="if_render_problems",
        description="if_render_problems",
        default=0.0,
        min=0.0,
        max=1.0,
        update=if_render_problems
    )
    bpy.types.Scene.snow_turbulence = bpy.props.FloatProperty(
        name="snow_turbulence",
        description="snow_turbulence",
        default=0.1,
        min=0.0,
        max=1.0,
        update=snow_turbulence  # Функция обновления
    )
    bpy.types.Scene.reduce_gravity_snow = bpy.props.FloatProperty(
        name="reduce_gravity_snow",
        description="reduce_gravity_snow",
        default=1.2,
        min=1.0,
        max=5.0,
        update=reduce_gravity_snow  # Функция обновления
    )
    bpy.types.Scene.reduce_gravity = bpy.props.FloatProperty(
        name="reduce_gravity",
        description="reduce_gravity",
        default=5.0,
        min=5.0,
        max=30.0,
        update=reduce_gravity  # Функция обновления
    )
    bpy.types.Scene.stable_splashes_toggle = bpy.props.FloatProperty(
        name="stable_splashes_toggle",
        description="stable_splashes_toggle",
        default=0.0,
        min=0.0,
        max=1.0,
        update=stable_splashes_toggle  # Функция обновления
    )
    
    
    bpy.types.Scene.col_1 = bpy.props.PointerProperty(type=bpy.types.Collection)
    bpy.types.Scene.col_2 = bpy.props.PointerProperty(type=bpy.types.Collection)
    
    bpy.types.Scene.show_help = bpy.props.BoolProperty(name="Show Help", default=False)
    bpy.types.Scene.show_temperature_buttons = bpy.props.BoolProperty(default=False)
    

    bpy.types.WindowManager.weather_preset_filter = bpy.props.EnumProperty(
        name="Weather Preset Filter",
        description="Choose between Warm and Cold weather presets",
        items=[
            ("ALL", "All", "Show All Weather Presets"),
            ("WARM", "Warm", "Show Warm Weather Presets"),
            ("COLD", "Cold", "Show Cold Weather Presets"),

        ],
        default="ALL"
    )

    
    
    
    for cls in classes:
        bpy.utils.register_class(cls)
    register_properties()
    
    # Добавляем обработчик инициализации
    bpy.app.handlers.load_post.append(initialize_previous_temperature)
    
    # Добавление обработчика автoобновления
    bpy.app.handlers.depsgraph_update_post.append(auto_update_weather_nodes)
    load_custom_icons()



def unregister():
    unload_custom_icons()
    del bpy.types.WindowManager.weather_presets_previews
   
    
    del bpy.types.WindowManager.weather_preset_filter
    
    del bpy.types.Scene.reduce_gravity
    del bpy.types.Scene.reduce_gravity_snow
    del bpy.types.Scene.snow_turbulence
    
    
    
    del bpy.types.Scene.stable_splashes_toggle
    del bpy.types.Scene.if_render_problems
    del bpy.types.Scene.rain_scale
    del bpy.types.Scene.rain_length
    
    del bpy.types.Scene.snow_size
    del bpy.types.Scene.snow_age
    del bpy.types.Scene.rain_age
    del bpy.types.Scene.emissive_rain_add_precip
    del bpy.types.Scene.wfx_3d_clouds_seed
    del bpy.types.Scene.horizon_height
    del bpy.types.Scene.horizon_density
    del bpy.types.Scene.horizon_distance
    
    del bpy.types.Scene.wind_strength_multiplier
    del bpy.types.Scene.windy_particles_size
    del bpy.types.Scene.additional_precip_size
    del bpy.types.Scene.windy_particles_weight
    del bpy.types.Scene.enable_windy_particles
    del bpy.types.Scene.enable_additional_precipitation
    del bpy.types.Scene.active_windy_preset
    del bpy.types.Scene.windy_particles_density
    del bpy.types.Scene.additional_precip_weight_multiplier
    del bpy.types.Scene.additional_precipitation_density
    del bpy.types.Scene.unlock_rain_pos
    del bpy.types.Scene.show_domain_scale
    del bpy.types.Scene.domain_scale
    del bpy.types.Scene.wind_x
    del bpy.types.Scene.wind_z
    del bpy.types.Scene.wetness
    del bpy.types.Scene.temperature
    del bpy.types.Scene.temperature_unit
    del bpy.types.Scene.precipitation
    del bpy.types.Scene.windy
    del bpy.types.Scene.cloudy
    del bpy.types.Scene.mist
    del bpy.types.Scene.emissive_mist
    del bpy.types.Scene.emissive_horizon
    del bpy.types.Scene.precipitation_controls_wetness
    del bpy.types.Scene.snow
    del bpy.types.Scene.seed_wetness
    del bpy.types.Scene.delete_on_hit_snow_fx
    del bpy.types.Scene.domain_scale
    del bpy.types.Scene.unlock_domain_scale
    del bpy.types.Scene.snow_weight
    del bpy.types.Scene.clouds_weight
    del bpy.types.Scene.lock_clouds_pos
    del bpy.types.Scene.lighting
    del bpy.types.Scene.toggle_fast_clouds
    del bpy.types.Scene.disable_realize
    del bpy.types.Scene.clouds_1_layer
    del bpy.types.Scene.clouds_1_layer_toggle
    del bpy.types.Scene.clouds_2_layer
    del bpy.types.Scene.clouds_2_layer_toggle
    del bpy.types.Scene.precipitation_angle_wfx
    del bpy.types.Scene.show_rain_domain
    del bpy.types.Scene.show_rain_domain_toggle
    del bpy.types.Scene.show_rain_wind_arrow_toggle
    del bpy.types.Scene.show_rain_wind_arrow
    del bpy.types.Scene.noise_mist
    del bpy.types.Scene.emissive_noisy_mist
    del bpy.types.Scene.mist_turbulence
    del bpy.types.Scene.mist_height
    del bpy.types.Scene.mist_color
    del bpy.types.Scene.mist_color_main
    del bpy.types.Scene.rain_weight
    del bpy.types.Scene.cloudy_light
    del bpy.types.Scene.cloudy_light_2
    del bpy.types.Scene.seed_master_clouds
    del bpy.types.Scene.sun_pos
    del bpy.types.Scene.sun_rot
    del bpy.types.Scene.sun_intensity
    del bpy.types.Scene.sun_size
    del bpy.types.Scene.overcast_is_controlled_by_rain
    del bpy.types.Scene.clouds_mode
    del bpy.types.Scene.show_black_artifacts_msg
    del bpy.types.Scene.camera_culling_clouds
    del bpy.types.Scene.camera_culling_toggle
    del bpy.types.Scene.clouds_scale
    del bpy.types.Scene.precipitation_camera_culling
    del bpy.types.Scene.precipitation_camera_culling_toggle
    del bpy.types.Scene.weather_presets
    del bpy.types.Scene.col_1
    del bpy.types.Scene.col_2
    del bpy.types.Scene.show_help
    del bpy.types.Scene.use_fps_plus
    del bpy.types.Scene.master_scale_shader
    del bpy.types.Scene.wetness_intensity
    del bpy.types.Scene.bump_master_wfx
    del bpy.types.Scene.lighting_seed
    del bpy.types.Scene.lighting_scale
    del bpy.types.Scene.ozone_wfx
    del bpy.types.Scene.noisy_fog_toggled
    del bpy.types.Scene.noisy_fog_show_instructions

    
    
    del bpy.types.Scene.weather_cold
    for pcoll in weather_cold_collection.values():
        bpy.utils.previews.remove(pcoll)
    weather_cold_collection.clear()
    
    
    for pcoll in weather_presets_collection.values():
        bpy.utils.previews.remove(pcoll)
    weather_presets_collection.clear()
 

    for cls in classes:
        bpy.utils.unregister_class(cls)
    unregister_properties()
    
    # Удаляем обработчик инициализации
    if initialize_previous_temperature in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(initialize_previous_temperature)
    
    # Удаляем обработчик автoобновления
    if auto_update_weather_nodes in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(auto_update_weather_nodes)


            
def register_auto_update():
    bpy.app.handlers.depsgraph_update_post.append(auto_update_weather_nodes)

def unregister_auto_update():
    bpy.app.handlers.depsgraph_update_post.remove(auto_update_weather_nodes)

@bpy.app.handlers.persistent
def initialize_previous_temperature(scene):
    """Инициализирует previous_temperature при загрузке сцены."""
    if hasattr(scene, 'previous_temperature'):
        scene.previous_temperature = scene.temperature
def register_properties():
    bpy.types.Scene.optimize_message = bpy.props.StringProperty(
        name="Optimize Message",
        description="Сообщение, отображаемое в панели",
        default="Instructions will appear here."
    )
    bpy.types.Scene.previous_temperature = bpy.props.FloatProperty(
        name="Previous Temperature",
        description="Хранит предыдущее значение температуры",
        default=0.0  # Значение по умолчанию
    )
    bpy.types.Scene.my_props = bpy.props.PointerProperty(type=SceneProperties)
    bpy.types.Scene.weather_presets = bpy.props.PointerProperty(type=weather_presetsSettings)
    bpy.types.Scene.weather_fx_settings = bpy.props.PointerProperty(type=WeatherFXSettings)
    
    bpy.types.WindowManager.weather_presets_previews = bpy.props.EnumProperty(
        name="Weather Icons",
        items=generate_weather_presets_previews,
        description="Select Weather"
    )
    
    pcoll = bpy.utils.previews.new()
    pcoll.images_location = ""
    pcoll.weather_presets_previews = ()
    weather_presets_collection["main"] = pcoll
    
    bpy.types.Scene.weather_cold = bpy.props.PointerProperty(type=weather_coldSettings)
    bpy.types.WindowManager.weather_cold_previews = bpy.props.EnumProperty(
        name=" ",
        items=generate_weather_cold_previews,
        description=" "
    )
    
    pcoll = bpy.utils.previews.new()
    pcoll.images_location = ""
    pcoll.weather_cold_previews = ()
    weather_cold_collection["main"] = pcoll 
    
    
    bpy.types.Scene.weather_warm = bpy.props.PointerProperty(type=weather_warmSettings)
    bpy.types.WindowManager.weather_warm_previews = bpy.props.EnumProperty(
        name=" ",
        items=generate_weather_warm_previews,
        description=" "
    )
    
    pcoll = bpy.utils.previews.new()
    pcoll.images_location = ""
    pcoll.weather_warm_previews = ()
    weather_warm_collection["main"] = pcoll 
# Удаление свойства 'optimized' при завершении
def unregister_properties():
   
    
    del bpy.types.Scene.optimize_message
    del bpy.types.Scene.previous_temperature
    del bpy.types.Scene.my_props
    del bpy.types.Scene.weather_presets
    del bpy.types.Scene.weather_fx_settings
    for pcoll in weather_presets_collection.values():
        bpy.utils.previews.remove(pcoll)
    weather_presets_collection.clear()
    del bpy.types.Scene.weather_cold
    for pcoll in weather_cold_collection.values():
        bpy.utils.previews.remove(pcoll)
    weather_cold_collection.clear()
    del bpy.types.Scene.weather_warm
    for pcoll in weather_warm_collection.values():
        bpy.utils.previews.remove(pcoll)
    weather_warm_collection.clear()

if __name__ == "__main__":
    register()

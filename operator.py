import bpy

class AssignCollectionsOperator(bpy.types.Operator):
    bl_idname = "object.assign_collections"
    bl_label = "Assign Collections"
    
    def execute(self, context):
        col_1 = context.scene.col_1
        col_2 = context.scene.col_2
        
        # Проверяем, что объект "Rain+ _weather_fx" существует
        rain_obj = bpy.data.objects.get("Rain+ _weather_fx")
        if rain_obj:
            # Поиск модификатора GeoNodes с именем, содержащим "Rain+"
            for modifier in rain_obj.modifiers:
                if "Rain+" in modifier.name:
                    # Назначаем коллекцию col_1 в Socket_3
                    modifier["Socket_3"] = col_1
                    # Назначаем коллекцию col_2 в Socket_4
                    modifier["Socket_4"] = col_2
            self.report({'INFO'}, "Collections assigned successfully.")
        else:
            self.report({'ERROR'}, "Object 'Rain+ _weather_fx' not found.")
        
        return {'FINISHED'}

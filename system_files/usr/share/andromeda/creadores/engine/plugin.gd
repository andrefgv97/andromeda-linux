# SPDX-License-Identifier: MIT
@tool
extends EditorPlugin

var panel: VBoxContainer
var entradas: ItemList
var mensaje: Label

func texto(es: String, en: String) -> String:
    var idioma: Variant = EditorInterface.get_editor_settings().get_setting("interface/editor/editor_language")
    if not idioma is String or idioma.is_empty():
        idioma = OS.get_locale_language()
    return es if idioma.begins_with("es") else en

func _enter_tree() -> void:
    panel = VBoxContainer.new()
    panel.name = "Andromeda"
    var barra := HBoxContainer.new()
    panel.add_child(barra)
    var actualizar := Button.new()
    actualizar.text = texto("Buscar recursos", "Find assets")
    actualizar.pressed.connect(EditorInterface.get_resource_filesystem().scan)
    barra.add_child(actualizar)
    var agregar := Button.new()
    agregar.text = texto("Añadir a la escena", "Add to scene")
    agregar.pressed.connect(seleccionar)
    barra.add_child(agregar)
    mensaje = Label.new()
    mensaje.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    mensaje.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
    barra.add_child(mensaje)
    entradas = ItemList.new()
    entradas.custom_minimum_size.y = 105
    entradas.size_flags_vertical = Control.SIZE_EXPAND_FILL
    entradas.allow_reselect = true
    entradas.item_activated.connect(insertar)
    panel.add_child(entradas)
    add_control_to_bottom_panel(panel, "Andromeda")
    EditorInterface.get_resource_filesystem().filesystem_changed.connect(recargar)
    recargar()

func _exit_tree() -> void:
    EditorInterface.get_resource_filesystem().filesystem_changed.disconnect(recargar)
    remove_control_from_bottom_panel(panel)
    panel.queue_free()

func recargar() -> void:
    entradas.clear()
    for carpeta in ["res://Prisma", "res://Musica"]:
        var dir := DirAccess.open(carpeta)
        if not dir:
            continue
        for archivo in dir.get_files():
            var ruta: String = carpeta.path_join(archivo)
            if archivo.get_extension().to_lower() in ["glb", "wav", "ogg"] and ResourceLoader.exists(ruta):
                var fila := entradas.add_item(archivo)
                entradas.set_item_metadata(fila, ruta)
    mensaje.text = texto("Modelo o audio · Doble clic para añadir", "Model or audio · Double-click to add") if entradas.item_count else texto("Envía un modelo o una pista desde Andromeda Linux.", "Send a model or track from Andromeda Linux.")

func seleccionar() -> void:
    if entradas.is_anything_selected():
        insertar(entradas.get_selected_items()[0])

func insertar(fila: int) -> void:
    var base := EditorInterface.get_edited_scene_root()
    if not is_instance_valid(base):
        mensaje.text = texto("Abre una escena primero.", "Open a scene first.")
        return
    var ruta: String = entradas.get_item_metadata(fila)
    var recurso := ResourceLoader.load(ruta)
    var nodo: Node
    if recurso is PackedScene:
        nodo = recurso.instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
    elif recurso is AudioStream:
        nodo = AudioStreamPlayer.new()
        nodo.stream = recurso
        nodo.name = ruta.get_file().get_basename().validate_node_name()
    if not is_instance_valid(nodo):
        mensaje.text = texto("Revisa la importación.", "Check the import.")
        return
    var historial := get_undo_redo()
    historial.create_action(texto("Añadir recurso de Andromeda", "Add Andromeda asset"), UndoRedo.MERGE_DISABLE, base)
    historial.add_do_method(base, "add_child", nodo, true)
    historial.add_do_property(nodo, "owner", base)
    historial.add_do_reference(nodo)
    historial.add_undo_method(base, "remove_child", nodo)
    historial.commit_action()
    mensaje.text = nodo.name

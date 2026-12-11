import maya.cmds as cmds
import json
import re
import os

EXPORT_GROUP = "EXPORT_INSTANCES"

OUTPUT_UNIT = "cm"

UNIT_TO_CM = {
    "mm": 0.1,
    "cm": 1.0,
    "m": 100.0,
    "km": 100000.0,
    "in": 2.54,
    "ft": 30.48,
    "yd": 91.44
}

ROTATION_ORDERS = [
    "xyz", "yzx", "zxy",
    "xzy", "yxz", "zyx"
]


def get_export_group():

    if not cmds.objExists(EXPORT_GROUP):

        cmds.warning(
            "[JSON Export] " +
            EXPORT_GROUP +
            " が見つかりません。"
            "Outlinerでグループを作成してください。"
        )

        return None

    if cmds.nodeType(EXPORT_GROUP) != "transform":

        cmds.warning(
            "[JSON Export] " +
            EXPORT_GROUP +
            " はTransformではありません。"
        )

        return None

    return EXPORT_GROUP


def get_asset_name(obj):

    name = obj.split("|")[-1]

    name = name.split(":")[-1]

    name = re.sub(r"_\d+$", "", name)

    return name


def has_mesh(obj):

    shapes = cmds.listRelatives(
        obj,
        shapes=True,
        noIntermediate=True,
        fullPath=True,
    ) or []

    return any(
        cmds.nodeType(shape) == "mesh"
        for shape in shapes
    )


def get_rotation_order(obj):

    order_index = cmds.getAttr(
        obj + ".rotateOrder"
    )

    return ROTATION_ORDERS[order_index]


def get_transform_data(obj):

    linear_unit = cmds.currentUnit(
        query=True,
        linear=True
    )

    angle_unit = cmds.currentUnit(
        query=True,
        angle=True
    )

    cm_factor = UNIT_TO_CM[linear_unit]

    degree_factor = (
        180.0 / 3.141592653589793
        if angle_unit == "rad"
        else 1.0
    )

    position = cmds.xform(
        obj,
        query=True,
        worldSpace=True,
        translation=True
    )

    rotation = cmds.xform(
        obj,
        query=True,
        worldSpace=True,
        rotation=True
    )

    scale = cmds.xform(
        obj,
        query=True,
        worldSpace=True,
        scale=True
    )

    return {

        "position": [
            round(v * cm_factor, 4)
            for v in position
        ],

        "rotation": [
            round(v * degree_factor, 4)
            for v in rotation
        ],

        "rotation_order": get_rotation_order(obj),

        "scale": [
            round(v, 4)
            for v in scale
        ]
    }



def export_scene():

    root = get_export_group()

    if root is None:
        return

    objects = cmds.listRelatives(
        root,
        allDescendents=True,
        type="transform",
        fullPath=True,
    ) or []

    export_data = {

        "coordinate_system": "Maya_Y_Up",

        "unit": OUTPUT_UNIT,

        "rotation_unit": "degrees",

        "objects": []
    }

    exported_paths = set()

    for obj in objects:

        if obj in exported_paths:
            continue

        exported_paths.add(obj)

        if not has_mesh(obj):
            continue

        asset_name = get_asset_name(obj)

        transform_data = get_transform_data(obj)

        object_data = {

            "asset": asset_name,

            "position": transform_data["position"],

            "rotation": transform_data["rotation"],

            "rotation_order": transform_data["rotation_order"],

            "scale": transform_data["scale"]
        }

        export_data["objects"].append(object_data)

    export_data["objects"].sort(
        key=lambda x: x["asset"]
    )

    file_path = cmds.fileDialog2(
        fileMode=0,
        caption="Export Background Instances",
        fileFilter="JSON Files (*.json)"
    )

    if not file_path:
        return

    try:

        with open(
            file_path[0],
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                export_data,
                f,
                indent=4,
                ensure_ascii=False
            )

    except Exception as e:

        cmds.warning(
            "[JSON Export] 保存に失敗しました: " + str(e)
        )

        return

    cmds.confirmDialog(

        title="Export Complete",

        message=(
            "Export completed!\n\n"
            "Objects: " +
            str(len(export_data["objects"])) +
            "\n\nFile:\n" +
            file_path[0]
        ),

        button=["OK"]
    )

    print("================================")
    print("[JSON Export] Export completed!")
    print("Objects:", len(export_data["objects"]))
    print("File:", file_path[0])
    print("================================")

export_scene()

